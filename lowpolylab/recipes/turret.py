"""Armored sentry turret / small robot recipe."""

from __future__ import annotations

import math

from ..mesh import (
    Mesh,
    MeshBuilder,
    add_box,
    add_ico_sphere,
    add_oriented_disc,
    add_strut,
    add_torus,
    lathe,
    mat_mul,
    mat_rotate_x,
    mat_rotate_y,
    mat_translate,
    ring_band,
)
from .base import Recipe, RecipeContext, sides_for


def build(ctx: RecipeContext) -> Mesh:
    rng = ctx.rng(1010)
    b = MeshBuilder("sentry_turret")
    base_phase = rng.uniform(-0.16, 0.16) + math.pi / 8.0
    foot_phase = rng.uniform(-0.10, 0.10) + math.pi / 4.0
    base_sides = sides_for(ctx, 6, 8, 10)
    column_sides = sides_for(ctx, 6, 8, 10)

    # --- Heavy pedestal -----------------------------------------------------
    base_profile = [
        (0.0, 0.0),
        (0.74, 0.0),
        (0.86, 0.09),
        (0.78, 0.22),
        (0.58, 0.40),
        (0.48, 0.50),
        (0.48, 0.60),
        (0.0, 0.60),
    ]
    base_roles = ("dark", "metal", "dark", "metal", "dark", "accent", "dark")
    lathe(
        b,
        base_profile,
        base_sides,
        lambda band, side: base_roles[band],
        phase=base_phase,
        variation=lambda band, side: 0.94 + 0.06 * ((side + band) % 3) / 2.0,
    )

    # Four outrigger feet with bolted pads.
    for i in range(4):
        angle = foot_phase + i * math.pi / 2.0
        dx, dz = math.sin(angle), math.cos(angle)
        start = (dx * 0.44, 0.43, dz * 0.44)
        end = (dx * 1.03, 0.075, dz * 1.03)
        add_strut(b, start, end, 0.20, 0.15, "metal", 0.98)
        b.push(mat_mul(mat_translate(dx * 1.07, 0.058, dz * 1.07), mat_rotate_y(angle)))
        add_box(b, (0.0, 0.0, 0.0), (0.43, 0.115, 0.34), "dark", 0.97)
        add_box(b, (0.0, 0.070, 0.10), (0.22, 0.045, 0.12), "accent", 0.98)
        add_ico_sphere(b, (0.13, 0.078, -0.09), 0.055, "accent", subdiv=0)
        b.pop()

    # Colored armor panels around the pedestal skirt.
    for i in range(4):
        angle = foot_phase + math.pi / 4.0 + i * math.pi / 2.0
        b.push(mat_mul(mat_rotate_y(angle), mat_translate(0.0, 0.292, 0.695)))
        add_box(b, (0.0, 0.0, 0.0), (0.33, 0.205, 0.10), "primary", 0.99)
        add_box(b, (0.0, 0.088, 0.030), (0.23, 0.045, 0.072), "accent", 0.98)
        add_ico_sphere(b, (0.0, -0.02, 0.060), 0.042, "dark", subdiv=0)
        b.pop()

    for i in range(4):
        angle = foot_phase + math.pi / 4.0 + i * math.pi / 2.0
        add_ico_sphere(
            b,
            (math.sin(angle) * 0.405, 0.612, math.cos(angle) * 0.405),
            0.055,
            "accent",
            subdiv=0,
        )

    # --- Swivel column ------------------------------------------------------
    column_profile = [
        (0.0, 0.0),
        (0.34, 0.0),
        (0.36, 0.06),
        (0.30, 0.25),
        (0.29, 0.42),
        (0.38, 0.46),
        (0.38, 0.55),
        (0.26, 0.59),
        (0.0, 0.59),
    ]
    column_roles = ("dark", "metal", "dark", "dark", "accent", "accent", "metal", "dark")
    b.push(mat_translate(0.0, 0.59, 0.0))
    lathe(
        b,
        column_profile,
        column_sides,
        lambda band, side: column_roles[band],
        phase=base_phase + 0.2,
        variation=lambda band, side: 0.95 + 0.05 * ((side + band) % 3) / 2.0,
    )
    b.pop()

    # Extra accent collar at the swivel joint.
    ring_band(
        b,
        lambda y: 0.345,
        1.135,
        1.195,
        column_sides,
        "metal",
        expand=0.032,
        inset=0.035,
        phase=base_phase + 0.3,
        variation=0.98,
    )

    # --- Rotating head ------------------------------------------------------
    pivot_y = 1.43 + rng.uniform(-0.035, 0.035)
    yaw = rng.uniform(-0.16, 0.16)
    pitch = -rng.uniform(0.025, 0.085)
    head_xf = mat_mul(
        mat_translate(0.0, pivot_y, 0.0),
        mat_mul(
            mat_rotate_y(yaw),
            mat_mul(mat_rotate_x(pitch), mat_translate(0.0, -pivot_y, 0.0)),
        ),
    )
    b.push(head_xf)
    head_w = 1.02 * rng.uniform(0.98, 1.025)
    head_d = 0.84
    head_h = 0.64

    # Main armored shell and dark under-chassis.
    add_box(b, (0.0, pivot_y, 0.0), (head_w, head_h, head_d), "primary", 0.99)
    add_box(b, (0.0, pivot_y - 0.30, 0.02), (head_w * 0.80, 0.17, head_d * 0.86), "dark", 0.96)
    add_box(b, (0.0, pivot_y + 0.345, -0.03), (head_w * 0.75, 0.105, 0.66), "secondary", 0.99)
    add_box(b, (0.0, pivot_y + 0.405, -0.05), (0.28, 0.050, 0.48), "accent", 0.98)

    # Layered cheek armor and glowing side marker lights.
    for sign in (-1.0, 1.0):
        add_box(b, (sign * (head_w * 0.5 + 0.055), pivot_y + 0.02, 0.01), (0.14, 0.48, 0.65), "secondary", 0.98)
        add_box(b, (sign * (head_w * 0.5 + 0.115), pivot_y + 0.165, 0.08), (0.060, 0.105, 0.46), "accent", 0.98)
        add_ico_sphere(b, (sign * (head_w * 0.5 + 0.135), pivot_y - 0.11, 0.15), 0.058, "accent", subdiv=0)
        add_oriented_disc(
            b,
            (sign * (head_w * 0.5 + 0.134), pivot_y - 0.11, -0.10),
            (sign, 0.0, 0.0),
            0.050,
            "dark",
            thickness=0.03,
            sides=5,
            top_role="glow",
            variation=0.97,
        )
    for sign in (-1.0, 1.0):
        add_box(b, (sign * 0.68, pivot_y + 0.0, -0.03), (0.055, 0.28, 0.42), "dark", 0.97)

    # Front visor frame and big cyclops sensor eye.
    add_box(b, (0.0, pivot_y + 0.10, head_d * 0.5 + 0.035), (0.80, 0.37, 0.10), "dark", 0.97)
    add_box(b, (0.0, pivot_y - 0.225, head_d * 0.5 + 0.02), (0.58, 0.14, 0.095), "metal", 0.98)
    for sign in (-1.0, 1.0):
        add_ico_sphere(b, (sign * 0.25, pivot_y - 0.225, head_d * 0.5 + 0.075), 0.043, "accent", subdiv=0)

    eye_sides = sides_for(ctx, 10, 12, 16)
    b.push(mat_mul(mat_translate(0.0, pivot_y + 0.10, head_d * 0.5 + 0.105), mat_rotate_x(math.pi * 0.5)))
    add_torus(b, 0.16, 0.047, eye_sides, sides_for(ctx, 4, 5, 6), "accent", phase=base_phase, variation=0.98)
    b.pop()
    add_ico_sphere(
        b,
        (0.0, pivot_y + 0.10, head_d * 0.5 + 0.090),
        0.14,
        "glow",
        subdiv=1,
        scale=(1.0, 1.0, 0.56),
        variation=0.99,
    )

    # Rear power pack with glowing vents.
    add_box(b, (0.0, pivot_y, -head_d * 0.5 - 0.10), (0.66, 0.45, 0.24), "dark", 0.97)
    add_box(b, (0.0, pivot_y + 0.225, -head_d * 0.5 - 0.10), (0.48, 0.06, 0.20), "accent", 0.98)
    for sign in (-1.0, 1.0):
        add_box(b, (sign * 0.17, pivot_y - 0.01, -head_d * 0.5 - 0.235), (0.085, 0.255, 0.035), "glow", 0.98)
        add_box(b, (sign * 0.29, pivot_y - 0.01, -head_d * 0.5 - 0.235), (0.035, 0.30, 0.035), "metal", 0.98)

    # Twin barrels poking through an armored mantlet.
    barrel_sides = sides_for(ctx, 8, 10, 12)
    barrel_len = 1.13 * rng.uniform(0.96, 1.04) * (1.0 + 0.035 * ctx.lod)
    barrel_y = pivot_y - 0.06
    barrel_z0 = 0.57
    add_box(b, (0.0, barrel_y + 0.01, 0.61), (0.72, 0.31, 0.24), "dark", 0.97)
    add_box(b, (0.0, barrel_y + 0.18, 0.60), (0.35, 0.055, 0.22), "accent", 0.98)
    barrel_profile = [
        (0.0, 0.0),
        (0.090, 0.0),
        (0.103, 0.045),
        (0.103, 0.50),
        (0.122, 0.512),
        (0.122, 0.615),
        (0.103, 0.627),
        (0.103, 0.94),
        (0.132, 0.953),
        (0.132, 1.055),
        (0.103, 1.068),
        (0.103, barrel_len - 0.01),
        (0.0, barrel_len - 0.01),
    ]
    barrel_roles = (
        "dark", "metal", "metal", "metal", "accent", "accent",
        "accent", "metal", "metal", "dark", "dark", "accent", "dark",
    )
    for sign in (-1.0, 1.0):
        b.push(mat_mul(mat_translate(sign * 0.215, barrel_y, barrel_z0), mat_rotate_x(math.pi * 0.5)))
        lathe(
            b,
            barrel_profile,
            barrel_sides,
            lambda band, side: barrel_roles[band],
            phase=base_phase + 0.15 * sign,
            variation=lambda band, side: 0.95 + 0.05 * ((side + band * 2) % 3) / 2.0,
        )
        b.pop()
        # A ring of accent bolts on the muzzle brake.
        b.push(mat_mul(mat_translate(sign * 0.215, barrel_y, barrel_z0 + 1.0), mat_rotate_x(math.pi * 0.5)))
        for k in range(3):
            theta = k * math.tau / 3.0 + 0.3
            add_ico_sphere(b, (math.sin(theta) * 0.132, 0.03, math.cos(theta) * 0.132), 0.031, "accent", subdiv=0)
        b.pop()

    # Antenna(e) and their glowing tips.
    antenna_end = (-0.49 - rng.uniform(0.0, 0.05), pivot_y + (0.74 if ctx.lod == 0 else 0.96) * rng.uniform(0.95, 1.05), -0.33)
    add_ico_sphere(b, (-0.35, pivot_y + 0.355, -0.22), 0.075, "accent", subdiv=0)
    add_strut(b, (-0.35, pivot_y + 0.35, -0.22), antenna_end, 0.044, 0.044, "metal", 0.97)
    add_ico_sphere(b, antenna_end, 0.078, "glow", subdiv=0, variation=0.99)
    if ctx.lod >= 2:
        second_end = (0.46, pivot_y + 0.67, -0.34)
        add_ico_sphere(b, (0.34, pivot_y + 0.35, -0.26), 0.060, "accent", subdiv=0)
        add_strut(b, (0.34, pivot_y + 0.35, -0.26), second_end, 0.036, 0.036, "metal", 0.97)
        add_ico_sphere(b, second_end, 0.060, "glow", subdiv=0, variation=0.99)
    b.pop()

    return b.build(scale=ctx.size)


RECIPE = Recipe(
    id="turret",
    name="哨戒炮塔",
    name_en="Sentry Turret",
    category="机械 / Machine",
    description="四足底座、旋转装甲炮头、双联炮管、独眼传感器与外露天线，完整的哨戒机器人。",
    tags=("robot", "turret", "mech", "sci-fi", "machine"),
    default_palette="frost",
    example_prompt="一座自动哨戒炮塔，蓝色装甲和双联炮管，独眼传感器发着光",
    collider="box",
    build=build,
)
