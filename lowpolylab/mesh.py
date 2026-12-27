"""Tiny dependency-free low-poly geometry toolkit.

All geometry is authored as triangles with a semantic material role.  Helpers in
this module keep winding consistent (CCW when viewed from outside) so exported
models are immediately usable in real-time engines.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Callable, Iterable, Sequence

from .palettes import ROLE_ORDER

Vec3 = tuple[float, float, float]
Mat4 = tuple[float, ...]

_EPS = 1e-9
_ROLE_SET = set(ROLE_ORDER)


class MeshError(ValueError):
    """Raised when malformed geometry is about to enter an asset."""


def vadd(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def vsub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vmul(a: Vec3, scalar: float) -> Vec3:
    return (a[0] * scalar, a[1] * scalar, a[2] * scalar)


def vdot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def vcross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def vlen(a: Vec3) -> float:
    return math.sqrt(vdot(a, a))


def vnorm(a: Vec3) -> Vec3:
    length = vlen(a)
    if length < _EPS:
        raise MeshError("cannot normalize a zero-length vector")
    return (a[0] / length, a[1] / length, a[2] / length)


def vlerp(a: Vec3, b: Vec3, t: float) -> Vec3:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


# ---------------------------------------------------------------------------
# 4x4 row-major matrices, column-vector convention (M @ [x, y, z, 1]).


def mat_identity() -> Mat4:
    return (1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0)


def mat_mul(a: Mat4, b: Mat4) -> Mat4:
    out = [0.0] * 16
    for r in range(4):
        for c in range(4):
            out[r * 4 + c] = (
                a[r * 4 + 0] * b[0 * 4 + c]
                + a[r * 4 + 1] * b[1 * 4 + c]
                + a[r * 4 + 2] * b[2 * 4 + c]
                + a[r * 4 + 3] * b[3 * 4 + c]
            )
    return tuple(out)


def mat_translate(x: float, y: float, z: float) -> Mat4:
    return (1.0, 0.0, 0.0, x, 0.0, 1.0, 0.0, y, 0.0, 0.0, 1.0, z, 0.0, 0.0, 0.0, 1.0)


def mat_scale(x: float, y: float | None = None, z: float | None = None) -> Mat4:
    if y is None:
        y = x
    if z is None:
        z = x
    return (x, 0.0, 0.0, 0.0, 0.0, y, 0.0, 0.0, 0.0, 0.0, z, 0.0, 0.0, 0.0, 0.0, 1.0)


def mat_rotate_x(angle: float) -> Mat4:
    c, s = math.cos(angle), math.sin(angle)
    return (1.0, 0.0, 0.0, 0.0, 0.0, c, -s, 0.0, 0.0, s, c, 0.0, 0.0, 0.0, 0.0, 1.0)


def mat_rotate_y(angle: float) -> Mat4:
    c, s = math.cos(angle), math.sin(angle)
    return (c, 0.0, s, 0.0, 0.0, 1.0, 0.0, 0.0, -s, 0.0, c, 0.0, 0.0, 0.0, 0.0, 1.0)


def mat_rotate_z(angle: float) -> Mat4:
    c, s = math.cos(angle), math.sin(angle)
    return (c, -s, 0.0, 0.0, s, c, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0)


def mat_from_basis(right: Vec3, up: Vec3, forward: Vec3, origin: Vec3 = (0.0, 0.0, 0.0)) -> Mat4:
    """Columns are the images of local X, Y and Z."""
    return (
        right[0], up[0], forward[0], origin[0],
        right[1], up[1], forward[1], origin[1],
        right[2], up[2], forward[2], origin[2],
        0.0, 0.0, 0.0, 1.0,
    )


def mat_align_y(origin: Vec3, target: Vec3) -> tuple[Mat4, float]:
    """Matrix that maps local +Y onto origin -> target, plus the length."""
    delta = vsub(target, origin)
    length = vlen(delta)
    if length < _EPS:
        raise MeshError("a strut needs two distinct endpoints")
    up = vmul(delta, 1.0 / length)
    ref = (0.0, 0.0, 1.0)
    right_raw = vcross(ref, up)
    if vlen(right_raw) < 1e-5:
        ref = (0.0, 1.0, 0.0)
        right_raw = vcross(ref, up)
    right = vnorm(right_raw)
    forward = vnorm(vcross(right, up))
    return mat_from_basis(right, up, forward, origin), length


def transform_point(matrix: Mat4, point: Vec3) -> Vec3:
    x, y, z = point
    w = matrix[12] * x + matrix[13] * y + matrix[14] * z + matrix[15]
    if abs(w) < _EPS:
        w = 1.0
    return (
        (matrix[0] * x + matrix[1] * y + matrix[2] * z + matrix[3]) / w,
        (matrix[4] * x + matrix[5] * y + matrix[6] * z + matrix[7]) / w,
        (matrix[8] * x + matrix[9] * y + matrix[10] * z + matrix[11]) / w,
    )


# ---------------------------------------------------------------------------
# Final mesh containers


@dataclass(frozen=True, slots=True)
class Face:
    a: int
    b: int
    c: int
    role: str
    normal: Vec3
    shade: float

    def indices(self) -> tuple[int, int, int]:
        return (self.a, self.b, self.c)


@dataclass(slots=True)
class Mesh:
    vertices: list[Vec3]
    faces: list[Face]

    def used_roles(self) -> set[str]:
        return {f.role for f in self.faces}

    def bounds(self) -> tuple[Vec3, Vec3]:
        if not self.vertices:
            raise MeshError("empty mesh")
        xs, ys, zs = zip(*self.vertices)
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))

    def center(self) -> Vec3:
        lo, hi = self.bounds()
        return ((lo[0] + hi[0]) * 0.5, (lo[1] + hi[1]) * 0.5, (lo[2] + hi[2]) * 0.5)

    def dimensions(self) -> Vec3:
        lo, hi = self.bounds()
        return (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])

    def export_vertex_count(self) -> int:
        """Number of GLB vertices after per-material flat-shading splits."""
        seen: set[tuple[str, tuple[object, ...]]] = set()
        for face in self.faces:
            for corner in range(3):
                seen.add((face.role, corner_key(self, face, corner)))
        return len(seen)

    def triangle_count(self) -> int:
        return len(self.faces)

    def surface_area(self) -> float:
        area = 0.0
        for face in self.faces:
            a, b, c = (self.vertices[i] for i in face.indices())
            area += 0.5 * vlen(vcross(vsub(b, a), vsub(c, a)))
        return area


def corner_key(mesh: Mesh, face: Face, corner: int) -> tuple[object, ...]:
    vertex_index = face.indices()[corner]
    return (
        vertex_index,
        round(face.normal[0], 5),
        round(face.normal[1], 5),
        round(face.normal[2], 5),
        round(face.shade, 4),
    )


class MeshBuilder:
    """Accumulates triangles in local space; build() resolves the final mesh."""

    def __init__(self, name: str = "asset") -> None:
        self.name = name
        self._positions: list[Vec3] = []
        self._lookup: dict[tuple[float, float, float], int] = {}
        self._faces: list[tuple[int, int, int, str, float]] = []
        self._stack: list[Mat4] = [mat_identity()]

    def push(self, matrix: Mat4) -> None:
        self._stack.append(mat_mul(self._stack[-1], matrix))

    def pop(self) -> None:
        if len(self._stack) == 1:
            raise MeshError("transform stack underflow")
        self._stack.pop()

    def _vertex(self, point: Vec3) -> int:
        p = transform_point(self._stack[-1], point)
        if not all(math.isfinite(v) for v in p):
            raise MeshError("non-finite vertex produced")
        key = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
        found = self._lookup.get(key)
        if found is not None:
            return found
        index = len(self._positions)
        self._positions.append(p)
        self._lookup[key] = index
        return index

    def add_triangle(self, a: Vec3, b: Vec3, c: Vec3, role: str, variation: float = 1.0) -> None:
        if role not in _ROLE_SET:
            raise MeshError(f"unknown material role: {role}")
        if not all(math.isfinite(v) for point in (a, b, c) for v in point):
            raise MeshError("non-finite triangle input")
        pa = transform_point(self._stack[-1], a)
        pb = transform_point(self._stack[-1], b)
        pc = transform_point(self._stack[-1], c)
        cross = vcross(vsub(pb, pa), vsub(pc, pa))
        if vlen(cross) < 1e-10:
            raise MeshError(f"degenerate triangle for role {role!r}: {pa}, {pb}, {pc}")
        ia, ib, ic = self._vertex(a), self._vertex(b), self._vertex(c)
        if len({ia, ib, ic}) < 3:
            raise MeshError("triangle collapsed while merging vertices")
        self._faces.append((ia, ib, ic, role, clamp(float(variation), 0.72, 1.08)))

    def add_quad(
        self, a: Vec3, b: Vec3, c: Vec3, d: Vec3, role: str, variation: float = 1.0
    ) -> None:
        self.add_triangle(a, b, c, role, variation)
        self.add_triangle(a, c, d, role, variation)

    def build(self, *, scale: float = 1.0, ground: bool = True) -> Mesh:
        """Scale, rest on y=0, compute flat normals and return an immutable Mesh."""
        if not math.isfinite(scale) or scale <= 0:
            raise MeshError("scale must be a positive finite number")
        vertices = [(x * scale, y * scale, z * scale) for x, y, z in self._positions]
        if ground and vertices:
            min_y = min(v[1] for v in vertices)
            vertices = [(x, y - min_y, z) for x, y, z in vertices]
        faces: list[Face] = []
        for index, (ia, ib, ic, role, variation) in enumerate(self._faces):
            a, b, c = vertices[ia], vertices[ib], vertices[ic]
            cross = vcross(vsub(b, a), vsub(c, a))
            if vlen(cross) < 1e-11:
                raise MeshError("degenerate face after scaling")
            normal = vnorm(cross)
            nx, ny, nz = normal
            raw = (
                0.790
                + 0.100 * (0.5 + 0.5 * ny)
                + 0.060 * (0.5 + 0.5 * nx)
                + 0.035 * (0.5 + 0.5 * nz)
                + 0.015 * math.sin(index * 12.9898 + ia * 4.1414 + ib * 7.233)
            )
            shade = clamp(raw * variation, 0.62, 1.0)
            faces.append(Face(ia, ib, ic, role, normal, round(shade, 4)))
        if not faces:
            raise MeshError("mesh has no faces")
        return Mesh(vertices=vertices, faces=faces)


# ---------------------------------------------------------------------------
# Reusable geometry helpers.  All are authored in local space; use b.push(...)
# / b.pop() for group transforms (rotation, placement, orientation).


def add_box(
    b: MeshBuilder,
    center: Vec3,
    size: Vec3,
    role: str,
    variation: float = 1.0,
) -> None:
    cx, cy, cz = center
    hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    if min(hx, hy, hz) <= 0:
        raise MeshError("box dimensions must be positive")
    x0, x1 = cx - hx, cx + hx
    y0, y1 = cy - hy, cy + hy
    z0, z1 = cz - hz, cz + hz
    # +X, -X, +Y, -Y, +Z, -Z (outward-facing quads)
    b.add_quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), role, variation)
    b.add_quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), role, variation)
    b.add_quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), role, variation)
    b.add_quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), role, variation)
    b.add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), role, variation)
    b.add_quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), role, variation)


def add_cylinder(
    b: MeshBuilder,
    radius0: float,
    radius1: float,
    height: float,
    sides: int,
    role: str,
    *,
    phase: float = 0.0,
    variation: float = 1.0,
    bottom: bool = True,
) -> None:
    profile: list[tuple[float, float]] = []
    if bottom:
        profile.append((0.0, 0.0))
    profile.extend([(radius0, 0.0), (radius1, height), (0.0, height)])
    lathe(b, profile, sides, role, phase=phase, variation=variation)


def add_cone(
    b: MeshBuilder,
    radius: float,
    height: float,
    sides: int,
    role: str,
    *,
    phase: float = 0.0,
    variation: float = 1.0,
) -> None:
    lathe(b, [(0.0, 0.0), (radius, 0.0), (0.0, height)], sides, role, phase=phase, variation=variation)


def lathe(
    b: MeshBuilder,
    profile: Sequence[tuple[float, float]],
    sides: int,
    role: str | Callable[[int, int], str],
    *,
    closed: bool = False,
    phase: float = 0.0,
    twist: float = 0.0,
    radial: Callable[[int, int], float] | None = None,
    variation: float | Callable[[int, int], float] = 1.0,
) -> None:
    """Revolve an (radius, height) profile around +Y.

    Profiles travel from the bottom centre out to the rim, up the outside and
    back to the top centre.  With that ordering and the winding below, normals
    face outward.  A closed profile makes rings, hoops and bands.
    """
    if sides < 3:
        raise MeshError("a lathe needs at least 3 sides")
    if len(profile) < 2:
        raise MeshError("a lathe profile needs at least 2 points")
    if closed and twist:
        # A twisted closed loop would not meet itself; reject instead of silently
        # producing a seam.
        raise MeshError("closed lathe profiles cannot use twist")
    count = len(profile)
    band_count = count if closed else count - 1

    def point(level: int, segment: int) -> Vec3:
        r, y = profile[level]
        theta = phase + 2.0 * math.pi * segment / sides + twist * level
        factor = radial(level, segment) if radial else 1.0
        if factor <= 0.0:
            raise MeshError("radial multiplier must be positive")
        rr = r * factor
        return (rr * math.sin(theta), y, rr * math.cos(theta))

    def resolve(value: object, band: int, segment: int) -> object:
        return value(band, segment) if callable(value) else value

    for band in range(band_count):
        lower = band
        upper = (band + 1) % count
        r0 = profile[lower][0]
        r1 = profile[upper][0]
        for segment in range(sides):
            seg_next = (segment + 1) % sides
            face_role = resolve(role, band, segment)
            face_var = resolve(variation, band, segment)
            if r0 > _EPS:
                a = point(lower, segment)
                b_ = point(lower, seg_next)
                c = point(upper, seg_next)
                b.add_triangle(a, b_, c, face_role, float(face_var))  # type: ignore[arg-type]
            if r1 > _EPS:
                a = point(lower, segment)
                c = point(upper, seg_next)
                d = point(upper, segment)
                b.add_triangle(a, c, d, face_role, float(face_var))  # type: ignore[arg-type]


def add_torus(
    b: MeshBuilder,
    major_radius: float,
    tube_radius: float,
    major_sides: int,
    tube_sides: int,
    role: str,
    *,
    phase: float = 0.0,
    variation: float = 1.0,
) -> None:
    """Torus in the XZ plane around the Y axis."""
    if major_sides < 3 or tube_sides < 3:
        raise MeshError("torus needs at least 3 sides in both directions")
    profile = [
        (
            major_radius + tube_radius * math.cos(2.0 * math.pi * j / tube_sides),
            tube_radius * math.sin(2.0 * math.pi * j / tube_sides),
        )
        for j in range(tube_sides)
    ]
    lathe(b, profile, major_sides, role, closed=True, phase=phase, variation=variation)


def ring_band(
    b: MeshBuilder,
    radius_at: Callable[[float], float],
    y0: float,
    y1: float,
    sides: int,
    role: str,
    *,
    expand: float = 0.035,
    inset: float = 0.022,
    phase: float = 0.0,
    variation: float = 1.0,
) -> None:
    """A closed, faceted band hugging a surface of revolution."""
    if y1 <= y0:
        raise MeshError("ring band needs y1 > y0")
    r0, r1 = radius_at(y0), radius_at(y1)
    profile = [
        (max(0.008, r0 - inset), y0),
        (r0 + expand, y0),
        (r1 + expand, y1),
        (max(0.008, r1 - inset), y1),
    ]
    lathe(b, profile, sides, role, closed=True, phase=phase, variation=variation)


def add_strut(
    b: MeshBuilder,
    start: Vec3,
    end: Vec3,
    width: float,
    depth: float,
    role: str,
    variation: float = 1.0,
) -> None:
    """A closed rectangular beam between two points."""
    matrix, length = mat_align_y(start, end)
    b.push(matrix)
    add_box(b, (0.0, length * 0.5, 0.0), (width, length, depth), role, variation)
    b.pop()


# ---------------------------------------------------------------------------
# Icosphere

_ICO_FACES = (
    (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
    (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
    (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
    (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1),
)
_ICO_CACHE: dict[int, tuple[list[Vec3], list[tuple[int, int, int]]]] = {}


def _ico_base() -> tuple[list[Vec3], list[tuple[int, int, int]]]:
    t = (1.0 + math.sqrt(5.0)) / 2.0
    raw = [
        (-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0),
        (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
        (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1),
    ]
    verts = [vnorm((float(x), float(y), float(z))) for x, y, z in raw]
    faces: list[tuple[int, int, int]] = []
    for a, b_, c in _ICO_FACES:
        triple = (a, b_, c)
        n = vcross(vsub(verts[b_], verts[a]), vsub(verts[c], verts[a]))
        centroid = (
            (verts[a][0] + verts[b_][0] + verts[c][0]) / 3,
            (verts[a][1] + verts[b_][1] + verts[c][1]) / 3,
            (verts[a][2] + verts[b_][2] + verts[c][2]) / 3,
        )
        if vdot(n, centroid) < 0:
            triple = (a, c, b_)
        faces.append(triple)
    return verts, faces


def _ico_sphere(subdiv: int) -> tuple[list[Vec3], list[tuple[int, int, int]]]:
    if subdiv in _ICO_CACHE:
        return _ICO_CACHE[subdiv]
    verts, faces = _ico_base()
    for _ in range(subdiv):
        midpoint_cache: dict[tuple[int, int], int] = {}

        def midpoint(i: int, j: int) -> int:
            key = (i, j) if i < j else (j, i)
            found = midpoint_cache.get(key)
            if found is not None:
                return found
            mid = vnorm(vlerp(verts[i], verts[j], 0.5))
            index = len(verts)
            verts.append(mid)
            midpoint_cache[key] = index
            return index

        new_faces: list[tuple[int, int, int]] = []
        for a, b_, c in faces:
            ab, bc, ca = midpoint(a, b_), midpoint(b_, c), midpoint(c, a)
            new_faces.extend([(a, ab, ca), (b_, bc, ab), (c, ca, bc), (ab, bc, ca)])
        faces = new_faces
    _ICO_CACHE[subdiv] = (verts, faces)
    return verts, faces


def add_ico_sphere(
    b: MeshBuilder,
    center: Vec3 = (0.0, 0.0, 0.0),
    radius: float = 1.0,
    role: str = "primary",
    *,
    subdiv: int = 1,
    scale: Vec3 = (1.0, 1.0, 1.0),
    jitter: Callable[[Vec3], float] | None = None,
    role_fn: Callable[[Vec3, Vec3], str] | None = None,
    variation: float = 1.0,
) -> None:
    """Faceted icosphere; jitter/role_fn receive unit directions / local faces."""
    if subdiv < 0 or subdiv > 3:
        raise MeshError("icosphere subdivision must be 0..3")
    unit_verts, faces = _ico_sphere(subdiv)
    deformed: list[Vec3] = []
    for d in unit_verts:
        factor = jitter(d) if jitter else 1.0
        if factor <= 0:
            raise MeshError("jitter factor must be positive")
        deformed.append(
            (
                center[0] + d[0] * radius * scale[0] * factor,
                center[1] + d[1] * radius * scale[1] * factor,
                center[2] + d[2] * radius * scale[2] * factor,
            )
        )
    for ia, ib, ic in faces:
        a, b_, c = deformed[ia], deformed[ib], deformed[ic]
        normal = vnorm(vcross(vsub(b_, a), vsub(c, a)))
        centroid = ((a[0] + b_[0] + c[0]) / 3.0, (a[1] + b_[1] + c[1]) / 3.0, (a[2] + b_[2] + c[2]) / 3.0)
        face_role = role_fn(normal, centroid) if role_fn else role
        b.add_triangle(a, b_, c, face_role, variation)


def add_oriented_disc(
    b: MeshBuilder,
    center: Vec3,
    normal: Vec3,
    radius: float,
    role: str,
    *,
    thickness: float = 0.04,
    sides: int = 6,
    top_role: str | None = None,
    phase: float = 0.0,
    variation: float = 1.0,
    radial: Callable[[int, int], float] | None = None,
) -> None:
    """A little faceted button/disc whose +Y axis is aligned to `normal`."""
    up = vnorm(normal)
    right_raw = vcross((0.0, 0.0, 1.0), up)
    if vlen(right_raw) < 1e-4:
        right_raw = vcross((0.0, 1.0, 0.0), up)
        if vlen(right_raw) < 1e-4:
            right_raw = (1.0, 0.0, 0.0)
    right = vnorm(right_raw)
    forward = vnorm(vcross(right, up))
    b.push(mat_from_basis(right, up, forward, center))
    base_y = -thickness * 0.45
    top = top_role or role
    profile = [
        (0.0, base_y),
        (radius * 0.88, base_y),
        (radius, thickness * 0.10),
        (radius * 0.86, thickness * 0.62),
        (radius * 0.44, thickness),
        (0.0, thickness),
    ]

    def band_role(band: int, _segment: int) -> str:
        return role if band < 2 else top

    lathe(b, profile, sides, band_role, phase=phase, radial=radial, variation=variation)
    b.pop()


def add_arch_x(
    b: MeshBuilder,
    x0: float,
    x1: float,
    y_center: float,
    radius: float,
    role: str,
    *,
    segments: int = 8,
    variation: float = 1.0,
    phase: float = 0.0,
) -> None:
    """A closed barrel-vault lid spanning x0..x1 above y_center."""
    if x1 <= x0 or radius <= 0 or segments < 2:
        raise MeshError("invalid arch dimensions")

    def p(x: float, phi: float) -> Vec3:
        return (x, y_center + radius * math.sin(phi), radius * math.cos(phi))

    for j in range(segments):
        phi0 = phase + math.pi * j / segments
        phi1 = phase + math.pi * (j + 1) / segments
        # Outer curved shell: +X tangent then arc tangent -> outward.
        b.add_quad(p(x0, phi0), p(x1, phi0), p(x1, phi1), p(x0, phi1), role, variation)
        # End caps (half-disc fans).
        c1 = (x1, y_center, 0.0)
        b.add_triangle(c1, p(x1, phi1), p(x1, phi0), role, variation)
        c0 = (x0, y_center, 0.0)
        b.add_triangle(c0, p(x0, phi0), p(x0, phi1), role, variation)
    # Flat bottom, facing -Y.
    b.add_quad(
        (x0, y_center, radius),
        (x0, y_center, -radius),
        (x1, y_center, -radius),
        (x1, y_center, radius),
        role,
        variation,
    )


def add_arch_band_boxes(
    b: MeshBuilder,
    x_positions: Iterable[float],
    width: float,
    y_center: float,
    radius: float,
    thickness: float,
    segments: int,
    role: str,
    *,
    variation: float = 1.0,
) -> None:
    """Closed boxes laid tangent over an arch: chunky, manifold metal hoops."""
    if segments < 2:
        raise MeshError("an arch band needs at least 2 segments")
    step = math.pi / segments
    chord = 2.0 * radius * math.sin(step / 2.0) + 0.018
    radius_mid = radius + thickness * 0.35
    for x in x_positions:
        for j in range(segments):
            phi = step * (j + 0.5)
            center = (x, y_center + radius_mid * math.sin(phi), radius_mid * math.cos(phi))
            b.push(mat_mul(mat_translate(*center), mat_rotate_x(math.pi * 0.5 - phi)))
            add_box(b, (0.0, 0.0, 0.0), (width, thickness, chord), role, variation)
            b.pop()


def add_gem(
    b: MeshBuilder,
    center: Vec3,
    radius: float,
    role: str = "glow",
    *,
    sides: int = 6,
    height: float | None = None,
    variation: float = 1.0,
    phase: float = 0.0,
) -> None:
    """A small, bright bipyramidal gem along Y."""
    h = height if height is not None else radius * 2.3
    profile = [
        (0.0, -h * 0.5),
        (radius * 0.9, -h * 0.18),
        (radius, 0.0),
        (radius * 0.86, h * 0.16),
        (0.0, h * 0.5),
    ]
    b.push(mat_translate(*center))
    lathe(b, profile, sides, role, phase=phase, variation=variation)
    b.pop()


def seeded_jitter(rng: random.Random, amount: float = 0.12) -> Callable[[Vec3], float]:
    """Radial jitter with low, high and random harmonics for organic boulders."""
    phase_a = rng.uniform(0.0, math.tau)
    phase_b = rng.uniform(0.0, math.tau)
    phase_c = rng.uniform(0.0, math.tau)

    def jitter(d: Vec3) -> float:
        wave = 0.45 * d[0] + 0.35 * d[1] - 0.2 * d[2]
        return (
            1.0
            + amount * 0.55 * math.sin(3.4 * wave + phase_a)
            + amount * 0.35 * math.sin(5.1 * d[2] - phase_b)
            + amount * 0.30 * math.cos(6.3 * d[0] + 4.0 * d[1] + phase_c)
        )

    return jitter
