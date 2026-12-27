import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = Path(tempfile.mkdtemp(prefix=".test-tmp-", dir=ROOT))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp, ignore_errors=True)

    def run_cli(self, *args, timeout=60):
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, "-m", "lowpolylab", *args],
            cwd=ROOT,
            capture_output=True,
            timeout=timeout,
            env=env,
        )

    def test_cli_generates_glb_obj_mtl_and_manifest(self):
        out = self.temp / "out-basic"
        result = self.run_cli("一把刻着符文的余烬短剑", "--seed", "7", "--out", str(out))
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        stdout = result.stdout.decode("utf-8", "replace")
        self.assertIn("已生成真实 3D 网格", stdout)
        self.assertIn("三角面", stdout)
        self.assertIn("余烬", stdout)
        files = sorted(path.name for path in out.iterdir())
        self.assertEqual(len(files), 4)
        stem = "sword_ember_medium_s07"
        self.assertEqual(files, [f"{stem}.glb", f"{stem}.json", f"{stem}.mtl", f"{stem}.obj"])
        manifest = json.loads((out / f"{stem}.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["recipe"], "sword")
        self.assertEqual(manifest["palette"]["id"], "ember")
        self.assertEqual(manifest["seed"], 7)
        self.assertEqual((out / f"{stem}.glb").read_bytes()[:4], b"glTF")
        self.assertIn("mtllib sword_ember_medium_s07.mtl", (out / f"{stem}.obj").read_text(encoding="utf-8"))

    def test_cli_list_json_and_forced_options(self):
        listing = self.run_cli("--list")
        self.assertEqual(listing.returncode, 0)
        text = listing.stdout.decode("utf-8", "replace")
        self.assertIn("配方 (10)", text)
        self.assertIn("crystal_cluster", text)
        self.assertIn("配色 (5)", text)

        out = self.temp / "out-json"
        result = self.run_cli(
            "a tiny mushroom", "--seed", "3", "--out", str(out), "--recipe", "turret",
            "--palette", "royal", "--detail", "high", "--size", "1.5", "--name", "my_turret", "--json",
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        manifest = json.loads(result.stdout.decode("utf-8"))
        self.assertEqual(manifest["id"], "my_turret")
        self.assertEqual(manifest["recipe"], "turret")
        self.assertEqual(manifest["palette"]["id"], "royal")
        self.assertEqual(manifest["options"]["detail"], "high")
        self.assertEqual(manifest["options"]["size"], 1.5)
        self.assertTrue((out / "my_turret.glb").is_file())
        self.assertTrue((out / "my_turret.json").is_file())

    def test_cli_pack_and_error_codes(self):
        out = self.temp / "out-pack"
        result = self.run_cli("a frost crystal cluster", "--seed", "30", "--out", str(out), "--pack", "3")
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        zips = list(out.glob("*.zip"))
        self.assertEqual(len(zips), 1)
        self.assertIn("s30x3", zips[0].name)
        with zipfile.ZipFile(zips[0]) as archive:
            self.assertEqual(len(archive.namelist()), 14)
            self.assertIn("pack.json", archive.namelist())
        bad_size = self.run_cli("a crystal cluster", "--out", str(out), "--size", "3")
        self.assertEqual(bad_size.returncode, 2)
        self.assertIn("错误", bad_size.stderr.decode("utf-8", "replace"))
        empty = self.run_cli("--out", str(out))
        self.assertEqual(empty.returncode, 2)
        bad_pack = self.run_cli("a crystal cluster", "--out", str(out), "--pack", "8")
        self.assertEqual(bad_pack.returncode, 2)
        version = self.run_cli("--version")
        self.assertEqual(version.returncode, 0)
        self.assertIn("LowPoly Lab 1.0.0", version.stdout.decode("utf-8", "replace"))


if __name__ == "__main__":
    unittest.main()
