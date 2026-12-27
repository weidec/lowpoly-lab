"""Glowing mushroom cluster recipe."""

from __future__ import annotations

import math
import random

from ..mesh import (
    Mesh,
    MeshBuilder,
    add_cone,
    add_ico_sphere,
    add_oriented_disc,
    lathe,
    mat_mul,
    mat_rotate_x,
    mat_rotate_y,
    mat_rotate_z,
    mat_translate,
    ring_band,
    vnorm,
)
from .base import Recipe, RecipeContext, sides_for
from .crystal_cluster import _add_crystal


def _add_spot(
    b: MeshBuilder,
    center: tuple[float, float, float],
    normal: tuple[float, float, float],
    radius: float,
    thickness: float,
    rng: random.Random,
) -> None:
    phase = rng.uniform(0.0, math.tau)
    irregular = lambda level, segment: 1.0 if (segment + level) % 2 == 0 else 0.86

    def roles(band: int, side: int) -> str:
        return "light" if band >= 2 else "accent"

    # A low, faceted "button" plate reads as a raised spot from every angle.
    # Orientation comes from add_oriented_disc's basis, then we trim the profile
    # by using a small custom revolution in the same frame.
    up = vnorm(normal)
    right_raw = (up[2], 0.0, -up[0])
    if sum(v * v for v in right_raw) < 1e-6:
        right_raw = (1.0, 0.0, 0.0)
    right = vnorm(right_raw)
    forward = vnorm((right[1] * up[2] - right[2] * up[1], right[2] * up[0] - right[0] * up[2], right[0] * up[1] - right[1] * up[0]))
    from ..mesh import mat_from_basis

    base_y = -thickness * 0.45
    profile = [
        (0.0, base_y),
        (radius * 0.90, base_y),
        (radius, thickness * 0.12),
        (radius * 0.82, thickness * 0.66),
        (0.0, thickness),
    ]
    b.push(mat_from_basis(right, up, forward, center))
    lathe(b, profile, 5, roles, phase=phase, radial=irregular, variation=0.97)
    b.pop()


def _add_mushroom(
    b: MeshBuilder,
    *,
    x: float,
    z: float,
    stem_h: float,
    cap_r: float,
    cap_h: float,
    sides: int,
    spot_count: int,
    rng: random.Random,
    tilt_x: float,
    tilt_z: float,
    yaw: float,
    skirt: bool,
) -> None:
    b.push(
        mat_mul(
            mat_translate(x, 0.0, z),
            mat_mul(
                mat_rotate_y(yaw),
                mat_mul(mat_rotate_z(tilt_z), mat_rotate_x(tilt_x)),
            ),
        )
    )

    base_r = cap_r * 0.35
    neck_r = cap_r * 0.20
    stem_profile = [
        (0.0, 0.0),
        (base_r * 0.92, 0.0),
        (base_r * 1.06, stem_h * 0.085),
        (base_r * 0.78, stem_h * 0.26),
        (neck_r * 0.90, stem_h * 0.58),
        (neck_r, stem_h * 0.90),
        (neck_r * 1.22, stem_h * 0.975),
        (0.0, stem_h * 0.975),
    ]

    def stem_roles(band: int, side: int) -> str:
        if band <= 1:
            return "secondary" if side % 3 else "wood"
        if side % 5 == 0:
            return "wood"
        return "light"

    lathe(
        b,
        stem_profile,
        sides,
        stem_roles,
        phase=rng.uniform(0.0, math.tau),
        twist=rng.uniform(-0.12, 0.12),
        variation=lambda band, side: 0.94 + 0.06 * ((side + band * 2) % 3),
    )

    if skirt:
        skirt_y = stem_h * 0.56
        ring_band(
            b,
            lambda y, _y=skirt_y, _r=neck_r: _r * 0.92,
            skirt_y - cap_h * 0.035,
            skirt_y + cap_h * 0.05,
            max(6, sides - 1),
            "primary",
            expand=cap_r * 0.06,
            inset=neck_r * 0.2,
            phase=rng.uniform(0.0, math.tau),
            variation=0.96,
        )

    # Cap local origin: top of the stem.
    cap_y = stem_h * 0.92
    b.push(mat_translate(0.0, cap_y, 0.0))

    cap_profile = [
        (0.0, 0.055 * cap_h),
        (cap_r * 0.50, 0.045 * cap_h),
        (cap_r * 0.86, 0.085 * cap_h),
        (cap_r * 0.985, 0.115 * cap_h),
        (cap_r * 1.025, 0.205 * cap_h),
        (cap_r * 0.83, 0.565 * cap_h),
        (cap_r * 0.48, 0.865 * cap_h),
        (0.0, cap_h),
    ]

    def cap_roles(band: int, side: int) -> str:
        if band <= 2:
            # Alternating luminous gill faces and dark crevices.
            return "glow" if side % 2 == 0 else ("dark" if band == 2 else "secondary")
        if band == 3:
            return "light" if side % 3 == 0 else "primary"
        if band == 4:
            return "primary" if side % 2 == 0 else "secondary"
        if band == 5:
            return "secondary" if side % 2 == 0 else "primary"
        return "light" if side % 3 == 0 else "primary"

    lathe(
        b,
        cap_profile,
        sides,
        cap_roles,
        phase=rng.uniform(0.0, math.tau),
        twist=rng.uniform(-0.10, 0.10),
        radial=lambda level, segment: 1.0 if (segment + level) % 3 else 0.96,
        variation=lambda band, side: 0.93 + 0.07 * ((side * 3 + band * 2) % 3),
    )

    # Raised polka-dot spots on the upper dome.
    for i in range(spot_count):
        s = rng.uniform(0.18, 0.80) if i > 1 else (0.24 if i == 0 else 0.58)
        angle = i * 2.399963 + rng.uniform(-0.35, 0.35) + 0.8
        radius = cap_r * (0.83 - 0.39 * s)
        y = cap_h * (0.565 + 0.30 * s)
        direction = (math.sin(angle), 0.0, math.cos(angle))
        # The dome normal follows from dr/ds = -0.39R and dy/ds = 0.30H.
        normal = vnorm(
            (
                direction[0] * 0.30 * cap_h,
                0.39 * cap_r,
                direction[2] * 0.30 * cap_h,
            )
        )
        center = (radius * direction[0], y, radius * direction[2])
        spot_radius = cap_r * rng.uniform(0.065, 0.10) * (1.0 - 0.25 * s)
        _add_spot(
            b,
            center,
            normal,
            spot_radius,
            cap_h * rng.uniform(0.035, 0.055),
            rng,
        )
    b.pop()
    b.pop()


