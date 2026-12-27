"""Runic short sword recipe."""

from __future__ import annotations

import math
import random

from ..mesh import (
    Mesh,
    MeshBuilder,
    add_box,
    add_ico_sphere,
    add_oriented_disc,
    add_strut,
    lathe,
    mat_translate,
    ring_band,
)
from .base import Recipe, RecipeContext, sides_for


def _diamond_patch(
    b: MeshBuilder,
    y_center: float,
    half_len: float,
    half_width: float,
    w_at,
    t_at,
    offset: float = 0.013,
    role: str = "glow",
) -> None:
    """A flat glowing rune rhombus sitting on the blade ridge, both sides."""
    z_mid = t_at(y_center) - half_width * t_at(y_center) / w_at(y_center) + offset
    z_top = t_at(y_center + half_len) + offset
    z_bottom = t_at(y_center - half_len) + offset

    front_bottom = (0.0, y_center - half_len, z_bottom)
    front_right = (half_width, y_center, z_mid)
    front_top = (0.0, y_center + half_len, z_top)
    front_left = (-half_width, y_center, z_mid)
    b.add_quad(front_bottom, front_right, front_top, front_left, role)

    back_bottom = (0.0, y_center - half_len, -z_bottom)
    back_left = (-half_width, y_center, -z_mid)
    back_top = (0.0, y_center + half_len, -z_top)
    back_right = (half_width, y_center, -z_mid)
    b.add_quad(back_bottom, back_left, back_top, back_right, role)


