"""Deterministic multi-seed ZIP bundle generation."""

from __future__ import annotations

import io
import json
import zipfile
from typing import Any

from .generator import (
    ASSET_SCHEMA,
    GENERATOR,
    MAX_SEED,
    PACK_SCHEMA,
    VERSION,
    GenerationError,
    generate_asset,
)


def _write_member(archive: zipfile.ZipFile, name: str, payload: bytes) -> None:
    info = zipfile.ZipInfo(filename=name, date_time=(2026, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    archive.writestr(info, payload, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def generate_seed_pack(
    prompt: str,
    *,
    seed: int = 7,
    recipe: str | None = None,
    palette: str | None = None,
    detail: str | None = None,
    size: float | int | None = None,
    count: int = 3,
) -> tuple[bytes, str, dict[str, Any]]:
    """Build a ZIP with `count` consecutive-seed variants (GLB/OBJ/MTL/JSON)."""
    if isinstance(count, bool) or not isinstance(count, int) or not (1 <= count <= 5):
        raise GenerationError("pack count must be an integer between 1 and 5")
    if seed + count - 1 > MAX_SEED:
        raise GenerationError("seed + count leaves the supported seed range")

    assets = [
        generate_asset(
            prompt,
            seed=seed + offset,
            recipe=recipe,
            palette=palette,
            detail=detail,
            size=size,
        )
        for offset in range(count)
    ]
    first = assets[0]
    pack_name = (
        f"lowpoly_pack_{first.manifest['recipe']}_{first.manifest['palette']['id']}_"
        f"{first.manifest['options']['detail']}_s{seed:02d}x{count}.zip"
    )
    pack_manifest: dict[str, Any] = {
        "schema": PACK_SCHEMA,
        "generator": {"name": "LowPoly Lab", "version": VERSION},
        "prompt": first.manifest["prompt"],
        "recipe": first.manifest["recipe"],
        "recipe_name": first.manifest["recipe_name"],
        "palette": first.manifest["palette"]["id"],
        "options": first.manifest["options"],
        "seeds": [asset.manifest["seed"] for asset in assets],
        "count": count,
        "asset_schema": ASSET_SCHEMA,
        "assets": [
            {
                "id": asset.manifest["id"],
                "seed": asset.manifest["seed"],
                "stats": asset.manifest["stats"],
                "dimensions": asset.manifest["bounds"]["dimensions"],
                "files": asset.manifest["files"],
            }
            for asset in assets
        ],
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for asset in assets:
            for filename, payload in asset.disk_files():
                _write_member(archive, filename, payload)
        _write_member(
            archive,
            "pack.json",
            (json.dumps(pack_manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        )
        _write_member(archive, "README.txt", _pack_readme(pack_manifest).encode("utf-8"))
    return buffer.getvalue(), pack_name, pack_manifest


def _pack_readme(manifest: dict[str, Any]) -> str:
    lines = [
        "LowPoly Lab seed pack",
        "=====================",
        f"Prompt: {manifest['prompt']}",
        f"Recipe: {manifest['recipe']} ({manifest['recipe_name']})",
        f"Palette: {manifest['palette']}",
        f"Detail: {manifest['options']['detail']} | Size: {manifest['options']['size']}",
        f"Seeds: {', '.join(str(s) for s in manifest['seeds'])}",
        "",
        "Each seed ships as .glb (glTF 2.0 binary), .obj + .mtl and .json manifest.",
        "See pack.json for machine-readable stats.",
        "",
    ]
    return "\n".join(lines)
