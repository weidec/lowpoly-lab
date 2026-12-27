"""Headless command line interface for LowPoly Lab."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Sequence

from .generator import (
    MAX_SEED,
    MIN_SEED,
    VERSION,
    GenerationError,
    generate_asset,
    write_asset_files,
)
from .pack import generate_seed_pack
from .palettes import PALETTES, PALETTE_IDS
from .recipes import RECIPES, RECIPE_IDS, RecipeError


def _utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lowpolylab",
        description="LowPoly Lab — 把一句中文或英文描述，在本地直接生成为真实低模 3D 文件（GLB + OBJ/MTL + JSON）。",
        epilog="示例: python -m lowpolylab \"一把刻着符文的余烬短剑\" --seed 7 --out out/",
    )
    parser.add_argument("prompt", nargs="?", help="自然语言提示词（中文 / English）")
    parser.add_argument("--seed", type=int, default=7, help="随机种子，决定变体形态（默认 7）")
    parser.add_argument("--out", default="out", help="输出目录（默认 out/）")
    parser.add_argument("--recipe", choices=RECIPE_IDS, help="强制指定配方（默认由提示词推断）")
    parser.add_argument("--palette", choices=PALETTE_IDS, help="强制指定配色（默认由提示词推断）")
    parser.add_argument("--detail", choices=("low", "medium", "high"), help="细节/LOD 档位（默认 medium）")
    parser.add_argument("--size", type=float, help="整体尺寸倍率 0.5–2.0（默认 1.0，或由提示词推断）")
    parser.add_argument("--name", help="自定义资产 ID（1–48 位 ASCII 字母、数字、- 或 _）")
    parser.add_argument("--pack", type=int, metavar="COUNT", help="额外生成连续 COUNT 个种子的 ZIP 合集（例如 3）")
    parser.add_argument("--json", action="store_true", help="把资产 manifest 直接打印到标准输出")
    parser.add_argument("--list", action="store_true", help="列出所有配方与配色")
    parser.add_argument("--version", action="version", version=f"LowPoly Lab {VERSION}")
    return parser


def _print_catalog() -> None:
    print(f"LowPoly Lab {VERSION} — 配方 ({len(RECIPE_IDS)})")
    for rid in RECIPE_IDS:
        recipe = RECIPES[rid]
        print(f"  {rid:<16} {recipe.name:<8} {recipe.name_en:<22} [{','.join(recipe.tags[:3])}]")
    print(f"\n配色 ({len(PALETTE_IDS)})")
    for pid in PALETTE_IDS:
        palette = PALETTES[pid]
        print(f"  {pid:<10} {palette['name']:<8} {palette['name_en']:<10} {palette['colors']['primary']} / {palette['colors']['glow']}")
    print("\n细节: low | medium | high    尺寸: --size 0.5 .. 2.0    种子: %d .. %d" % (MIN_SEED, MAX_SEED))


def _format_dims(values: Sequence[float]) -> str:
    return " × ".join(f"{v:.2f}" for v in values)


def main(argv: Sequence[str] | None = None) -> int:
    _utf8_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list:
        _print_catalog()
        return 0
    if not args.prompt or not args.prompt.strip():
        parser.error("需要提供 prompt；使用 --help 查看用法，或使用 --list 查看配方。")
    if args.pack is not None and not (1 <= args.pack <= 5):
        parser.error("--pack 必须在 1 到 5 之间")

    out_dir = Path(args.out)
    try:
        if args.pack is not None:
            blob, pack_name, pack_manifest = generate_seed_pack(
                args.prompt,
                seed=args.seed,
                recipe=args.recipe,
                palette=args.palette,
                detail=args.detail,
                size=args.size,
                count=args.pack,
            )
            out_dir.mkdir(parents=True, exist_ok=True)
            zip_path = out_dir / pack_name
            zip_path.write_bytes(blob)
            if args.json:
                print(json.dumps(pack_manifest, ensure_ascii=False, indent=2))
            else:
                print(f"已生成种子合集: {zip_path}  ({len(blob):,} bytes, {args.pack} 个变体)")
                print(f"配方: {pack_manifest['recipe_name']} · 配色: {PALETTES[pack_manifest['palette']]['name']} · 种子: {pack_manifest['seeds']}")
            return 0

        asset = generate_asset(
            args.prompt,
            seed=args.seed,
            recipe=args.recipe,
            palette=args.palette,
            detail=args.detail,
            size=args.size,
            name=args.name,
        )
        written = write_asset_files(asset, str(out_dir))
    except (GenerationError, RecipeError, ValueError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"写入失败: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(asset.manifest_json, end="")
        return 0

    manifest = asset.manifest
    print(f"LowPoly Lab {VERSION} — 已生成真实 3D 网格")
    print(f"资产:   {manifest['id']}  ·  {manifest['name']} / {manifest['name_en']}")
    print(f"意图:   配方 {manifest['recipe']} · 配色 {manifest['palette']['name']} · 细节 {manifest['options']['detail']} · 种子 {manifest['seed']}")
    if asset.intent.notes:
        print("解析:   " + " ".join(asset.intent.notes))
    stats = manifest["stats"]
    print(f"网格:   {stats['triangles']} 三角面 · {stats['vertices']} 导出顶点 · {stats['materials']} 种材质")
    print(f"尺寸:   {_format_dims(manifest['bounds']['dimensions'])}  (包围盒，单位可视为米)")
    print("文件:")
    for path in written:
        print(f"  {path}  ({Path(path).stat().st_size:,} bytes)")
    print("预览:   运行 start.cmd / start.sh 后打开 http://127.0.0.1:8899")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
