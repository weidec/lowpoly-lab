"""Moss-covered boulder with a small ore vein and grass tufts."""

from __future__ import annotations

import math
import random

from ..mesh import (
    Mesh,
    MeshBuilder,
    add_cone,
    add_ico_sphere,
    lathe,
    mat_align_y,
    mat_mul,
    mat_rotate_x,
    mat_rotate_y,
    mat_rotate_z,
    mat_translate,
    seeded_jitter,
)
from .base import Recipe, RecipeContext, sides_for


def _add_ore_shard(
    b: MeshBuilder,
    base: tuple[float, float, float],
    normal: tuple[float, float, float],
    height: float,
    radius: float,
    rng: random.Random,
    glowing: bool,
) -> None:
    align, _ = mat_align_y((0.0, 0.0, 0.0), normal)
    profile = [
        (0.0, 0.0),
        (radius * 0.85, 0.0),
        (radius, height * 0.22),
        (radius * 0.86, height * 0.72),
        (0.0, height),
    ]
    body = "glow" if glowing else "primary"
    tip = "glow" if glowing else "light"

    def roles(band: int, side: int) -> str:
        if band == 3:
            return tip
        if band == 2 and side % 3 == 0:
            return "secondary"
        return body

    b.push(mat_mul(mat_translate(*base), align))
    lathe(
        b,
        profile,
        5,
        roles,
        phase=rng.uniform(0.0, math.tau),
        twist=rng.uniform(-0.12, 0.12),
        variation=lambda band, side: 0.95 + 0.05 * ((side + band) % 3),
    )
    b.pop()


def build(ctx: RecipeContext) -> Mesh:
    rng = ctx.rng(303)
    b = MeshBuilder("mossy_rock")

    # (offset x, offset z, radius, y-scale, subdiv, jitter amount, moss threshold)
    if ctx.lod == 0:
        rocks = [
            (0.0, 0.0, 1.36, 0.86, 1, 0.14, 0.46),
            (0.98, 0.18, 0.78, 0.82, 0, 0.17, 0.52),
            (-0.92, 0.30, 0.66, 0.78, 0, 0.18, 0.52),
        ]
    elif ctx.lod == 1:
        rocks = [
            (0.0, 0.0, 1.42, 0.86, 1, 0.14, 0.46),
            (1.02, 0.18, 0.80, 0.82, 1, 0.17, 0.52),
            (-0.96, 0.30, 0.68, 0.78, 1, 0.18, 0.52),
            (0.10, 0.93, 0.44, 0.74, 0, 0.20, 0.58),
        ]
    else:
        rocks = [
            (0.0, 0.0, 1.42, 0.86, 2, 0.14, 0.46),
            (1.04, 0.18, 0.82, 0.82, 1, 0.17, 0.52),
            (-0.98, 0.28, 0.70, 0.78, 1, 0.18, 0.52),
            (0.18, -0.98, 0.62, 0.80, 1, 0.18, 0.56),
            (0.12, 0.94, 0.44, 0.74, 0, 0.20, 0.58),
        ]

    main_center = (0.0, 1.04, 0.0)
    main_radius = rocks[0][2]
    for index, (ox, oz, radius, y_scale, subdiv, amount, threshold) in enumerate(rocks):
        cy = radius * y_scale * (0.83 if index == 0 else 0.78)
        x_scale = 1.22 if index == 0 else rng.uniform(0.95, 1.18)
        z_scale = 0.98 if index == 0 else rng.uniform(0.86, 1.12)
        phase = rng.uniform(0.0, math.tau)

        def role_fn(normal, centroid, _phase=phase, _threshold=threshold):
            wave = math.sin(centroid[0] * 4.8 + centroid[2] * 3.7 + _phase)
            if normal[1] > _threshold + 0.17 * wave:
                return "moss"
            if normal[1] > _threshold - 0.08 and wave > 0.78:
                return "moss"
            if normal[1] < -0.36 or (wave < -0.72 and normal[1] < 0.1):
                return "dark"
            return "stone"

        b.push(
            mat_mul(
                mat_translate(ox, cy, oz),
                mat_rotate_y(rng.uniform(0.0, math.tau)),
            )
        )
        add_ico_sphere(
            b,
            (0.0, 0.0, 0.0),
            radius,
            "stone",
            subdiv=subdiv,
            scale=(x_scale, y_scale, z_scale),
            jitter=seeded_jitter(rng, amount),
            role_fn=role_fn,
            variation=0.98,
        )
        b.pop()

    # Ore shards peek out of the front-right shoulder of the main boulder.
    shard_count = sides_for(ctx, 2, 3, 5)
    for i in range(shard_count):
        dx = rng.uniform(0.08, 0.48)
        dy = rng.uniform(0.06, 0.40)
        dz = math.sqrt(max(0.16, 1.0 - dx * dx - dy * dy))
        radial = (dx, dy, dz)
        base = (
            main_center[0] + radial[0] * 1.22 * main_radius * 0.915,
            main_center[1] + radial[1] * 0.86 * main_radius * 0.915,
            main_center[2] + radial[2] * 0.98 * main_radius * 0.915,
        )
        normal = (radial[0] / 1.22, radial[1] / 0.86, radial[2] / 0.98)
        length = math.sqrt(sum(v * v for v in normal))
        normal = (normal[0] / length, normal[1] / length, normal[2] / length)
        height = rng.uniform(0.52, 0.86) * (1.0 + 0.06 * i)
        _add_ore_shard(b, base, normal, height, rng.uniform(0.125, 0.185), rng, glowing=(i == 1))

    # Sparse grass tufts hug the base.
    tuft_count = sides_for(ctx, 2, 4, 7)
    tuft_phase = rng.uniform(0.0, math.tau)
    for i in range(tuft_count):
        angle = tuft_phase + i * math.tau / tuft_count + rng.uniform(-0.25, 0.25)
        ring = rng.uniform(1.15, 1.52)
        gx, gz = math.sin(angle) * ring, math.cos(angle) * ring * 0.86
        for blade in range(2):
            b.push(
                mat_mul(
                    mat_translate(gx + rng.uniform(-0.07, 0.07), 0.0, gz + rng.uniform(-0.07, 0.07)),
                    mat_mul(
                        mat_rotate_y(rng.uniform(0.0, math.tau)),
                        mat_mul(mat_rotate_z(rng.uniform(-0.22, 0.22)), mat_rotate_x(rng.uniform(-0.28, 0.28))),
                    ),
                )
            )
            add_cone(b, rng.uniform(0.05, 0.075), rng.uniform(0.26, 0.44), 4, "moss", phase=rng.uniform(0, math.tau))
            b.pop()

    return b.build(scale=ctx.size)


RECIPE = Recipe(
    id="mossy_rock",
    name="苔藓巨石",
    name_en="Mossbound Boulder",
    category="环境 / Environment",
    description="多块不规则岩体堆叠，苔藓覆盖顶面，裂缝里探出少量发光矿晶。",
    tags=("nature", "rock", "boulder", "moss", "environment"),
    default_palette="verdant",
    example_prompt="长满苔藓的远古巨石，旁边有草丛和几粒发光矿石",
    collider="convex",
    build=build,
)
