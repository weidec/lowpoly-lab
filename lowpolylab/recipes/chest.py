"""Treasure chest recipe."""

from __future__ import annotations

import math

from ..mesh import (
    Mesh,
    MeshBuilder,
    add_arch_band_boxes,
    add_arch_x,
    add_box,
    add_ico_sphere,
    add_oriented_disc,
    add_torus,
    mat_mul,
    mat_rotate_z,
    mat_translate,
)
from .base import Recipe, RecipeContext, sides_for


def build(ctx: RecipeContext) -> Mesh:
    rng = ctx.rng(707)
    b = MeshBuilder("chest")
    width = 2.12 * rng.uniform(0.985, 1.015)
    depth = 1.34 * rng.uniform(0.97, 1.03)
    body_height = 0.90
    body_cy = 0.19 + body_height * 0.5
    body_bottom = 0.19
    body_top = body_bottom + body_height

    # --- Plank body ---------------------------------------------------------
    # Dark inner core shows through the small seams between plank boxes.
    add_box(b, (0.0, body_cy, 0.0), (1.97, body_height, 1.24), "dark", 0.96)

    plank_count = 5
    board_w = width / plank_count - 0.022
    pitch = width / plank_count
    for layer in (1.0, -1.0):
        for i in range(plank_count):
            x = (i - (plank_count - 1) / 2.0) * pitch
            variation = 0.94 + 0.06 * ((i * 2 + (0 if layer > 0 else 1)) % 3) / 2.0
            add_box(
                b,
                (x, body_cy, layer * (depth * 0.5 - 0.062)),
                (board_w, body_height, 0.105),
                "wood",
                variation,
            )

    side_plank_count = 3
    side_pitch = depth / side_plank_count
    for side in (1.0, -1.0):
        for i in range(side_plank_count):
            z = (i - (side_plank_count - 1) / 2.0) * side_pitch
            add_box(
                b,
                (side * (width * 0.5 - 0.052), body_cy, z),
                (0.10, body_height, side_pitch - 0.025),
                "wood",
                0.95 + 0.04 * (i % 2),
            )

    # --- Metal corners, feet, base and top rails ----------------------------
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            add_box(
                b,
                (sx * (width * 0.5 - 0.075), body_cy + 0.005, sz * (depth * 0.5 - 0.045)),
                (0.135, body_height + 0.04, 0.14),
                "metal",
                0.98,
            )
            add_box(b, (sx * 0.86, 0.065, sz * 0.53), (0.23, 0.13, 0.27), "dark", 0.96)

    add_box(b, (0.0, 0.185, 0.0), (width + 0.13, 0.11, depth + 0.13), "dark", 0.96)
    add_box(b, (0.0, body_top + 0.045, 0.0), (width + 0.12, 0.09, depth + 0.12), "accent", 0.98)

    # --- Barrel-vault lid ---------------------------------------------------
    arch_segments = sides_for(ctx, 6, 8, 10)
    x0, x1 = -(width * 0.5 + 0.01), width * 0.5 + 0.01
    y_center = body_top + 0.045
    arch_r = depth * 0.5 - 0.045 + rng.uniform(-0.01, 0.015)
    add_arch_x(b, x0, x1, y_center, arch_r, "wood", segments=arch_segments, variation=0.985)

    # Chunky faceted gold hoops wrapping the lid and dropping down the front/back.
    band_count = sides_for(ctx, 3, 3, 5)
    band_xs = [(-0.72 + i * 0.36) * width / 2.12 for i in range(3)] if band_count == 3 else [
        -0.82 * width / 2.12, -0.41 * width / 2.12, 0.0, 0.41 * width / 2.12, 0.82 * width / 2.12
    ]
    band_xs = [x + rng.uniform(-0.012, 0.012) for x in band_xs]
    add_arch_band_boxes(
        b,
        band_xs,
        width=0.12,
        y_center=y_center,
        radius=arch_r,
        thickness=0.060,
        segments=arch_segments,
        role="accent",
        variation=0.98,
    )
    for x in band_xs:
        for sz in (1.0, -1.0):
            add_box(
                b,
                (x, (body_bottom + body_top) * 0.5 + 0.005, sz * (depth * 0.5 + 0.012)),
                (0.112, body_height + 0.01, 0.036),
                "accent",
                0.98,
            )

    # --- Front lock plate ---------------------------------------------------
    front_z = depth * 0.5
    add_box(b, (0.0, 1.025, front_z + 0.048), (0.34, 0.37, 0.10), "metal", 0.99)
    add_box(b, (0.0, 1.158, front_z + 0.060), (0.21, 0.19, 0.064), "accent", 0.98)
    add_oriented_disc(
        b,
        (0.0, 1.028, front_z + 0.102),
        (0.0, 0.0, 1.0),
        0.060,
        "dark",
        thickness=0.036,
        sides=6,
        top_role="dark",
        phase=0.0,
        variation=0.96,
    )
    add_box(b, (0.0, 0.954, front_z + 0.095), (0.038, 0.118, 0.04), "dark", 0.96)
    add_oriented_disc(
        b,
        (0.0, 1.112, front_z + 0.096),
        (0.0, 0.0, 1.0),
        0.047,
        "accent",
        thickness=0.034,
        sides=5,
        top_role="glow",
        variation=0.98,
    )

    # --- Back hinges --------------------------------------------------------
    for x in (-0.44, 0.44):
        add_box(b, (x, y_center + 0.005, -(depth * 0.5 + 0.018)), (0.23, 0.155, 0.075), "metal", 0.98)
        add_box(b, (x, y_center - 0.072, -(depth * 0.5 + 0.032)), (0.11, 0.085, 0.045), "dark", 0.97)

    # --- Side carry handles -------------------------------------------------
    handle_y = 0.89
    for side in (1.0, -1.0):
        add_box(
            b,
            (side * (width * 0.5 + 0.005), handle_y + 0.115, 0.0),
            (0.095, 0.14, 0.25),
            "accent",
            0.98,
        )
        b.push(
            mat_mul(
                mat_translate(side * (width * 0.5 + 0.07), handle_y, 0.0),
                mat_rotate_z(math.pi * 0.5),
            )
        )
        add_torus(b, 0.205, 0.046, 8, 4, "metal", phase=rng.uniform(-0.12, 0.12), variation=0.98)
        b.pop()

    # --- Top-rail rivets ----------------------------------------------------
    rivet_count = sides_for(ctx, 3, 5, 7)
    for i in range(rivet_count):
        x = (i - (rivet_count - 1) / 2.0) * 0.27
        if any(abs(x - bx) < 0.09 for bx in band_xs):
            continue
        add_ico_sphere(
            b,
            (x, body_top + 0.09, front_z + 0.068),
            0.042,
            "accent",
            subdiv=0,
            scale=(1.0, 1.0, 0.7),
        )

    # Small brass bumper plates on the two lid end caps.
    for side in (-1.0, 1.0):
        add_box(
            b,
            (side * (width * 0.5 + 0.026), y_center + arch_r * 0.44, 0.0),
            (0.045, 0.105, 0.62),
            "metal",
            0.98,
        )

    return b.build(scale=ctx.size)


RECIPE = Recipe(
    id="chest",
    name="皇家宝箱",
    name_en="Treasure Chest",
    category="道具 / Prop",
    description="木板拼接的拱盖宝箱，配鎏金包边、锁孔、背面铰链与可抓握的侧提环。",
    tags=("prop", "chest", "treasure", "wood", "fantasy"),
    default_palette="royal",
    example_prompt="一只皇家宝箱，橡木板与金色包边，正面有锁孔和发光宝石",
    collider="box",
    build=build,
)
