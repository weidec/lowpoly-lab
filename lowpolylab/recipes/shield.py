"""Round heraldic shield recipe."""

from __future__ import annotations

import math

from ..mesh import (
    Mesh,
    MeshBuilder,
    add_box,
    add_ico_sphere,
    add_oriented_disc,
    add_torus,
    mat_mul,
    mat_rotate_x,
    mat_translate,
)
from .base import Recipe, RecipeContext, sides_for


def build(ctx: RecipeContext) -> Mesh:
    rng = ctx.rng(606)
    b = MeshBuilder("shield")
    cy = 1.25
    R = 1.16 * rng.uniform(0.985, 1.02)
    depth_scale = rng.uniform(0.95, 1.05)
    sides = sides_for(ctx, 12, 16, 20)
    phase = rng.uniform(0.0, math.tau)

    ring_r = [R * 0.30, R * 0.59, R * 0.83, R]
    ring_z = [0.245 * depth_scale, 0.205 * depth_scale, 0.135 * depth_scale, 0.045 * depth_scale]
    back_outer_z = -0.085 * depth_scale
    back_center_z = -0.12 * depth_scale
    back_mid_r = R * 0.58
    back_mid_z = -0.122 * depth_scale
    front_center = (0.0, cy, 0.255 * depth_scale)

    def angle_at(j: int) -> float:
        return phase + j * math.tau / sides

    def front_point(radius: float, z: float, j: int) -> tuple[float, float, float]:
        a = angle_at(j)
        return (math.cos(a) * radius, cy + math.sin(a) * radius, z)

    def back_point(radius: float, z: float, j: int) -> tuple[float, float, float]:
        a = angle_at(j)
        return (math.cos(a) * radius, cy + math.sin(a) * radius, z)

    # --- Convex wooden front ------------------------------------------------
    for j in range(sides):
        j1 = (j + 1) % sides
        b.add_triangle(
            front_center,
            front_point(ring_r[0], ring_z[0], j),
            front_point(ring_r[0], ring_z[0], j1),
            "wood",
            1.0,
        )
    band_roles = ("wood", "wood", "painted", "wood")
    for band in range(3):
        r0, z0 = ring_r[band], ring_z[band]
        r1, z1 = ring_r[band + 1], ring_z[band + 1]
        for j in range(sides):
            j1 = (j + 1) % sides
            role = band_roles[band]
            variation = 1.0
            if role == "painted":
                role = "primary" if j % 2 == 0 else "secondary"
                variation = 0.99
            elif band == 1 and j % 3 == 0:
                variation = 0.93
            b.add_quad(
                front_point(r0, z0, j),
                front_point(r1, z1, j),
                front_point(r1, z1, j1),
                front_point(r0, z0, j1),
                role,
                variation,
            )

    # --- Outer side wall ----------------------------------------------------
    for j in range(sides):
        j1 = (j + 1) % sides
        b.add_quad(
            front_point(R, ring_z[3], j),
            back_point(R, back_outer_z, j),
            back_point(R, back_outer_z, j1),
            front_point(R, ring_z[3], j1),
            "dark",
            0.95,
        )

    # --- Slightly dished back -----------------------------------------------
    back_center = (0.0, cy, back_center_z)
    for j in range(sides):
        j1 = (j + 1) % sides
        b.add_triangle(
            back_center,
            back_point(back_mid_r, back_mid_z, j1),
            back_point(back_mid_r, back_mid_z, j),
            "dark",
            0.97,
        )
        b.add_quad(
            back_point(back_mid_r, back_mid_z, j1),
            back_point(R, back_outer_z, j1),
            back_point(R, back_outer_z, j),
            back_point(back_mid_r, back_mid_z, j),
            "wood",
            0.94,
        )

    # --- Iron rim -----------------------------------------------------------
    tube_sides = sides_for(ctx, 5, 6, 7)
    b.push(mat_mul(mat_translate(0.0, cy, 0.0), mat_rotate_x(math.pi * 0.5)))
    rim_phase = phase + math.pi / sides
    add_torus(
        b,
        R + 0.015,
        0.088 * depth_scale,
        sides,
        tube_sides,
        "metal",
        phase=rim_phase,
        variation=0.99,
    )
    b.pop()

    # --- Rivets on the rim --------------------------------------------------
    stud_count = sides_for(ctx, 6, 8, 12)
    stud_phase = phase + (math.pi / sides if ctx.lod == 1 else 0.0)
    for i in range(stud_count):
        a = stud_phase + i * math.tau / stud_count
        rr = R + 0.015
        pos = (math.cos(a) * rr, cy + math.sin(a) * rr, 0.078 * depth_scale)
        add_ico_sphere(b, pos, 0.058, "accent", subdiv=0, scale=(1.0, 1.0, 0.72))

    # --- Polished boss ------------------------------------------------------
    add_oriented_disc(
        b,
        (0.0, cy, 0.272 * depth_scale),
        (0.0, 0.0, 1.0),
        0.415,
        "dark",
        thickness=0.07,
        sides=sides,
        top_role="metal",
        phase=phase,
        variation=0.98,
    )
    b.push(mat_mul(mat_translate(0.0, cy, 0.365 * depth_scale), mat_rotate_x(math.pi * 0.5)))
    add_torus(b, 0.355, 0.060, sides, sides_for(ctx, 5, 6, 6), "accent", phase=phase + 0.2, variation=0.98)
    b.pop()
    add_ico_sphere(
        b,
        (0.0, cy, 0.345 * depth_scale),
        0.285,
        "accent",
        subdiv=1,
        scale=(1.0, 1.0, 0.72),
        variation=0.99,
    )
    add_oriented_disc(
        b,
        (0.0, cy, 0.548 * depth_scale),
        (0.0, 0.0, 1.0),
        0.098,
        "accent",
        thickness=0.055,
        sides=6,
        top_role="glow",
        phase=phase + 0.3,
        variation=0.98,
    )

    # Four (or eight) small gilded ornaments on the painted ring.
    ornament_count = 4 if ctx.lod < 2 else 8
    orn_phase = phase + math.pi / 4.0
    for i in range(ornament_count):
        a = orn_phase + i * math.tau / ornament_count
        rr = R * 0.755
        zz = 0.171 * depth_scale
        add_oriented_disc(
            b,
            (math.cos(a) * rr, cy + math.sin(a) * rr, zz),
            (0.0, 0.0, 1.0),
            0.076,
            "accent",
            thickness=0.036,
            sides=4,
            top_role="glow" if i % 2 == 0 else "accent",
            phase=0.35 + i * math.pi / 4.0,
            variation=0.98,
        )

    # --- Handle and brackets on the back ------------------------------------
    add_box(b, (0.0, cy, -0.205 * depth_scale), (0.86, 0.155, 0.155), "wood", 0.96)
    for x in (-0.43, 0.43):
        add_box(b, (x, cy, -0.155 * depth_scale), (0.115, 0.32, 0.17), "accent", 0.97)
    for x in (-0.20, 0.20):
        add_box(b, (x, cy, -0.29 * depth_scale), (0.065, 0.19, 0.035), "dark", 0.95)

    return b.build(scale=ctx.size)


RECIPE = Recipe(
    id="shield",
    name="纹章圆盾",
    name_en="Heraldic Round Shield",
    category="防具 / Armor",
    description="凸面木盾、彩绘纹章环、加厚铁包边、鎏金盾脐与背面握把，正反面都有完整结构。",
    tags=("armor", "shield", "heraldic", "wood", "item"),
    default_palette="royal",
    example_prompt="一面橡木圆盾，红蓝纹章环，金属包边与中央金色盾脐",
    collider="box",
    build=build,
)
