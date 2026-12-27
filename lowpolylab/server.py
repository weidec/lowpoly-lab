"""Zero-dependency local HTTP server for the LowPoly Lab studio.

Binds to 127.0.0.1 only.  Serves the static SPA and a small JSON API used by
the browser UI; all generation happens locally through the same pipeline as
the command line interface.
"""

from __future__ import annotations

import argparse
import base64
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
import traceback
from typing import Any
from urllib.parse import quote, urlparse
import webbrowser

from .generator import VERSION, GenerationError, generate_asset
from .pack import generate_seed_pack
from .palettes import PALETTES, PALETTE_IDS, palette_public
from .prompt import parse_prompt
from .recipes import RECIPES, RECIPE_IDS, RecipeError, recipes_public

WEB_DIR = Path(__file__).resolve().parent / "web"
STATIC_ROUTES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/static/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/static/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/static/favicon.svg": ("favicon.svg", "image/svg+xml; charset=utf-8"),
}
MAX_BODY_BYTES = 64 * 1024
QUICK_PROMPTS = [
    {"label": "冰晶矿簇", "prompt": "一座散发寒光的冰晶矿簇，六棱晶柱从苔藓岩基上长出"},
    {"label": "余烬符文剑", "prompt": "一把刻着符文的余烬短剑，金色展翼护手与发光剑脊"},
    {"label": "荧光蘑菇", "prompt": "一丛荧光魔法蘑菇，伞盖有斑点，菌褶发出微光，孢子漂浮在周围"},
    {"label": "哨戒炮塔", "prompt": "一座自动哨戒炮塔，蓝色装甲和双联炮管，独眼传感器发着光"},
    {"label": "森语松树", "prompt": "一棵森语松树，层叠的针叶树冠与粗壮板根，适合森林场景"},
    {"label": "皇家宝箱", "prompt": "一只皇家宝箱，橡木板与金色包边，正面有锁孔和发光宝石"},
]


def _catalog() -> dict[str, Any]:
    recipes: list[dict[str, Any]] = []
    for rid in RECIPE_IDS:
        recipe = RECIPES[rid]
        entry = recipe.public()
        entry["collider"] = recipe.collider
        entry["tags"] = list(recipe.tags)
        recipes.append(entry)
    return {
        "name": "LowPoly Lab",
        "version": VERSION,
        "recipes": recipes,
        "palettes": [palette_public(pid) for pid in PALETTE_IDS],
        "details": [
            {"id": "low", "name": "低模", "description": "更少分段，适合远景与批量生成"},
            {"id": "medium", "name": "标准", "description": "默认档位，轮廓与细节平衡"},
            {"id": "high", "name": "精细", "description": "更多分段与装饰，适合英雄道具"},
        ],
        "seed_range": [0, 2_147_483_647],
        "size_range": [0.5, 2.0],
        "quick_prompts": QUICK_PROMPTS,
    }


