"""High-level generation pipeline: prompt -> recipe -> mesh -> files + manifest."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
import re
from typing import Any

from .exporters import GENERATOR, export_glb, export_mtl, export_obj
from .mesh import Mesh, vlen
from .palettes import PALETTES, palette_public, used_materials
from .prompt import PromptIntent, parse_prompt
from .recipes import DETAIL_LABELS, RECIPES, RecipeContext, RecipeError, get_recipe

VERSION = "1.0.0"
ASSET_SCHEMA = "lowpolylab.asset/1"
PACK_SCHEMA = "lowpolylab.pack/1"
PACK_SEED_COUNT = 3
MIN_SEED = 0
MAX_SEED = 2_147_483_647


class GenerationError(ValueError):
    """Invalid user input for the generator."""


def _round_list(values: tuple[float, ...] | list[float], digits: int = 4) -> list[float]:
    return [round(float(v), digits) for v in values]


def _asset_id(recipe_id: str, palette_id: str, detail: str, seed: int) -> str:
    return f"{recipe_id}_{palette_id}_{detail}_s{seed:02d}"


def _clean_name(name: str | None) -> str | None:
    if name is None:
        return None
    cleaned = name.strip()
    if not cleaned:
        return None
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", cleaned):
        raise GenerationError("name must be 1-48 ASCII letters, digits, '-' or '_' characters")
    return cleaned


def _validate_seed(seed: int) -> int:
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise GenerationError("seed must be an integer")
    if not (MIN_SEED <= seed <= MAX_SEED):
        raise GenerationError(f"seed must be between {MIN_SEED} and {MAX_SEED}")
    return seed


def _validate_size(size: float | int | None, fallback: float) -> float:
    value = fallback if size is None else float(size)
    if not math.isfinite(value):
        raise GenerationError("size must be finite")
    if not (0.5 <= value <= 2.0):
        raise GenerationError("size must be between 0.5 and 2.0")
    return round(value, 3)


def build_collider(mesh: Mesh, hint: str) -> dict[str, Any]:
    lo, hi = mesh.bounds()
    center = mesh.center()
    dims = mesh.dimensions()
    if hint == "sphere":
        radius = 0.5 * vlen(dims)
        return {
            "type": "sphere",
            "center": _round_list(center),
            "radius": round(radius, 4),
            "note": "Bounding-volume suggestion. A capsule or convex hull may fit this silhouette more tightly.",
        }
    if hint == "convex":
        return {
            "type": "convex",
            "center": _round_list(center),
            "size": _round_list(dims),
            "note": "Suggested convex collider. Generate the hull from the visual mesh or a decimated proxy in your engine.",
        }
    return {
        "type": "box",
        "center": _round_list(center),
        "size": _round_list(dims),
    }


@dataclass(slots=True)
class GeneratedAsset:
    manifest: dict[str, Any]
    manifest_json: str
    glb: bytes
    obj: str
    mtl: str
    mesh: Mesh
    intent: PromptIntent

    @property
    def asset_id(self) -> str:
        return str(self.manifest["id"])

    @property
    def filenames(self) -> dict[str, str]:
        return dict(self.manifest["files"])

    def disk_files(self) -> list[tuple[str, bytes]]:
        files = self.filenames
        return [
            (files["glb"], self.glb),
            (files["obj"], self.obj.encode("utf-8")),
            (files["mtl"], self.mtl.encode("utf-8")),
            (files["manifest"], self.manifest_json.encode("utf-8")),
        ]


def generate_asset(
    prompt: str,
    *,
    seed: int = 7,
    recipe: str | None = None,
    palette: str | None = None,
    detail: str | None = None,
    size: float | int | None = None,
    name: str | None = None,
) -> GeneratedAsset:
    """Generate a complete asset from a prompt and optional explicit overrides.

    ``None`` (or the string "auto") means "let the prompt parser decide" for
    recipe, palette, detail and size.  Every result is deterministic for the
    same arguments.
    """
    intent = parse_prompt(prompt)
    seed = _validate_seed(seed)

    recipe_id = intent.recipe if recipe in (None, "", "auto") else recipe
    if recipe_id not in RECIPES:
        raise GenerationError(f"unknown recipe: {recipe_id!r}")
    palette_id = intent.palette if palette in (None, "", "auto") else palette
    if palette_id not in PALETTES:
        raise GenerationError(f"unknown palette: {palette_id!r}")
    detail_id = intent.detail if detail in (None, "", "auto") else detail
    if detail_id not in DETAIL_LABELS:
        raise GenerationError(f"unknown detail level: {detail_id!r}")
    size_value = _validate_size(size, intent.size if intent.size_detected else 1.0)
    custom_name = _clean_name(name)

    ctx = RecipeContext(seed=seed, palette_id=palette_id, detail=detail_id, size=size_value)
    recipe_def = get_recipe(recipe_id)
    mesh = recipe_def.build(ctx)

    asset_id = custom_name or _asset_id(recipe_id, palette_id, detail_id, seed)
    used_roles = mesh.used_roles()
    lo, hi = mesh.bounds()
    dims = mesh.dimensions()
    materials = used_materials(palette_id, used_roles)
    files = {
        "glb": f"{asset_id}.glb",
        "obj": f"{asset_id}.obj",
        "mtl": f"{asset_id}.mtl",
        "manifest": f"{asset_id}.json",
    }
    glb = export_glb(mesh, palette_id, asset_id)
    obj = export_obj(mesh, palette_id, asset_id, files["mtl"])
    mtl = export_mtl(mesh, palette_id)

    tags: list[str] = [recipe_id, *recipe_def.tags, palette_id, f"detail:{detail_id}", "lowpoly", "procedural"]
    # Stable de-duplication while keeping order.
    tags = list(dict.fromkeys(tags))

    manifest: dict[str, Any] = {
        "schema": ASSET_SCHEMA,
        "generator": {"name": "LowPoly Lab", "version": VERSION, "mode": "local-procedural"},
        "id": asset_id,
        "name": recipe_def.name,
        "name_en": recipe_def.name_en,
        "category": recipe_def.category,
        "description": recipe_def.description,
        "recipe": recipe_id,
        "recipe_name": recipe_def.name,
        "prompt": intent.prompt,
        "seed": seed,
        "palette": palette_public(palette_id),
        "options": {
            "detail": detail_id,
            "lod": ctx.lod,
            "detail_label": DETAIL_LABELS[detail_id],
            "size": size_value,
        },
        "parameters": {"seed": seed, "palette": palette_id, "detail": detail_id, "size": size_value},
        "stats": {
            "triangles": mesh.triangle_count(),
            "vertices": mesh.export_vertex_count(),
            "positions": len(mesh.vertices),
            "materials": len(used_roles),
            "drawCalls": len(used_roles),
            "surfaceArea": round(mesh.surface_area(), 4),
        },
        "bounds": {
            "min": _round_list(lo),
            "max": _round_list(hi),
            "dimensions": _round_list(dims),
            "center": _round_list(mesh.center()),
        },
        "collider": build_collider(mesh, recipe_def.collider),
        "materials": materials,
        "tags": tags,
        "files": files,
        "exports": {
            "glb": {"format": "glTF 2.0 binary", "contains": ["POSITION", "NORMAL", "COLOR_0", "indices", "PBR materials"]},
            "obj": {"format": "Wavefront OBJ", "with": "MTL material library"},
            "manifest": {"format": "JSON", "schema": ASSET_SCHEMA},
        },
        "intent": {
            "recipe_detected": intent.recipe_detected and recipe_id == intent.recipe,
            "palette_detected": intent.palette_detected and palette_id == intent.palette,
            "palette_from_default": intent.palette_from_default and palette_id == intent.palette,
            "matched_recipe_keywords": list(intent.matched_recipe_keywords),
            "matched_palette_keywords": list(intent.matched_palette_keywords),
            "notes": list(intent.notes),
        },
        "limitations": [
            "Stylized procedural low-poly geometry; no textures, rigging, UVs or animation.",
            "Collider data is a suggestion; create the final physics shape in your engine.",
        ],
    }
    manifest_json = json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    return GeneratedAsset(
        manifest=manifest,
        manifest_json=manifest_json,
        glb=glb,
        obj=obj,
        mtl=mtl,
        mesh=mesh,
        intent=intent,
    )


def write_asset_files(asset: GeneratedAsset, directory: str) -> list[str]:
    """Write the four asset files into `directory`, returning their paths."""
    from pathlib import Path

    out_dir = Path(directory)
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for filename, payload in asset.disk_files():
        target = out_dir / filename
        target.write_bytes(payload)
        written.append(str(target))
    return written
