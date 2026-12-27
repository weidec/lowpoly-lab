import math
import struct
import unittest

from lowpolylab import RECIPES
from lowpolylab.exporters import export_glb, export_mtl, export_obj, parse_glb
from lowpolylab.generator import generate_asset


def read_accessor(gltf, binary, index):
    acc = gltf["accessors"][index]
    view = gltf["bufferViews"][acc["bufferView"]]
    comps = {"SCALAR": 1, "VEC3": 3}[acc["type"]]
    fmt = {5123: "H", 5125: "I", 5126: "f"}[acc["componentType"]]
    size = struct.calcsize("<" + fmt)
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = view.get("byteStride") or comps * size
    values = []
    for i in range(acc["count"]):
        values.extend(struct.unpack_from("<" + fmt * comps, binary, start + i * stride))
    return values


class ExporterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.asset = generate_asset(
            "a glowing frost crystal cluster", seed=7, palette="frost", detail="medium"
        )
        cls.gltf, cls.binary = parse_glb(cls.asset.glb)

    def test_glb_header_chunks_and_alignment(self):
        data = self.asset.glb
        magic, version, total = struct.unpack_from("<III", data, 0)
        self.assertEqual(magic, 0x46546C67)
        self.assertEqual(version, 2)
        self.assertEqual(total, len(data))
        self.assertEqual(total % 4, 0)
        json_len, json_type = struct.unpack_from("<II", data, 12)
        self.assertEqual(json_type, 0x4E4F534A)
        self.assertEqual(json_len % 4, 0)
        bin_len, bin_type = struct.unpack_from("<II", data, 20 + json_len)
        self.assertEqual(bin_type, 0x004E4942)
        self.assertEqual(bin_len % 4, 0)
        self.assertEqual(20 + json_len + 8 + bin_len, len(data))
        self.assertEqual(self.gltf["asset"]["version"], "2.0")
        self.assertEqual(self.gltf["buffers"][0]["byteLength"], len(self.binary))
        for view in self.gltf["bufferViews"]:
            self.assertEqual(view["byteOffset"] % 4, 0)
            self.assertLessEqual(view["byteOffset"] + view["byteLength"], len(self.binary) + 3)
        self.assertNotIn("nan", data.decode("latin1").lower())

    def test_glb_mesh_counts_and_buffer_integrity(self):
        manifest = self.asset.manifest
        total_tris = 0
        total_verts = 0
        for primitive in self.gltf["meshes"][0]["primitives"]:
            attrs = primitive["attributes"]
            self.assertEqual(primitive["mode"], 4)
            positions = read_accessor(self.gltf, self.binary, attrs["POSITION"])
            normals = read_accessor(self.gltf, self.binary, attrs["NORMAL"])
            colors = read_accessor(self.gltf, self.binary, attrs["COLOR_0"])
            indices = read_accessor(self.gltf, self.binary, primitive["indices"])
            count = len(positions) // 3
            total_verts += count
            self.assertEqual(len(normals), len(positions))
            self.assertEqual(len(colors), len(positions))
            self.assertTrue(all(math.isfinite(v) for v in positions + normals + colors))
            self.assertTrue(all(abs(math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) - 1.0) < 1e-3
                                for n in zip(normals[0::3], normals[1::3], normals[2::3])))
            self.assertTrue(all(0.0 < c <= 1.0001 for c in colors))
            self.assertTrue(indices)
            self.assertEqual(len(indices) % 3, 0)
            self.assertLess(max(indices), count)
            self.assertGreaterEqual(min(indices), 0)
            total_tris += len(indices) // 3
            accessor = self.gltf["accessors"][attrs["POSITION"]]
            xs, ys, zs = positions[0::3], positions[1::3], positions[2::3]
            self.assertAlmostEqual(accessor["min"][0], min(xs), places=5)
            self.assertAlmostEqual(accessor["max"][1], max(ys), places=5)
        self.assertEqual(total_tris, manifest["stats"]["triangles"])
        self.assertEqual(total_verts, manifest["stats"]["vertices"])
        self.assertEqual(len(self.gltf["meshes"][0]["primitives"]), manifest["stats"]["materials"])
        self.assertEqual(len(self.gltf["materials"]), manifest["stats"]["materials"])

    def test_glb_materials_pbr_and_vertex_colours(self):
        materials = self.gltf["materials"]
        names = {m["name"] for m in materials}
        self.assertEqual(names, {m["role"] for m in self.asset.manifest["materials"]})
        for material in materials:
            pbr = material["pbrMetallicRoughness"]
            factor = pbr["baseColorFactor"]
            self.assertEqual(len(factor), 4)
            self.assertEqual(factor[3], 1.0)
            self.assertTrue(all(0.0 <= v <= 1.0 for v in factor))
            self.assertGreater(sum(factor[:3]), 0.01)
            self.assertTrue(0.0 <= pbr["roughnessFactor"] <= 1.0)
            self.assertTrue(0.0 <= pbr["metallicFactor"] <= 1.0)
            if material["name"] == "glow":
                self.assertIn("emissiveFactor", material)
                self.assertGreater(sum(material["emissiveFactor"]), 0.05)
        self.assertGreater(self.asset.manifest["stats"]["materials"], 2)

    def test_obj_and_mtl_reference_valid_indices(self):
        obj = self.asset.obj
        lines = obj.splitlines()
        vertex_count = sum(1 for line in lines if line.startswith("v "))
        normal_count = sum(1 for line in lines if line.startswith("vn "))
        face_lines = [line for line in lines if line.startswith("f ")]
        self.assertEqual(vertex_count, len(self.asset.mesh.vertices))
        self.assertEqual(len(face_lines), self.asset.manifest["stats"]["triangles"])
        for line in face_lines:
            parts = line.split()[1:]
            self.assertEqual(len(parts), 3)
            for part in parts:
                vi, ni = part.split("//")
                self.assertTrue(1 <= int(vi) <= vertex_count)
                self.assertTrue(1 <= int(ni) <= normal_count)
        self.assertIn(f"mtllib {self.asset.manifest['files']['mtl']}", lines)
        used_mtl = {line.split()[1] for line in lines if line.startswith("usemtl ")}
        self.assertEqual(used_mtl, {m["role"] for m in self.asset.manifest["materials"]})
        mtl_names = {line.split()[1] for line in self.asset.mtl.splitlines() if line.startswith("newmtl ")}
        self.assertEqual(mtl_names, used_mtl)
        self.assertNotIn("nan", obj.lower())
        self.assertNotIn("nan", self.asset.mtl.lower())

    def test_manifest_fields_and_ground_contact(self):
        m = self.asset.manifest
        for key in ("schema", "generator", "id", "name", "recipe", "prompt", "seed", "palette",
                    "options", "parameters", "stats", "bounds", "collider", "materials", "tags", "files"):
            self.assertIn(key, m)
        self.assertEqual(m["seed"], 7)
        self.assertEqual(m["recipe"], "crystal_cluster")
        self.assertEqual(m["palette"]["id"], "frost")
        self.assertEqual(m["files"]["glb"], m["id"] + ".glb")
        self.assertEqual(m["collider"]["type"], "box")
        self.assertEqual(len(m["collider"]["size"]), 3)
        self.assertAlmostEqual(m["bounds"]["min"][1], 0.0, places=6)
        dims = self.asset.mesh.dimensions()
        for actual, recorded in zip(dims, m["bounds"]["dimensions"]):
            self.assertAlmostEqual(actual, recorded, places=3)
        self.assertGreater(m["stats"]["triangles"], 100)
        self.assertGreater(m["stats"]["vertices"], 100)
        self.assertIn("prompt", m)

    def test_exports_are_deterministic(self):
        again = generate_asset("a glowing frost crystal cluster", seed=7, palette="frost", detail="medium")
        self.assertEqual(self.asset.glb, again.glb)
        self.assertEqual(self.asset.manifest_json, again.manifest_json)
        other = generate_asset("a glowing frost crystal cluster", seed=8, palette="frost", detail="medium")
        self.assertNotEqual(self.asset.glb, other.glb)
        self.assertNotEqual(self.asset.manifest_json, other.manifest_json)
        self.assertEqual(len(export_glb(self.asset.mesh, "frost", "x")), len(export_glb(self.asset.mesh, "frost", "x")))
        self.assertTrue(export_obj(self.asset.mesh, "frost", "x", "x.mtl").startswith("# LowPoly Lab"))
        self.assertTrue(export_mtl(self.asset.mesh, "frost").startswith("# LowPoly Lab"))


if __name__ == "__main__":
    unittest.main()