class LowPolyLabHandler(BaseHTTPRequestHandler):
    server_version = f"LowPolyLab/{VERSION}"
    protocol_version = "HTTP/1.1"

    # Keep logs useful but concise (no noisy per-asset output).
    def log_message(self, fmt: str, *args: Any) -> None:
        if getattr(self.server, "quiet", False):
            return
        sys.stderr.write("[lowpoly-lab] %s - %s\n" % (self.address_string(), fmt % args))

    # --- helpers ---------------------------------------------------------
    def _common_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")

    def _send_bytes(
        self,
        status: int,
        payload: bytes,
        content_type: str,
        *,
        cache: str = "no-store",
        extra: dict[str, str] | None = None,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", cache)
        self._common_headers()
        if extra:
            for key, value in extra.items():
                self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(payload)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

    def _send_json(self, status: int, payload: Any) -> None:
        encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
        self._send_bytes(status, encoded, "application/json; charset=utf-8")

    def _error_json(self, status: int, message: str, *, code: str = "bad_request") -> None:
        self._send_json(status, {"ok": False, "error": message, "code": code})

    def _read_json(self) -> dict[str, Any] | None:
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            self._error_json(HTTPStatus.LENGTH_REQUIRED, "missing Content-Length")
            return None
        try:
            length = int(raw_length)
        except ValueError:
            self._error_json(HTTPStatus.BAD_REQUEST, "invalid Content-Length")
            return None
        if length < 0 or length > MAX_BODY_BYTES:
            self._error_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "request body too large")
            return None
        body = self.rfile.read(length)
        if len(body) != length:
            self._error_json(HTTPStatus.BAD_REQUEST, "incomplete request body")
            return None
        try:
            data = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._error_json(HTTPStatus.BAD_REQUEST, "request body must be valid JSON")
            return None
        if not isinstance(data, dict):
            self._error_json(HTTPStatus.BAD_REQUEST, "JSON body must be an object")
            return None
        return data

    @staticmethod
    def _request_options(data: dict[str, Any]) -> dict[str, Any]:
        def optional_str(key: str) -> str | None:
            value = data.get(key)
            if value is None:
                return None
            if not isinstance(value, str):
                raise GenerationError(f"{key} must be a string")
            return value

        seed = data.get("seed", 7)
        if isinstance(seed, bool) or not isinstance(seed, int):
            # Accept an integer string for convenience (e.g. from a form).
            if isinstance(seed, str) and seed.strip().lstrip("+-").isdigit():
                seed = int(seed.strip())
            else:
                raise GenerationError("seed must be an integer")
        size = data.get("size")
        if size is not None and (isinstance(size, bool) or not isinstance(size, (int, float, str))):
            raise GenerationError("size must be a number")
        if isinstance(size, str):
            try:
                size = float(size)
            except ValueError as exc:
                raise GenerationError("size must be a number") from exc
        prompt = data.get("prompt")
        if not isinstance(prompt, str):
            raise GenerationError("prompt must be a string")
        return {
            "prompt": prompt,
            "seed": seed,
            "recipe": optional_str("recipe"),
            "palette": optional_str("palette"),
            "detail": optional_str("detail"),
            "size": size,
        }

    # --- routes ----------------------------------------------------------
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if path in STATIC_ROUTES:
            filename, content_type = STATIC_ROUTES[path]
            try:
                payload = (WEB_DIR / filename).read_bytes()
            except OSError:
                self._send_bytes(HTTPStatus.INTERNAL_SERVER_ERROR, b"static asset missing", "text/plain; charset=utf-8")
                return
            cache = "no-cache" if filename == "index.html" else "public, max-age=60"
            self._send_bytes(HTTPStatus.OK, payload, content_type, cache=cache)
            return
        if path == "/favicon.ico":
            self._send_bytes(HTTPStatus.NO_CONTENT, b"", "image/x-icon")
            return
        if path == "/api/health":
            self._send_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "name": "LowPoly Lab",
                    "version": VERSION,
                    "recipes": len(RECIPE_IDS),
                    "palettes": len(PALETTE_IDS),
                    "bind": "127.0.0.1",
                },
            )
            return
        if path == "/api/recipes":
            self._send_json(HTTPStatus.OK, _catalog())
            return
        if path == "/api/":
            self._send_json(
                HTTPStatus.OK,
                {
                    "name": "LowPoly Lab",
                    "version": VERSION,
                    "endpoints": ["GET /api/health", "GET /api/recipes", "POST /api/parse", "POST /api/generate", "POST /api/pack"],
                },
            )
            return
        if path.startswith("/api/"):
            self._error_json(HTTPStatus.NOT_FOUND, f"unknown API endpoint: {path}", code="not_found")
            return
        self._send_bytes(HTTPStatus.NOT_FOUND, "404 — LowPoly Lab".encode("utf-8"), "text/plain; charset=utf-8")

    def do_HEAD(self) -> None:
        self.do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if path not in ("/api/parse", "/api/generate", "/api/pack"):
            if path.startswith("/api/"):
                self._error_json(HTTPStatus.NOT_FOUND, f"unknown API endpoint: {path}", code="not_found")
            else:
                self._error_json(HTTPStatus.METHOD_NOT_ALLOWED, "POST is only supported on /api/*", code="method_not_allowed")
            return
        data = self._read_json()
        if data is None:
            return
        try:
            if path == "/api/parse":
                prompt = data.get("prompt")
                if not isinstance(prompt, str):
                    raise GenerationError("prompt must be a string")
                intent = parse_prompt(prompt)
                self._send_json(HTTPStatus.OK, {"ok": True, "intent": intent.to_dict()})
                return

            options = self._request_options(data)
            if path == "/api/pack":
                count = data.get("count", 3)
                if isinstance(count, bool) or not isinstance(count, int):
                    raise GenerationError("count must be an integer")
                blob, pack_name, pack_manifest = generate_seed_pack(
                    count=count,
                    **options,
                )
                self._send_bytes(
                    HTTPStatus.OK,
                    blob,
                    "application/zip",
                    extra={
                        "Content-Disposition": f"attachment; filename=\"{pack_name}\"",
                        "X-LowPolyLab-Filename": pack_name,
                        "X-LowPolyLab-Count": str(count),
                    },
                )
                return

            asset = generate_asset(**options)
            files = asset.filenames
            self._send_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "manifest": asset.manifest,
                    "intent": asset.intent.to_dict(),
                    "files": {
                        "glb_base64": base64.b64encode(asset.glb).decode("ascii"),
                        "obj": asset.obj,
                        "mtl": asset.mtl,
                        "manifest_json": asset.manifest_json,
                        "names": files,
                        "sizes": {
                            "glb": len(asset.glb),
                            "obj": len(asset.obj.encode("utf-8")),
                            "mtl": len(asset.mtl.encode("utf-8")),
                            "manifest": len(asset.manifest_json.encode("utf-8")),
                        },
                    },
                },
            )
        except (GenerationError, RecipeError, ValueError) as exc:
            self._error_json(HTTPStatus.BAD_REQUEST, str(exc), code="invalid_input")
        except Exception:  # pragma: no cover - defensive API boundary
            traceback.print_exc()
            self._error_json(HTTPStatus.INTERNAL_SERVER_ERROR, "unexpected generation error", code="internal_error")

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Allow", "GET, HEAD, POST, OPTIONS")
        self.send_header("Content-Length", "0")
        self._common_headers()
        self.end_headers()


class LowPolyLabHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows SO_REUSEADDR allows two processes to bind the same port; only
    # enable address reuse on POSIX where it has the intended TIME_WAIT meaning.
    allow_reuse_address = os.name != "nt"


def create_server(port: int = 8899, *, quiet: bool = False) -> LowPolyLabHTTPServer:
    server = LowPolyLabHTTPServer(("127.0.0.1", port), LowPolyLabHandler)
    server.quiet = quiet  # type: ignore[attr-defined]
    return server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lowpolylab.server", description="LowPoly Lab 本地工作台服务器")
    parser.add_argument("--port", type=int, default=8899, help="本地端口（默认 8899）")
    parser.add_argument("--no-browser", action="store_true", help="启动后不要自动打开浏览器")
    parser.add_argument("--version", action="version", version=f"LowPoly Lab {VERSION}")
    args = parser.parse_args(argv)
    if not (1 <= args.port <= 65535):
        parser.error("port must be between 1 and 65535")
    try:
        server = create_server(args.port)
    except OSError as exc:
        print(f"无法在 127.0.0.1:{args.port} 启动服务: {exc}", file=sys.stderr)
        print("端口可能已被占用，请尝试：python -m lowpolylab.server --port 8900", file=sys.stderr)
        return 1
    url = f"http://127.0.0.1:{args.port}/"
    print("")
    print(f"  LOWPOLY LAB {VERSION}  //  GAME ASSET FORGE")
    print(f"  本地工作台已启动: {url}")
    print("  输出格式: GLB / OBJ+MTL / manifest.json   ·   全部在本机生成")
    print("  按 Ctrl+C 停止服务")
    print("")
    sys.stdout.flush()
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print("\n已停止 LowPoly Lab 服务。")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
