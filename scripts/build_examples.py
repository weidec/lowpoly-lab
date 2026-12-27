"""Regenerate the curated examples/ folder (run from the repository root)."""

from __future__ import annotations

from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lowpolylab import RECIPES, generate_asset, generate_seed_pack  # noqa: E402
from lowpolylab.generator import write_asset_files  # noqa: E402

EXAMPLES_DIR = ROOT / "examples"


def main() -> int:
    EXAMPLES_DIR.mkdir(exist_ok=True)
    # Only remove files this script owns; keep examples/README.md regenerated below.
    for pattern in ("*.glb", "*.obj", "*.mtl", "*.json", "*.zip"):
        for path in EXAMPLES_DIR.glob(pattern):
            path.unlink()

    rows: list[tuple[str, str, str, str, str, int, int, list[float], str]] = []
    for recipe_id, recipe in RECIPES.items():
        asset = generate_asset(recipe.example_prompt, seed=7, recipe=recipe_id)
        write_asset_files(asset, str(EXAMPLES_DIR))
        manifest = asset.manifest
        rows.append(
            (
                manifest["id"],
                recipe_id,
                manifest["name"],
                manifest["name_en"],
                manifest["palette"]["name"],
                manifest["stats"]["triangles"],
                manifest["stats"]["vertices"],
                manifest["bounds"]["dimensions"],
                manifest["files"]["glb"],
            )
        )
        print(f"built {manifest['id']}  tris={manifest['stats']['triangles']} verts={manifest['stats']['vertices']}")

    pack_bytes, pack_name, pack_manifest = generate_seed_pack(
        RECIPES["crystal_cluster"].example_prompt,
        seed=7,
        recipe="crystal_cluster",
        palette="frost",
        detail="medium",
        count=3,
    )
    (EXAMPLES_DIR / pack_name).write_bytes(pack_bytes)
    print(f"built {pack_name}  seeds={pack_manifest['seeds']}")

    lines = [
        "# LowPoly Lab · 示例输出",
        "",
        "本目录全部由 `python scripts/build_examples.py` 程序化生成，未手工编辑。",
        "每个资产包含可直接导入引擎的 `.glb`、Wavefront `.obj` + `.mtl` 和完整 `.json` 清单。",
        "",
        "| 资产 | 配方 | 配色 | 三角面 | 导出顶点 | 尺寸 (X × Y × Z) | 文件 |",
        "|---|---|---|---:|---:|---|---|",
    ]
    for asset_id, recipe_id, name, name_en, palette_name, tris, verts, dims, glb_name in rows:
        dims_text = " × ".join(f"{v:.2f}" for v in dims)
        lines.append(
            f"| {name} | `{recipe_id}` | {palette_name} | {tris:,} | {verts:,} | {dims_text} | "
            f"[GLB]({glb_name}) · [OBJ]({glb_name[:-4]}.obj) · [JSON]({glb_name[:-4]}.json) |"
        )
    lines.extend(
        [
            "",
            "## 3 种子合集",
            "",
            f"[{pack_name}]({pack_name}) 包含种子 7、8、9 三个水晶矿簇变体（各 GLB + OBJ + MTL + JSON），"
            "以及 `pack.json` 与 `README.txt`。",
            "",
            "> 这些是风格化程序化低模资产：不含贴图 / UV / 骨骼 / 动画；manifest 中的 collider 是建议，不是物理引擎烘焙结果。",
            "",
        ]
    )
    (EXAMPLES_DIR / "README.md").write_text("\n".join(lines), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
