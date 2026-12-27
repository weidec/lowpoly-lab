"""Color palettes and PBR material hints for LowPoly Lab."""

from __future__ import annotations

from typing import Any

ROLE_ORDER = (
    "primary",
    "secondary",
    "accent",
    "dark",
    "light",
    "glow",
    "wood",
    "stone",
    "metal",
    "moss",
)

# roughness / metallic / emissive strength per material role.
ROLE_FINISH: dict[str, tuple[float, float, float]] = {
    "primary": (0.52, 0.04, 0.0),
    "secondary": (0.58, 0.04, 0.0),
    "accent": (0.34, 0.58, 0.0),
    "dark": (0.70, 0.12, 0.0),
    "light": (0.44, 0.06, 0.0),
    "glow": (0.28, 0.0, 0.55),
    "wood": (0.82, 0.0, 0.0),
    "stone": (0.88, 0.0, 0.0),
    "metal": (0.38, 0.66, 0.0),
    "moss": (0.92, 0.0, 0.0),
}

PALETTES: dict[str, dict[str, Any]] = {
    "arcane": {
        "id": "arcane",
        "name": "秘紫奥术",
        "name_en": "Arcane",
        "description": "紫水晶、青色辉光与旧金硫磺。",
        "colors": {
            "primary": "#8b6cf6",
            "secondary": "#49cfc9",
            "accent": "#ffd166",
            "dark": "#241c3f",
            "light": "#ddd0ff",
            "glow": "#62f5ff",
            "wood": "#60425e",
            "stone": "#4d4772",
            "metal": "#b9b4e6",
            "moss": "#3d9291",
        },
    },
    "ember": {
        "id": "ember",
        "name": "余烬熔炉",
        "name_en": "Ember",
        "description": "炽橙、炭黑与烟熏黄铜的锻造感。",
        "colors": {
            "primary": "#ef6b35",
            "secondary": "#ffc857",
            "accent": "#f4bc4d",
            "dark": "#2d2228",
            "light": "#ffe2b0",
            "glow": "#ff9d3c",
            "wood": "#6f402d",
            "stone": "#55464b",
            "metal": "#938e9e",
            "moss": "#748444",
        },
    },
    "frost": {
        "id": "frost",
        "name": "霜境冰川",
        "name_en": "Frost",
        "description": "冰蓝、雪白与极光青的冷冽配色。",
        "colors": {
            "primary": "#62c5f0",
            "secondary": "#a3eaf2",
            "accent": "#e9d7a5",
            "dark": "#1c2e49",
            "light": "#f1faff",
            "glow": "#7af6e3",
            "wood": "#526879",
            "stone": "#617e9b",
            "metal": "#c4d7e9",
            "moss": "#78b8a3",
        },
    },
    "verdant": {
        "id": "verdant",
        "name": "森语苔原",
        "name_en": "Verdant",
        "description": "松针绿、蜜色黄铜与湿润苔藓。",
        "colors": {
            "primary": "#69b85a",
            "secondary": "#a6d65a",
            "accent": "#e9b55b",
            "dark": "#263829",
            "light": "#dceba9",
            "glow": "#f1e47c",
            "wood": "#8b5c38",
            "stone": "#7e806b",
            "metal": "#9da8a5",
            "moss": "#4d8b50",
        },
    },
    "royal": {
        "id": "royal",
        "name": "赤金王庭",
        "name_en": "Royal",
        "description": "绯红、皇家蓝与灿烂鎏金。",
        "colors": {
            "primary": "#c83e50",
            "secondary": "#3f70b2",
            "accent": "#f4c353",
            "dark": "#281f32",
            "light": "#f6e4c4",
            "glow": "#ffb55a",
            "wood": "#7a4d34",
            "stone": "#6b6474",
            "metal": "#d8cfc0",
            "moss": "#718b57",
        },
    },
}

PALETTE_IDS = tuple(PALETTES)


def hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    """Return normalized sRGB triple for a #rrggbb string."""
    value = hex_color.lstrip("#")
    if len(value) != 6:
        raise ValueError(f"invalid color: {hex_color!r}")
    return tuple(int(value[i : i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


def srgb_to_linear(channel: float) -> float:
    if channel <= 0.04045:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def hex_to_linear(hex_color: str) -> tuple[float, float, float]:
    return tuple(srgb_to_linear(c) for c in hex_to_rgb(hex_color))  # type: ignore[return-value]


def palette_public(palette_id: str) -> dict[str, Any]:
    """JSON-safe palette description including display metadata."""
    palette = PALETTES[palette_id]
    return {
        "id": palette["id"],
        "name": palette["name"],
        "name_en": palette["name_en"],
        "description": palette["description"],
        "colors": dict(palette["colors"]),
    }


def materials_for_palette(palette_id: str) -> list[dict[str, Any]]:
    """Return material definitions for every color role."""
    palette = PALETTES[palette_id]
    materials: list[dict[str, Any]] = []
    for role in ROLE_ORDER:
        hex_color = palette["colors"][role]
        roughness, metallic, emissive = ROLE_FINISH[role]
        materials.append(
            {
                "role": role,
                "name": role,
                "color": hex_color,
                "roughness": roughness,
                "metallic": metallic,
                "emissive": emissive,
            }
        )
    return materials


def used_materials(palette_id: str, used_roles: set[str] | list[str]) -> list[dict[str, Any]]:
    """Return manifest-ready material entries for the roles a mesh uses."""
    allowed = set(used_roles)
    return [m for m in materials_for_palette(palette_id) if m["role"] in allowed]
