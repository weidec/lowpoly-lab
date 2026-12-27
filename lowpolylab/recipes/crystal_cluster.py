"""Crystal cluster / ore node recipe."""

from __future__ import annotations

import math
import random

from ..mesh import Mesh, MeshBuilder, add_ico_sphere, lathe, mat_mul, mat_rotate_x, mat_rotate_y, mat_rotate_z, mat_translate, seeded_jitter
from .base import Recipe, RecipeContext, sides_for


def _add_crystal(
    b: MeshBuilder,
    *,
    x: float,
    y: float,
    z: float,
    height: float,
    radius: float,
    sides: int,
    tilt: float,
    azimuth: float,
    spin: float,
    rng: random.Random,
    body_role: str = "primary",
    tip_role: str = "light",
    accent_role: str = "secondary",
) -> None:
    profile = [
        (0.0, 0.0),
        (radius * 0.84, 0.0),
        (radius, height * 0.19),
        (radius * 0.89, height * 0.73),
        (0.0, height),
    ]
    # Top shifts by (-lean_z, 0, lean_x); this leans each crystal outward.
    lean_x = math.cos(azimuth) * tilt + rng.uniform(-0.04, 0.04)
    lean_z = -math.sin(azimuth) * tilt + rng.uniform(-0.04, 0.04)

    def roles(band: int, side: int) -> str:
        if band == 3:
            return tip_role
        if band == 0 and side % 3 == 0:
            return "dark"
        if band == 2 and side % 4 == 1:
            return accent_role
        return body_role

    def tone(band: int, side: int) -> float:
        # Subtle per-facet variation gives hand-painted crystal striations.
        return 0.95 + 0.05 * ((side * 7 + band * 5) % 3)

    b.push(
        mat_mul(
            mat_translate(x, y, z),
            mat_mul(
                mat_rotate_y(spin),
                mat_mul(mat_rotate_z(lean_z), mat_rotate_x(lean_x)),
            ),
        )
    )
    lathe(b, profile, sides, roles, phase=rng.uniform(0.0, math.tau), variation=tone)
    b.pop()


def build(ctx: RecipeContext) -> Mesh:
    rng = ctx.rng(101)
    b = MeshBuilder("crystal_cluster")

    # Irregular rock base: a flattened, jittered icosphere.
    base_jitter = seeded_jitter(rng, 0.13)
    base_center = (0.0, 0.36, 0.0)
    base_scale = (1.24, 0.46, 0.98)
    base_radius = 0.90
    phase = rng.uniform(0.0, math.tau)

    def base_role(normal, centroid) -> str:
        if normal[1] > 0.48 and math.sin(centroid[0] * 7.0 + centroid[2] * 5.0 + phase) > -0.05:
            return "moss"
        if normal[1] < -0.2:
            return "dark"
        return "stone"

    add_ico_sphere(
        b,
        base_center,
        base_radius,
        "stone",
        subdiv=1,
        scale=base_scale,
        jitter=base_jitter,
        role_fn=base_role,
    )

    # Satellite rocks break up the oval base silhouette.
    chunk_count = sides_for(ctx, 2, 3, 5)
    for i in range(chunk_count):
        angle = i * math.tau / chunk_count + rng.uniform(-0.25, 0.25) + 0.4
        ring = rng.uniform(0.82, 1.02)
        chunk_r = rng.uniform(0.22, 0.36)
        cx, cz = math.sin(angle) * ring, math.cos(angle) * ring * 0.8
        cy = rng.uniform(0.13, 0.22)
        chunk_jitter = seeded_jitter(rng, 0.17)
        b.push(mat_mul(mat_translate(cx, cy, cz), mat_rotate_y(rng.uniform(0, math.tau))))
        add_ico_sphere(
            b,
            (0.0, 0.0, 0.0),
            chunk_r,
            "stone",
            subdiv=0,
            scale=(1.15, 0.72, rng.uniform(0.85, 1.05)),
            jitter=chunk_jitter,
            role_fn=lambda n, c: "moss" if n[1] > 0.55 else ("dark" if n[1] < -0.3 else "stone"),
        )
        b.pop()

    # Hero crystal, leaning just enough to feel natural.
    hero_h = 2.72 * rng.uniform(0.95, 1.06)
    hero_r = 0.45 * rng.uniform(0.94, 1.05)
    _add_crystal(
        b,
        x=rng.uniform(-0.06, 0.06),
        y=0.22,
        z=rng.uniform(-0.06, 0.06),
        height=hero_h,
        radius=hero_r,
        sides=sides_for(ctx, 5, 6, 7),
        tilt=rng.uniform(0.03, 0.085),
        azimuth=rng.uniform(0.0, math.tau),
        spin=rng.uniform(0.0, math.tau),
        rng=rng,
        tip_role="light",
    )

    # Outer ring of medium crystals.
    outer_count = sides_for(ctx, 4, 6, 8)
    outer_sides = sides_for(ctx, 4, 5, 6)
    start = rng.uniform(0.0, math.tau)
    for i in range(outer_count):
        angle = start + i * math.tau / outer_count + rng.uniform(-0.22, 0.22)
        ring_r = rng.uniform(0.48, 0.72)
        height = rng.uniform(1.02, 1.86) * (0.88 + 0.16 * ctx.lod)
        radius = rng.uniform(0.21, 0.33) * (0.9 + height / 9.0)
        body = "primary" if i % 3 != 1 else "secondary"
        tip = "light" if body == "primary" else "primary"
        _add_crystal(
            b,
            x=math.sin(angle) * ring_r,
            y=rng.uniform(0.20, 0.27),
            z=math.cos(angle) * ring_r,
            height=height,
            radius=radius,
            sides=outer_sides,
            tilt=rng.uniform(0.17, 0.44),
            azimuth=angle,
            spin=rng.uniform(0.0, math.tau),
            rng=rng,
            body_role=body,
            tip_role=tip,
        )

    # Tiny shards clustered around the base; every fourth one is a hot core.
    shard_count = sides_for(ctx, 3, 5, 8)
    for i in range(shard_count):
        angle = start + 0.6 + i * math.tau / shard_count + rng.uniform(-0.3, 0.3)
        ring_r = rng.uniform(0.58, 0.84)
        glowing = i % 4 == 3
        height = rng.uniform(0.28, 0.62) * (1.15 if glowing else 1.0)
        _add_crystal(
            b,
            x=math.sin(angle) * ring_r,
            y=rng.uniform(0.17, 0.24),
            z=math.cos(angle) * ring_r,
            height=height,
            radius=rng.uniform(0.075, 0.135),
            sides=5,
            tilt=rng.uniform(0.38, 0.74),
            azimuth=angle,
            spin=rng.uniform(0.0, math.tau),
            rng=rng,
            body_role="glow" if glowing else "primary",
            tip_role="glow" if glowing else "light",
            accent_role="glow" if glowing else "secondary",
        )

    return b.build(scale=ctx.size)


RECIPE = Recipe(
    id="crystal_cluster",
    name="水晶矿簇",
    name_en="Crystal Cluster",
    category="资源 / Resource",
    description="岩基上生长的多棱晶柱群，主晶、副晶与发光碎晶错落组合。",
    tags=("resource", "crystal", "ore", "faceted", "prop"),
    default_palette="arcane",
    example_prompt="一座散发寒光的冰晶矿簇，六棱晶柱从苔藓岩基上长出",
    collider="box",
    build=build,
)
