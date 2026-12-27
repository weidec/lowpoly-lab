"""Layered low-poly pine tree recipe."""

from __future__ import annotations

import math
import random

from ..mesh import (
    Mesh,
    MeshBuilder,
    add_ico_sphere,
    add_strut,
    lathe,
    mat_mul,
    mat_rotate_y,
    mat_translate,
    seeded_jitter,
)
from .base import Recipe, RecipeContext, sides_for


def _add_tier(
    b: MeshBuilder,
    *,
    y_base: float,
    radius: float,
    height: float,
    sides: int,
    rng: random.Random,
    is_top: bool,
) -> None:
    profile = [
        (0.0, -0.17 * height),
        (radius * 0.48, -0.075 * height),
        (radius * 0.90, -0.025 * height),
        (radius, 0.075 * height),
        (radius * 0.60, 0.43 * height),
        (0.0, height),
    ]

    def radial(level: int, segment: int) -> float:
        if level in (2, 3):
            # Alternating long/short needles give a serrated, layered skirt.
            return 1.0 if segment % 2 == 0 else 0.85
        if level == 4:
            return 1.0 if segment % 2 == 0 else 0.92
        return 1.0

    def roles(band: int, side: int) -> str:
        if band <= 1:
            return "dark" if (side + band) % 3 == 0 else "moss"
        if band == 2:
            return "primary" if side % 2 == 0 else "moss"
        if band == 3:
            return "primary" if side % 3 else "secondary"
        if is_top and side % 3 == 0:
            return "light"
        return "secondary" if side % 2 == 0 else "primary"

    def tone(band: int, side: int) -> float:
        return 0.93 + 0.07 * ((side * 5 + band * 3) % 3)

    b.push(mat_translate(rng.uniform(-0.055, 0.055), y_base, rng.uniform(-0.055, 0.055)))
    lathe(
        b,
        profile,
        sides,
        roles,
        phase=rng.uniform(0.0, math.tau),
        twist=rng.uniform(-0.18, 0.18),
        radial=radial,
        variation=tone,
    )
    b.pop()


def build(ctx: RecipeContext) -> Mesh:
    rng = ctx.rng(202)
    b = MeshBuilder("pine_tree")
    phase = rng.uniform(0.0, math.tau)

    # Root flares: angular buttress struts around the trunk.
    root_count = sides_for(ctx, 4, 5, 6)
    root_phase = rng.uniform(0.0, math.tau)
    for i in range(root_count):
        angle = root_phase + i * math.tau / root_count + rng.uniform(-0.18, 0.18)
        reach = rng.uniform(0.70, 0.90)
        start = (math.sin(angle) * 0.20, rng.uniform(0.26, 0.40), math.cos(angle) * 0.20)
        end = (math.sin(angle) * reach, 0.02, math.cos(angle) * reach)
        add_strut(b, start, end, rng.uniform(0.19, 0.25), rng.uniform(0.17, 0.22), "wood", 0.97)

    # Trunk with a flared, faceted base.
    trunk_sides = sides_for(ctx, 7, 8, 10)
    trunk_profile = [
        (0.0, 0.0),
        (0.58, 0.0),
        (0.44, 0.20),
        (0.31, 0.55),
        (0.24, 1.20),
        (0.18, 2.35),
        (0.0, 2.35),
    ]

    def trunk_radial(level: int, segment: int) -> float:
        if level in (1, 2, 3):
            return 1.05 if segment % 3 == 0 else (0.94 if segment % 3 == 1 else 1.0)
        return 1.0

    def trunk_roles(band: int, side: int) -> str:
        if band <= 1 and side % 4 == 0:
            return "dark"
        if band >= 4 and side % 4 == 1:
            return "dark"
        return "wood"

    lathe(
        b,
        trunk_profile,
        trunk_sides,
        trunk_roles,
        phase=phase,
        twist=rng.uniform(-0.22, 0.22),
        radial=trunk_radial,
        variation=lambda band, side: 0.95 + 0.05 * ((side + band) % 3),
    )

    # Stacked conical foliage tiers.
    tier_count = sides_for(ctx, 3, 4, 5)
    tier_sides = sides_for(ctx, 7, 9, 11)
    for i in range(tier_count):
        t = i / max(1, tier_count - 1)
        radius = 1.60 * (1.0 - 0.47 * t) * rng.uniform(0.94, 1.06)
        height = 1.68 * (1.0 - 0.10 * t) * rng.uniform(0.95, 1.05)
        y_base = 1.06 + i * 0.625 + rng.uniform(-0.035, 0.035)
        _add_tier(
            b,
            y_base=y_base,
            radius=radius,
            height=height,
            sides=tier_sides,
            rng=rng,
            is_top=i == tier_count - 1,
        )

    # A few mossy stones around the roots give scale and ground the asset.
    stone_count = sides_for(ctx, 2, 3, 4)
    stone_phase = rng.uniform(0.0, math.tau)
    for i in range(stone_count):
        angle = stone_phase + i * math.tau / stone_count + rng.uniform(-0.3, 0.3)
        ring = rng.uniform(0.62, 0.88)
        size = rng.uniform(0.15, 0.27)
        b.push(
            mat_mul(
                mat_translate(math.sin(angle) * ring, size * 0.42, math.cos(angle) * ring),
                mat_rotate_y(rng.uniform(0.0, math.tau)),
            )
        )
        add_ico_sphere(
            b,
            (0.0, 0.0, 0.0),
            size,
            "stone",
            subdiv=0,
            scale=(1.1, 0.68, 0.92),
            jitter=seeded_jitter(rng, 0.16),
            role_fn=lambda n, c: "moss" if n[1] > 0.48 else ("dark" if n[1] < -0.35 else "stone"),
        )
        b.pop()

    return b.build(scale=ctx.size)


RECIPE = Recipe(
    id="pine_tree",
    name="层叠松树",
    name_en="Tiered Pine",
    category="植被 / Foliage",
    description="锯齿裙边的层叠针叶、扭转树干与板根，低模森林的基础树种。",
    tags=("nature", "tree", "pine", "foliage", "environment"),
    default_palette="verdant",
    example_prompt="一棵森语松树，层叠的针叶树冠与粗壮板根，适合森林场景",
    collider="box",
    build=build,
)
