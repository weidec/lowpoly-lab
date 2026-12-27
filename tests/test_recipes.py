import math
import unittest

from lowpolylab import RECIPES, generate_asset
from lowpolylab.generator import build_collider
from lowpolylab.mesh import Mesh, vcross, vlen, vsub
from lowpolylab.palettes import PALETTES


class RecipeTests(unittest.TestCase):
    def test_catalog_has_ten_distinct_recipes(self):
        self.assertEqual(len(RECIPES), 10)
        self.assertEqual(len(set(RECIPES)), 10)
        for recipe in RECIPES.values():
            self.assertTrue(recipe.name and recipe.name_en and recipe.description)
            self.assertIn(recipe.default_palette, PALETTES)
            self.assertTrue(recipe.example_prompt)
            self.assertGreaterEqual(len(recipe.tags), 3)
            self.assertTrue(callable(recipe.build))

    def test_every_recipe_and_detail_level_has_valid_geometry(self):
        for rid, recipe in RECIPES.items():
            for detail in ("low", "medium", "high"):
                with self.subTest(recipe=rid, detail=detail):
                    asset = generate_asset(
                        recipe.example_prompt, seed=7, recipe=rid,
                        palette=recipe.default_palette, detail=detail, size=1.0,
                    )
                    mesh = asset.mesh
                    manifest = asset.manifest
                    self.assertGreater(len(mesh.faces), 100)
                    self.assertEqual(len(mesh.vertices), len(set(mesh.vertices)))
                    for vertex in mesh.vertices:
                        self.assertTrue(all(math.isfinite(v) for v in vertex))
                    for face in mesh.faces:
                        self.assertEqual(len({face.a, face.b, face.c}), 3)
                        self.assertTrue(0 <= min(face.a, face.b, face.c))
                        self.assertLess(max(face.a, face.b, face.c), len(mesh.vertices))
                        self.assertAlmostEqual(vlen(face.normal), 1.0, places=5)
                        self.assertTrue(0.62 <= face.shade <= 1.0)
                        a, b, c = (mesh.vertices[i] for i in face.indices())
                        self.assertGreater(0.5 * vlen(vcross(vsub(b, a), vsub(c, a))), 1e-10)
                    stats = manifest["stats"]
                    self.assertEqual(stats["triangles"], mesh.triangle_count())
                    self.assertEqual(stats["vertices"], mesh.export_vertex_count())
                    self.assertEqual(stats["triangles"], len(mesh.faces))
                    self.assertEqual(stats["materials"], len(mesh.used_roles()))
                    self.assertGreaterEqual(stats["materials"], 3)
                    self.assertEqual(len(manifest["materials"]), stats["materials"])
                    self.assertAlmostEqual(manifest["bounds"]["min"][1], 0.0, places=5)
                    for dim in manifest["bounds"]["dimensions"]:
                        self.assertTrue(math.isfinite(dim) and dim > 0.2)
                    for key in ("glb", "obj", "mtl", "manifest"):
                        self.assertIn(key, manifest["files"])
                    self.assertEqual(manifest["collider"]["type"], recipe.collider)

    def test_detail_levels_increase_triangle_budget(self):
        for rid, recipe in RECIPES.items():
            with self.subTest(recipe=rid):
                counts = [
                    generate_asset("test prompt", recipe=rid, seed=7, detail=detail).manifest["stats"]["triangles"]
                    for detail in ("low", "medium", "high")
                ]
                self.assertLess(counts[0], counts[1])
                self.assertLess(counts[1], counts[2])
                self.assertGreaterEqual(counts[0], 200)
                self.assertLessEqual(counts[2], 4000)

    def test_same_seed_is_deterministic_and_other_seed_changes_mesh(self):
        for rid, recipe in RECIPES.items():
            with self.subTest(recipe=rid):
                kwargs = dict(recipe=rid, palette=recipe.default_palette, detail="medium")
                first = generate_asset(recipe.example_prompt, seed=7, **kwargs)
                second = generate_asset(recipe.example_prompt, seed=7, **kwargs)
                other = generate_asset(recipe.example_prompt, seed=8, **kwargs)
                self.assertEqual(first.glb, second.glb)
                self.assertEqual(first.manifest_json, second.manifest_json)
                self.assertEqual(first.obj, second.obj)
                self.assertNotEqual(first.glb, other.glb)
                self.assertNotEqual(first.manifest["id"], other.manifest["id"])
                self.assertNotEqual(first.manifest["seed"], other.manifest["seed"])

    def test_every_recipe_example_generates_expected_recipe(self):
        for rid, recipe in RECIPES.items():
            with self.subTest(recipe=rid):
                asset = generate_asset(recipe.example_prompt, seed=7)
                self.assertEqual(asset.manifest["recipe"], rid)
                self.assertEqual(asset.manifest["prompt"], recipe.example_prompt)
                self.assertEqual(asset.manifest["schema"], "lowpolylab.asset/1")
                self.assertEqual(asset.manifest["generator"]["name"], "LowPoly Lab")
                self.assertEqual(asset.manifest["generator"]["version"], "1.0.0")

    def test_size_scale_applies_to_bounds_and_collider(self):
        for rid in RECIPES:
            with self.subTest(recipe=rid):
                one = generate_asset("test", recipe=rid, seed=7, palette="frost", detail="medium", size=1.0)
                two = generate_asset("test", recipe=rid, seed=7, palette="frost", detail="medium", size=2.0)
                for d1, d2 in zip(one.manifest["bounds"]["dimensions"], two.manifest["bounds"]["dimensions"]):
                    self.assertAlmostEqual(d1 * 2.0, d2, places=2)
                self.assertEqual(one.manifest["stats"]["triangles"], two.manifest["stats"]["triangles"])
                collider_a, collider_b = one.manifest["collider"], two.manifest["collider"]
                if collider_a["type"] == "sphere":
                    self.assertAlmostEqual(collider_a["radius"] * 2.0, collider_b["radius"], places=2)
                else:
                    self.assertAlmostEqual(collider_a["size"][1] * 2.0, collider_b["size"][1], places=2)

    def test_collider_helper_supports_box_sphere_and_convex(self):
        asset = generate_asset("a tiny mushroom", recipe="mushroom", seed=7, palette="arcane", detail="low")
        box = build_collider(asset.mesh, "box")
        sphere = build_collider(asset.mesh, "sphere")
        convex = build_collider(asset.mesh, "convex")
        self.assertEqual(box["type"], "box")
        self.assertEqual(sphere["type"], "sphere")
        self.assertEqual(convex["type"], "convex")
        self.assertGreater(sphere["radius"], 0.0)
        self.assertIn("note", convex)
        self.assertIsInstance(asset.mesh, Mesh)


if __name__ == "__main__":
    unittest.main()
