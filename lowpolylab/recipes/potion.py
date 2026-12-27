"""Glowing round potion bottle recipe."""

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
    mat_mul,
    mat_rotate_x,
    mat_rotate_y,
    mat_rotate_z,
    mat_translate,
    ring_band,
)
from .base import Recipe, RecipeContext, sides_for


def _radius_lookup(profile: list[tuple[float, float]]):
    points = [(r, y) for r, y in profile if r > 0]
    points.sort(key=lambda p: p[1])

    def radius_at(y: float) -> float:
        if y <= points[0][1]:
            return points[0][0]
        for (r0, y0), (r1, y1) in zip(points, points[1:]):
            if y0 <= y <= y1:
                u = (y - y0) / (y1 - y0) if y1 > y0 else 0.0
                return r0 + (r1 - r0) * u
        return points[-1][0]

    return radius_at


def build(ctx: RecipeContext) -> Mesh:
    rng = ctx.rng(909)
    b = MeshBuilder("potion")
    sides = sides_for(ctx, 10, 12, 14)
    phase = rng.uniform(0.0, math.tau)
    bottle_scale = rng.uniform(0.97, 1.03)

    # --- Wooden display coaster --------------------------------------------
    coaster_profile = [
        (0.0, 0.0),
        (0.62, 0.0),
        (0.66, 0.035),
        (0.62, 0.085),
        (0.56, 0.10),
        (0.0, 0.10),
    ]
    lathe(
        b,
        coaster_profile,
        sides,
        lambda band, side: "accent" if band == 1 else ("dark" if band == 3 else "wood"),
        phase=phase + 0.2,
        variation=lambda band, side: 0.94 + 0.05 * (side % 3),
    )

    # --- Bottle body --------------------------------------------------------
    def sy(v: float) -> float:
        # Scale everything above the coaster around the bottle bottom.
        return 0.10 + (v - 0.10) * bottle_scale

    body_profile = [
        (0.0, sy(0.10)),
        (0.37, sy(0.10)),
        (0.47, sy(0.145)),
        (0.64, sy(0.36)),
        (0.72, sy(0.66)),
        (0.72, sy(0.88)),
        (0.64, sy(1.06)),
        (0.46, sy(1.22)),
        (0.30, sy(1.36)),
        (0.255, sy(1.46)),
        (0.255, sy(1.62)),
        (0.295, sy(1.68)),
        (0.295, sy(1.75)),
        (0.235, sy(1.755)),
        (0.0, sy(1.66)),
    ]

    def body_roles(band: int, side: int) -> str:
        if band == 0:
            return "light"
        if band <= 5:
            return "secondary" if side % 5 == 0 and band in (1, 2) else "primary"
        if band <= 9:
            return "light" if side % 4 else "secondary"
        if band <= 11:
            return "accent"
        if band == 12:
            return "dark"
        return "dark" if side % 2 == 0 else "light"

    lathe(
        b,
        body_profile,
        sides,
        body_roles,
        phase=phase,
        variation=lambda band, side: 0.94 + 0.06 * ((side * 3 + band) % 3),
    )

    radius_at = _radius_lookup(body_profile[:13])

    # The glowing liquid surface wraps around the widest shoulder.
    surface_y = sy(1.06)
    ring_band(
        b,
        lambda y: 0.622 * bottle_scale,
        surface_y - 0.036,
        surface_y + 0.020,
        sides,
        "glow",
        expand=0.030,
        inset=0.036,
        phase=phase,
        variation=0.99,
    )

    # Glassy/bubble bumps on the front of the round bulb.
    bubble_count = sides_for(ctx, 3, 5, 7)
    for i in range(bubble_count):
        angle = rng.uniform(-1.05, 1.05)
        y = sy(rng.uniform(0.27, 0.99)) if i > 1 else sy(0.42 + 0.29 * i)
        rr = radius_at(y) * 0.985
        radius = rng.uniform(0.042, 0.074) * bottle_scale
        add_ico_sphere(
            b,
            (math.sin(angle) * rr, y, math.cos(angle) * rr),
            radius,
            "glow" if i % 3 == 2 else "light",
            subdiv=0,
            variation=0.98,
        )

    # --- Cork ---------------------------------------------------------------
    cork_profile = [
        (0.0, sy(1.715)),
        (0.205, sy(1.715)),
        (0.232, sy(1.79)),
        (0.246, sy(1.985)),
        (0.222, sy(2.022)),
        (0.0, sy(2.022)),
    ]
    lathe(
        b,
        cork_profile,
        sides_for(ctx, 8, 9, 10),
        lambda band, side: "dark" if band == 0 else ("accent" if band == 4 and side % 3 == 0 else "wood"),
        phase=phase + 0.3,
        variation=lambda band, side: 0.93 + 0.06 * ((side + band) % 3),
    )

    # Twine around the neck.
    twine_y = sy(1.475)
    for offset, thickness, role in ((0.0, 0.050, "wood"), (0.043, 0.036, "accent")):
        ring_band(
            b,
            lambda y: 0.270,
            twine_y + offset - thickness * 0.5,
            twine_y + offset + thickness * 0.5,
            sides,
            role,
            expand=0.032,
            inset=0.026,
            phase=phase + offset,
            variation=0.97,
        )

    # --- Hanging rune tag ---------------------------------------------------
    tag_center = (0.56, 1.25, 0.40)
    tag_matrix = mat_mul(
        mat_translate(*tag_center),
        mat_mul(mat_rotate_y(0.14), mat_rotate_z(-0.19)),
    )
    tag_top = (
        tag_center[0] - math.sin(-0.19) * 0.195,
        tag_center[1] + math.cos(-0.19) * 0.195,
        tag_center[2] + 0.02,
    )
    add_strut(b, (0.215, twine_y + 0.01, 0.17), tag_top, 0.024, 0.024, "wood", 0.95)
    b.push(tag_matrix)
    add_box(b, (0.0, 0.0, -0.020), (0.335, 0.43, 0.048), "accent", 0.98)
    add_box(b, (0.0, 0.0, 0.010), (0.285, 0.38, 0.050), "light", 0.98)
    add_oriented_disc(
        b,
        (0.0, 0.035, 0.036),
        (0.0, 0.0, 1.0),
        0.062,
        "accent",
        thickness=0.028,
        sides=4,
        top_role="glow",
        phase=0.0,
        variation=0.97,
    )
    for line_y in (-0.075, -0.118, -0.158):
        add_box(b, (0.0, line_y, 0.036), (0.155 if line_y != -0.158 else 0.095, 0.022, 0.022), "accent", 0.95)
    add_oriented_disc(
        b,
        (0.0, 0.186, -0.001),
        (0.0, 0.0, 1.0),
        0.032,
        "accent",
        thickness=0.04,
        sides=6,
        top_role="dark",
        variation=0.96,
    )
    b.pop()

    # --- Drifting luminous bubbles -----------------------------------------
    orb_count = sides_for(ctx, 4, 7, 11)
    for i in range(orb_count):
        angle = i * 2.399963 + rng.uniform(-0.3, 0.3)
        ring = rng.uniform(0.92, 1.36)
        ox = math.sin(angle) * ring
        oz = math.cos(angle) * ring
        oy = rng.uniform(0.62, 2.45)
        radius = rng.uniform(0.030, 0.068)
        add_ico_sphere(b, (ox, sy(oy), oz), radius, "glow" if i % 3 else "light", subdiv=0, variation=0.98)

    return b.build(scale=ctx.size)


RECIPE = Recipe(
    id="potion",
    name="荧光魔药",
    name_en="Glow Elixir",
    category="消耗品 / Consumable",
    description="圆肚玻璃瓶、分层发光药液、气泡、软木塞、麻绳与悬挂符文标签，带木质杯垫。",
    tags=("item", "potion", "bottle", "magic", "consumable"),
    default_palette="arcane",
    example_prompt="一瓶荧光魔法药水，圆肚玻璃瓶装着发光液体，软木塞和符文标签",
    collider="box",
    build=build,
)