def build(ctx: RecipeContext) -> Mesh:
    rng = ctx.rng(505)
    b = MeshBuilder("sword")

    # --- Grip ---------------------------------------------------------------
    grip_sides = sides_for(ctx, 7, 9, 11)
    grip_profile = [
        (0.0, 0.19),
        (0.105, 0.19),
        (0.135, 0.36),
        (0.118, 0.57),
        (0.108, 0.86),
        (0.118, 0.99),
        (0.0, 0.99),
    ]

    def grip_roles(band: int, side: int) -> str:
        if band in (1, 2) and side % 4 == 0:
            return "wood"
        return "dark"

    lathe(
        b,
        grip_profile,
        grip_sides,
        grip_roles,
        twist=rng.uniform(-0.16, 0.16),
        variation=lambda band, side: 0.94 + 0.06 * ((side + band) % 3),
    )

    if ctx.lod == 0:
        ring_ys = [0.36, 0.80]
    elif ctx.lod == 1:
        ring_ys = [0.31, 0.53, 0.77]
    else:
        ring_ys = [0.29, 0.44, 0.59, 0.76, 0.90]
    for y in ring_ys:
        ring_band(
            b,
            lambda _y: 0.122,
            y - 0.027,
            y + 0.027,
            grip_sides,
            "accent",
            expand=0.017,
            inset=0.018,
            variation=0.98,
        )

    # --- Pommel -------------------------------------------------------------
    add_ico_sphere(
        b,
        (0.0, 0.12, 0.0),
        0.205 * rng.uniform(0.96, 1.05),
        "accent",
        subdiv=1,
        scale=(1.0, 0.90, 1.0),
    )
    for nz in (1.0, -1.0):
        add_oriented_disc(
            b,
            (0.0, 0.12, 0.172 * nz),
            (0.0, 0.0, nz),
            0.075,
            "glow" if nz > 0 else "dark",
            thickness=0.035,
            sides=6,
            top_role="glow",
            variation=0.98,
        )

    # --- Crossguard ---------------------------------------------------------
    guard_y = 1.045
    guard_half = 0.37 + rng.uniform(-0.02, 0.025)
    add_box(b, (0.0, guard_y, 0.0), (guard_half * 2.0, 0.23, 0.30), "accent")
    add_box(b, (0.0, guard_y, 0.0), (guard_half * 1.15, 0.28, 0.22), "dark")
    add_oriented_disc(
        b,
        (0.0, guard_y, 0.158),
        (0.0, 0.0, 1.0),
        0.085,
        "accent",
        thickness=0.045,
        sides=6,
        top_role="glow",
        variation=0.98,
    )

    guard_span = rng.uniform(0.88, 1.02)
    guard_lift = rng.uniform(0.10, 0.18)
    for sign in (-1.0, 1.0):
        start = (sign * (guard_half - 0.08), guard_y, 0.0)
        end = (sign * guard_span, guard_y + guard_lift, 0.0)
        add_strut(b, start, end, 0.17, 0.22, "accent", 0.98)
        add_ico_sphere(b, end, 0.105, "accent", subdiv=0, scale=(1.0, 1.0, 0.9))
        add_oriented_disc(
            b,
            (end[0], end[1], 0.075),
            (0.0, 0.0, 1.0),
            0.052,
            "glow",
            thickness=0.025,
            sides=5,
        )
        if ctx.lod >= 1:
            add_strut(
                b,
                (sign * guard_span * 0.70, guard_y + guard_lift * 0.35, 0.0),
                (sign * guard_span * 0.79, guard_y - 0.19, 0.0),
                0.09,
                0.15,
                "accent",
                0.97,
            )
        if ctx.lod >= 2:
            add_strut(
                b,
                (sign * guard_span * 0.61, guard_y + guard_lift * 0.65, 0.0),
                (sign * guard_span * 0.69, guard_y + 0.34, 0.0),
                0.07,
                0.13,
                "accent",
                0.97,
            )

    # --- Blade --------------------------------------------------------------
    base_levels = [
        (1.10, 0.245, 0.082),
        (1.43, 0.315, 0.105),
        (1.92, 0.300, 0.096),
        (2.40, 0.248, 0.078),
        (2.82, 0.172, 0.055),
    ]
    levels = [(y, w * rng.uniform(0.95, 1.05), t * rng.uniform(0.95, 1.05)) for y, w, t in base_levels]
    tip_y = 3.39 * rng.uniform(0.98, 1.025)

    def w_at(y: float) -> float:
        for (y0, w0, _), (y1, w1, _) in zip(levels, levels[1:]):
            if y0 <= y <= y1:
                u = (y - y0) / (y1 - y0)
                return w0 + (w1 - w0) * u
        if y > levels[-1][0]:
            u = (y - levels[-1][0]) / (tip_y - levels[-1][0])
            return levels[-1][1] * (1.0 - u)
        return levels[0][1]

    def t_at(y: float) -> float:
        for (y0, _, t0), (y1, _, t1) in zip(levels, levels[1:]):
            if y0 <= y <= y1:
                u = (y - y0) / (y1 - y0)
                return t0 + (t1 - t0) * u
        if y > levels[-1][0]:
            u = (y - levels[-1][0]) / (tip_y - levels[-1][0])
            return levels[-1][2] * (1.0 - u)
        return levels[0][2]

    rings: list[list[tuple[float, float, float]]] = []
    for y, w, t in levels:
        rings.append([(0.0, y, t), (w, y, 0.0), (0.0, y, -t), (-w, y, 0.0)])

    for k in range(len(rings) - 1):
        lower, upper = rings[k], rings[k + 1]
        for side in range(4):
            s_next = (side + 1) % 4
            role = "primary" if side in (0, 3) else ("light" if side == 1 else "primary")
            # Keep the forged-steel sides mostly uniform; the bright edge catches light.
            role = "primary"
            variation = 1.025 if side in (0, 3) else 0.975
            b.add_quad(lower[side], lower[s_next], upper[s_next], upper[side], role, variation)

    tip = (0.0, tip_y, 0.0)
    for side in range(4):
        b.add_triangle(rings[-1][side], rings[-1][(side + 1) % 4], tip, "light", 1.0)
    # Bottom cap (mostly hidden inside the guard).
    bottom_center = (0.0, levels[0][0], 0.0)
    for side in range(4):
        b.add_triangle(bottom_center, rings[0][(side + 1) % 4], rings[0][side], "dark", 0.96)

    # Glowing inlays on both faces of the blade.
    if ctx.lod == 0:
        runes = [(1.82, 0.42, 0.062)]
    elif ctx.lod == 1:
        runes = [(1.88, 0.45, 0.068), (2.52, 0.16, 0.038)]
    else:
        runes = [(1.43, 0.16, 0.036), (1.92, 0.44, 0.071), (2.54, 0.18, 0.040)]
    for y_c, half_len, half_w in runes:
        _diamond_patch(b, y_c, half_len, half_w, w_at, t_at, offset=0.014, role="glow")

    # Accent collar where the blade leaves the guard.
    add_box(b, (0.0, 1.195, 0.0), (0.60, 0.085, 0.225), "accent", 0.98)

    return b.build(scale=ctx.size)


RECIPE = Recipe(
    id="sword",
    name="符文短剑",
    name_en="Runic Shortsword",
    category="武器 / Weapon",
    description="菱形截面剑身、发光符文镶嵌、展翼护手与缠绕握柄，适合作为掉落武器。",
    tags=("weapon", "sword", "rune", "fantasy", "item"),
    default_palette="ember",
    example_prompt="一把刻着符文的余烬短剑，金色展翼护手与发光剑脊",
    collider="box",
    build=build,
)
