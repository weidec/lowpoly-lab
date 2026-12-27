"""Oak barrel with iron hoops and a brass tap."""

from __future__ import annotations

import math

from ..mesh import (
    Mesh,
    MeshBuilder,
    add_box,
    add_ico_sphere,
    lathe,
    mat_mul,
    mat_rotate_x,
    mat_translate,
    ring_band,
)
from .base import Recipe, RecipeContext, sides_for


def build(ctx: RecipeContext) -> Mesh:
    rng = ctx.rng(808)
    b = MeshBuilder("barrel")
    sides = sides_for(ctx, 10, 12, 16)
    height = 2.25 * rng.uniform(0.97, 1.03)
    r_end = 0.73 * rng.uniform(0.97, 1.03)
    r_mid = 0.96 * rng.uniform(0.97, 1.03)
    phase = rng.uniform(0.0, math.tau)

    def radius_at_y(y: float) -> float:
        frac = min(1.0, max(0.0, y / height))
        return r_end + (r_mid - r_end) * (math.sin(math.pi * frac) ** 0.74)

    wood_levels = [0.0, 0.035, 0.08, 0.17, 0.20, 0.29, 0.38, 0.50, 0.62, 0.71, 0.80, 0.83, 0.92, 0.965, 1.0]
    profile: list[tuple[float, float]] = [(0.0, 0.0)]
    for frac in wood_levels:
        profile.append((radius_at_y(frac * height), frac * height))
    profile.append((0.0, height))

    def wood_tone(band: int, side: int) -> float:
        # Each vertical stave keeps its tone over all height bands.
        return 0.92 + 0.08 * ((side * 5 + 1) % 3) / 2.0

    lathe(
        b,
        profile,
        sides,
        "wood",
        phase=phase,
        variation=wood_tone,
    )

    # --- Iron hoops ---------------------------------------------------------
    hoops = [(0.08, 0.17), (0.29, 0.38), (0.62, 0.71), (0.83, 0.92)]
    for h0, h1 in hoops:
        y0, y1 = h0 * height, h1 * height
        ring_band(
            b,
            radius_at_y,
            y0,
            y1,
            sides,
            "metal",
            expand=0.036,
            inset=0.032,
            phase=phase,
            variation=0.98,
        )

    # Small brass rivets on the two middle hoops.
    rivets_per_hoop = sides_for(ctx, 2, 3, 4)
    for hoop_index in (1, 2):
        h_mid = (hoops[hoop_index][0] + hoops[hoop_index][1]) * 0.5 * height
        rr = radius_at_y(h_mid) + 0.036 + 0.008
        for k in range(rivets_per_hoop):
            step = math.tau / sides
            angle = phase + (2 * k + 1 + (hoop_index % 2)) * step * 0.5 + step * 0.5
            # Snap rivets to the middle of a stave facet.
            angle = phase + (math.floor((angle - phase) / step) + 0.5) * step
            add_ico_sphere(
                b,
                (math.sin(angle) * rr, h_mid, math.cos(angle) * rr),
                0.046,
                "accent",
                subdiv=0,
                scale=(1.0, 1.0, 0.72),
            )

    # --- Raised lid planks --------------------------------------------------
    strip_count = sides_for(ctx, 2, 3, 4)
    strip_w = 0.17 if strip_count <= 3 else 0.13
    gap = 0.028
    for i in range(strip_count):
        x = (i - (strip_count - 1) / 2.0) * (strip_w + gap)
        chord = 2.0 * math.sqrt(max(0.04, r_end * r_end - x * x)) * 0.92
        add_box(
            b,
            (x, height + 0.014, 0.0),
            (strip_w, 0.032, chord),
            "wood",
            0.93 + 0.05 * (i % 3),
        )

    # --- Brass tap at the front ---------------------------------------------
    tap_h = rng.uniform(0.56, 0.66)
    tap_y = tap_h * height
    tap_z = radius_at_y(tap_y) - 0.045
    b.push(mat_mul(mat_translate(0.0, tap_y, tap_z), mat_rotate_x(math.pi * 0.5)))
    tap_profile = [
        (0.0, 0.0),
        (0.105, 0.0),
        (0.118, 0.06),
        (0.118, 0.21),
        (0.086, 0.25),
        (0.0, 0.25),
    ]

    def tap_roles(band: int, side: int) -> str:
        if band == 0:
            return "dark"
        if band == 3:
            return "accent"
        return "metal"

    lathe(b, tap_profile, 8, tap_roles, phase=rng.uniform(-0.15, 0.15), variation=0.98)
    b.pop()

    handle_z = tap_z + 0.18
    add_box(b, (0.0, tap_y + 0.175, handle_z), (0.072, 0.18, 0.075), "accent", 0.98)
    add_box(b, (0.0, tap_y + 0.282, handle_z), (0.38, 0.082, 0.095), "accent", 0.98)
    for sx in (-1.0, 1.0):
        add_ico_sphere(
            b,
            (sx * 0.205, tap_y + 0.282, handle_z),
            0.055,
            "dark",
            subdiv=0,
        )

    return b.build(scale=ctx.size)


RECIPE = Recipe(
    id="barrel",
    name="橡木酒桶",
    name_en="Oak Barrel",
    category="道具 / Prop",
    description="鼓腹木板桶身、四道闭合铁箍、铆钉、顶部拼板与黄铜龙头，酒馆与地牢通用。",
    tags=("prop", "barrel", "wood", "tavern", "container"),
    default_palette="ember",
    example_prompt="一只橡木酒桶，四道铁箍和铆钉，正面装着黄铜龙头",
    collider="box",
    build=build,
)