def build(ctx: RecipeContext) -> Mesh:
    rng = ctx.rng(404)
    b = MeshBuilder("mushroom")

    # (x, z, stem height, cap radius, cap height, sides, spots, tilt_x, tilt_z, skirt)
    specs: list[tuple[float, float, float, float, float, int, int, float, float, bool]] = [
        (
            rng.uniform(-0.05, 0.05),
            rng.uniform(-0.04, 0.04),
            1.52,
            1.40 * rng.uniform(0.95, 1.05),
            0.92,
            sides_for(ctx, 9, 12, 15),
            sides_for(ctx, 5, 7, 10),
            rng.uniform(-0.035, 0.035),
            rng.uniform(-0.035, 0.035),
            True,
        ),
        (
            -0.97 + rng.uniform(-0.06, 0.06),
            0.15 + rng.uniform(-0.05, 0.05),
            0.92 * rng.uniform(0.94, 1.04),
            0.79 * rng.uniform(0.93, 1.05),
            0.56,
            sides_for(ctx, 7, 9, 11),
            sides_for(ctx, 3, 4, 6),
            rng.uniform(-0.04, 0.04),
            -0.11 + rng.uniform(-0.03, 0.03),
            True,
        ),
    ]
    if ctx.lod >= 1:
        specs.append(
            (
                0.90 + rng.uniform(-0.06, 0.06),
                0.25 + rng.uniform(-0.05, 0.05),
                0.68 * rng.uniform(0.93, 1.06),
                0.56 * rng.uniform(0.92, 1.06),
                0.43,
                sides_for(ctx, 6, 8, 10),
                sides_for(ctx, 2, 3, 5),
                rng.uniform(-0.045, 0.045),
                0.15 + rng.uniform(-0.03, 0.03),
                True,
            )
        )
    if ctx.lod >= 2:
        specs.append(
            (
                0.24 + rng.uniform(-0.04, 0.04),
                0.80 + rng.uniform(-0.04, 0.04),
                0.39,
                0.34,
                0.25,
                8,
                3,
                rng.uniform(-0.05, 0.05),
                rng.uniform(-0.05, 0.05),
                False,
            )
        )

    for sx, sz, stem_h, cap_r, cap_h, sides, spots, tx, tz, skirt in specs:
        _add_mushroom(
            b,
            x=sx,
            z=sz,
            stem_h=stem_h,
            cap_r=cap_r,
            cap_h=cap_h,
            sides=sides,
            spot_count=spots,
            rng=rng,
            tilt_x=tx,
            tilt_z=tz,
            yaw=rng.uniform(0.0, math.tau),
            skirt=skirt,
        )

    # Small grass tufts and pebbles around the cluster.
    tuft_count = sides_for(ctx, 2, 4, 6)
    for i in range(tuft_count):
        angle = i * math.tau / tuft_count + rng.uniform(-0.3, 0.3) + 0.4
        ring = rng.uniform(1.18, 1.55)
        gx, gz = math.sin(angle) * ring, math.cos(angle) * ring * 0.82
        for blade in range(2):
            b.push(
                mat_mul(
                    mat_translate(gx + rng.uniform(-0.06, 0.06), 0.0, gz + rng.uniform(-0.06, 0.06)),
                    mat_mul(mat_rotate_y(rng.uniform(0, math.tau)), mat_rotate_z(rng.uniform(-0.28, 0.28))),
                )
            )
            add_cone(b, rng.uniform(0.045, 0.075), rng.uniform(0.22, 0.40), 4, "moss", phase=rng.uniform(0, math.tau))
            b.pop()

    # Luminous spores drifting above the caps.
    spore_count = sides_for(ctx, 4, 7, 11)
    for i in range(spore_count):
        angle = i * 2.399963 + rng.uniform(-0.3, 0.3)
        ring = rng.uniform(0.75, 1.75)
        sx = math.sin(angle) * ring
        sz = math.cos(angle) * ring * 0.85
        sy = rng.uniform(1.35, 2.95) + 0.14 * (i % 3)
        radius = rng.uniform(0.035, 0.075)
        add_ico_sphere(b, (sx, sy, sz), radius, "glow" if i % 4 else "light", subdiv=0, variation=0.98)

    return b.build(scale=ctx.size)


RECIPE = Recipe(
    id="mushroom",
    name="荧光蘑菇",
    name_en="Glowcap Mushrooms",
    category="植被 / Fungi",
    description="发光菌褶、斑点伞盖与漂浮孢子组成的魔法蘑菇丛，自带环境光氛围。",
    tags=("nature", "mushroom", "fungus", "glow", "environment"),
    default_palette="arcane",
    example_prompt="一丛荧光魔法蘑菇，伞盖有斑点，菌褶发出微光，孢子漂浮在周围",
    collider="sphere",
    build=build,
)
