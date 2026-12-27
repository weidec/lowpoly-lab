import base64
import io
import json
import threading
import unittest
import urllib.error
import urllib.request
import zipfile

from lowpolylab import RECIPES, generate_asset
from lowpolylab.exporters import parse_glb
from lowpolylab.palettes import PALETTE_IDS
from lowpolylab.server import create_server


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(0, quiet=True)
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        cls.thread.start()
        cls.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def request(self, path, *, data=None, headers=None, method=None):
        body = None
        if data is not None:
            body = json.dumps(data).encode("utf-8") if not isinstance(data, bytes) else data
            headers = {"Content-Type": "application/json", **(headers or {})}
        req = urllib.request.Request(self.base + path, data=body, headers=headers or {}, method=method)
        try:
            with self.opener.open(req, timeout=20) as response:
                return response.status, dict(response.headers), response.read()
        except urllib.error.HTTPError as error:
            return error.code, dict(error.headers), error.read()

    def test_server_binds_loopback_and_serves_health_catalog_and_spa(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        status, _, body = self.request("/api/health")
        self.assertEqual(status, 200)
        health = json.loads(body)
        self.assertTrue(health["ok"])
        self.assertEqual(health["recipes"], 10)
        self.assertEqual(health["palettes"], 5)
        self.assertEqual(health["bind"], "127.0.0.1")

        status, _, body = self.request("/api/recipes")
        self.assertEqual(status, 200)
        catalog = json.loads(body)
        self.assertEqual([r["id"] for r in catalog["recipes"]], list(RECIPES))
        self.assertEqual([p["id"] for p in catalog["palettes"]], list(PALETTE_IDS))
        self.assertEqual(len(catalog["quick_prompts"]), 6)
        self.assertEqual(len(catalog["details"]), 3)

        status, headers, body = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        html = body.decode("utf-8")
        self.assertIn("LowPoly Lab", html)
        self.assertIn('id="gl-canvas"', html)
        self.assertIn("不是提示词生成器", html)

        for route, needle in (("/static/app.js", "LowPolyViewer"), ("/static/styles.css", "--lime"), ("/static/favicon.svg", "<svg")):
            status, _, body = self.request(route)
            self.assertEqual(status, 200, route)
            self.assertIn(needle, body.decode("utf-8"))
            self.assertEqual(self.request(route, method="HEAD")[0], 200)

        self.assertEqual(self.request("/api/nope")[0], 404)
        self.assertEqual(self.request("/static/%2e%2e/server.py")[0], 404)
        self.assertEqual(self.request("/somewhere-else")[0], 404)
        self.assertEqual(self.request("/favicon.ico")[0], 204)

    def test_parse_and_generate_endpoints(self):
        status, _, body = self.request("/api/parse", data={"prompt": "一把余烬符文短剑"})
        self.assertEqual(status, 200)
        parsed = json.loads(body)
        self.assertEqual(parsed["intent"]["recipe"], "sword")
        self.assertEqual(parsed["intent"]["palette"], "ember")

        payload = {
            "prompt": "一座散发寒光的冰晶矿簇",
            "seed": 7,
            "recipe": "crystal_cluster",
            "palette": "frost",
            "detail": "medium",
            "size": 1.0,
        }
        status, headers, body = self.request("/api/generate", data=payload)
        self.assertEqual(status, 200)
        self.assertIn("application/json", headers["Content-Type"])
        data = json.loads(body)
        self.assertTrue(data["ok"])
        manifest = data["manifest"]
        files = data["files"]
        self.assertEqual(manifest["seed"], 7)
        self.assertEqual(manifest["recipe"], "crystal_cluster")
        self.assertEqual(manifest["palette"]["id"], "frost")
        self.assertEqual(files["names"], manifest["files"])
        glb = base64.b64decode(files["glb_base64"])
        self.assertEqual(len(glb), files["sizes"]["glb"])
        self.assertEqual(glb[:4], b"glTF")
        gltf, _ = parse_glb(glb)
        self.assertEqual(gltf["asset"]["version"], "2.0")
        self.assertIn("f ", files["obj"])
        self.assertIn("newmtl ", files["mtl"])
        self.assertEqual(json.loads(files["manifest_json"]), manifest)

        direct = generate_asset(
            payload["prompt"], seed=7, recipe="crystal_cluster", palette="frost", detail="medium", size=1.0
        )
        self.assertEqual(manifest, direct.manifest)
        self.assertEqual(files["obj"], direct.obj)
        self.assertEqual(files["mtl"], direct.mtl)
        self.assertEqual(files["glb_base64"], base64.b64encode(direct.glb).decode("ascii"))

    def test_generate_auto_options_and_prompt_inference(self):
        status, _, body = self.request("/api/generate", data={"prompt": "苔藓巨石", "seed": 12})
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual(data["manifest"]["recipe"], "mossy_rock")
        self.assertEqual(data["manifest"]["palette"]["id"], "verdant")
        self.assertEqual(data["manifest"]["seed"], 12)
        self.assertIn("recipe_scores", data["intent"])
        self.assertEqual(data["intent"]["recipe"], "mossy_rock")

    def test_pack_endpoint_returns_zip_with_three_seed_variants(self):
        payload = {
            "prompt": "a frost crystal cluster",
            "seed": 20,
            "recipe": "crystal_cluster",
            "palette": "frost",
            "detail": "low",
            "size": 1.0,
            "count": 3,
        }
        status, headers, body = self.request("/api/pack", data=payload)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "application/zip")
        filename = headers["X-LowPolyLab-Filename"]
        self.assertTrue(filename.startswith("lowpoly_pack_crystal_cluster_frost_low_s20x3"))
        self.assertIn(filename, headers["Content-Disposition"])
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            names = archive.namelist()
            self.assertEqual(len(names), 14)
            self.assertEqual(len(set(names)), 14)
            self.assertIn("pack.json", names)
            self.assertIn("README.txt", names)
            pack = json.loads(archive.read("pack.json"))
            self.assertEqual(pack["seeds"], [20, 21, 22])
            self.assertEqual(pack["count"], 3)
            self.assertEqual(len(pack["assets"]), 3)
            for seed in (20, 21, 22):
                prefix = f"crystal_cluster_frost_low_s{seed:02d}"
                for ext in ("glb", "obj", "mtl", "json"):
                    self.assertIn(f"{prefix}.{ext}", names)
                glb = archive.read(prefix + ".glb")
                self.assertEqual(glb[:4], b"glTF")
                manifest = json.loads(archive.read(prefix + ".json"))
                self.assertEqual(manifest["seed"], seed)
            self.assertTrue(archive.testzip() is None)

    def test_api_validation_errors_and_methods(self):
        cases = [
            ("/api/generate", {"prompt": ""}, 400),
            ("/api/generate", {"prompt": "crystal cluster", "recipe": "unicorn"}, 400),
            ("/api/generate", {"prompt": "crystal cluster", "palette": "neon"}, 400),
            ("/api/generate", {"prompt": "crystal cluster", "detail": "ultra"}, 400),
            ("/api/generate", {"prompt": "crystal cluster", "seed": -5}, 400),
            ("/api/generate", {"prompt": "crystal cluster", "seed": True}, 400),
            ("/api/generate", {"prompt": "crystal cluster", "size": 9}, 400),
            ("/api/generate", {"prompt": "crystal cluster", "size": "not-a-number"}, 400),
            ("/api/generate", {"seed": 1}, 400),
            ("/api/generate", {"prompt": 123}, 400),
            ("/api/pack", {"prompt": "crystal", "count": 9}, 400),
            ("/api/pack", {"prompt": "crystal", "count": True}, 400),
        ]
        for path, payload, expected in cases:
            with self.subTest(path=path, payload=payload):
                status, _, body = self.request(path, data=payload)
                self.assertEqual(status, expected)
                error = json.loads(body)
                self.assertFalse(error["ok"])
                self.assertTrue(error["error"])
        status, _, body = self.request("/api/generate", data=b"{not valid json")
        self.assertEqual(status, 400)
        self.assertFalse(json.loads(body)["ok"])
        self.assertEqual(self.request("/api/generate", data=[1, 2, 3])[0], 400)
        status, headers, _ = self.request("/api/generate", method="GET")
        self.assertEqual(status, 404)
        status, headers, _ = self.request("/api/generate", method="OPTIONS")
        self.assertEqual(status, 204)
        self.assertIn("POST", headers["Allow"])

    def test_no_cache_for_api_and_security_headers(self):
        status, headers, _ = self.request("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(headers["X-Frame-Options"], "DENY")
        self.assertEqual(headers["Referrer-Policy"], "no-referrer")


if __name__ == "__main__":
    unittest.main()
