import math
import unittest

from lowpolylab.mesh import (
    MeshBuilder,
    MeshError,
    add_box,
    add_cylinder,
    add_ico_sphere,
    add_strut,
    add_torus,
    add_arch_x,
    lathe,
    mat_rotate_z,
    mat_translate,
    vcross,
    vdot,
    vsub,
)


def signed_volume(mesh):
    total = 0.0
    for face in mesh.faces:
        a, b, c = (mesh.vertices[i] for i in face.indices())
        total += vdot(a, vcross(b, c)) / 6.0
    return total


class MeshTests(unittest.TestCase):
    def test_closed_primitives_have_outward_winding(self):
        builders = []
        b = MeshBuilder("box"); add_box(b, (0, 0.5, 0), (1, 1, 1), "primary"); builders.append(b)
        b = MeshBuilder("cyl"); add_cylinder(b, 0.5, 0.5, 1.0, 8, "primary"); builders.append(b)
        b = MeshBuilder("ico"); add_ico_sphere(b, (0, 0, 0), 1.0, "primary", subdiv=1, scale=(1, 0.8, 1.2)); builders.append(b)
        b = MeshBuilder("torus"); add_torus(b, 1.0, 0.25, 10, 6, "primary"); builders.append(b)
        b = MeshBuilder("arch"); add_arch_x(b, -1, 1, 0.0, 0.7, "primary", segments=8); builders.append(b)
        b = MeshBuilder("strut"); add_strut(b, (-1, 0, 0), (1, 1, 0.5), 0.2, 0.2, "primary"); builders.append(b)
        for builder in builders:
            mesh = builder.build()
            self.assertGreater(signed_volume(mesh), 0, builder.name)
            self.assertEqual(mesh.triangle_count(), len(mesh.faces))

    def test_degenerate_and_non_finite_triangles_rejected(self):
        b = MeshBuilder()
        with self.assertRaises(MeshError):
            b.add_triangle((0, 0, 0), (1, 0, 0), (2, 0, 0), "primary")
        with self.assertRaises(MeshError):
            b.add_triangle((0, 0, 0), (1, 0, 0), (0, float("nan"), 0), "primary")
        with self.assertRaises(MeshError):
            b.add_triangle((0, 0, 0), (1, 0, 0), (0, 1, 0), "not-a-role")
        with self.assertRaises(MeshError):
            MeshBuilder().build()

    def test_lathe_grounds_to_zero_and_builds_outward_profile(self):
        b = MeshBuilder("vase")
        lathe(b, [(0, 0), (0.5, 0), (0.7, 0.5), (0.4, 1.0), (0, 1.0)], 9, "primary")
        mesh = b.build(scale=2.0)
        lo, hi = mesh.bounds()
        self.assertAlmostEqual(lo[1], 0.0, places=9)
        # The 9-sided lathe reaches its widest point at sin(80°), not at 90°.
        self.assertAlmostEqual(hi[0] - lo[0], 2.8 * math.sin(math.radians(80)), places=4)
        self.assertAlmostEqual(hi[1], 2.0, places=4)
        self.assertGreater(signed_volume(mesh), 0)
        self.assertGreater(mesh.surface_area(), 0)
        self.assertEqual(mesh.export_vertex_count(), sum(1 for _ in mesh.faces) * 3)

    def test_shared_positions_are_deduplicated(self):
        b = MeshBuilder()
        add_box(b, (0, 0, 0), (1, 1, 1), "wood")
        mesh = b.build(ground=False)
        self.assertEqual(len(mesh.vertices), 8)
        self.assertEqual(mesh.triangle_count(), 12)
        self.assertEqual(len(mesh.faces), 12)

    def test_transform_stack_places_parts(self):
        b = MeshBuilder()
        b.push(mat_translate(10, 2, 0))
        b.push(mat_rotate_z(math.pi / 2))
        add_box(b, (0, 0, 0), (2, 0.4, 0.4), "primary")
        b.pop(); b.pop()
        mesh = b.build(ground=False)
        lo, hi = mesh.bounds()
        self.assertAlmostEqual((lo[0] + hi[0]) / 2, 10.0, places=5)
        self.assertAlmostEqual((lo[1] + hi[1]) / 2, 2.0, places=5)
        self.assertAlmostEqual(hi[1] - lo[1], 2.0, places=5)
        with self.assertRaises(MeshError):
            b.pop()


if __name__ == "__main__":
    unittest.main()
