import unittest

from lowpolylab import RECIPES, parse_prompt
from lowpolylab.generator import GenerationError, generate_asset
from lowpolylab.palettes import PALETTES


class PromptParserTests(unittest.TestCase):
    def test_chinese_prompts_map_to_expected_recipe_and_palette(self):
        cases = {
            "一座散发寒光的冰晶矿簇，六棱晶柱从苔藓岩基上长出": ("crystal_cluster", "frost"),
            "一棵森语松树，层叠的针叶树冠与粗壮板根": ("pine_tree", "verdant"),
            "长满苔藓的远古巨石，旁边有草丛": ("mossy_rock", "verdant"),
            "一丛荧光魔法蘑菇，菌褶发出微光": ("mushroom", "arcane"),
            "一把刻着符文的余烬短剑，金色展翼护手": ("sword", "ember"),
            "一面橡木圆盾，红蓝纹章环": ("shield", "royal"),
            "一只华丽的皇家宝箱，橡木板与金色包边": ("chest", "royal"),
            "一只橡木酒桶，四道铁箍和铆钉": ("barrel", "ember"),
            "一瓶荧光魔法药水，软木塞和符文标签": ("potion", "arcane"),
            "一座自动哨戒炮塔，蓝色装甲和双联炮管": ("turret", "frost"),
        }
        for prompt, (recipe, palette) in cases.items():
            with self.subTest(prompt=prompt):
                intent = parse_prompt(prompt)
                self.assertEqual(intent.recipe, recipe)
                self.assertEqual(intent.palette, palette)
                self.assertTrue(intent.recipe_detected)

    def test_english_prompts_map_to_expected_recipe(self):
        cases = {
            "a glowing blue crystal cluster growing from stone": ("crystal_cluster", "frost"),
            "a tall low poly pine tree for a forest": ("pine_tree", "verdant"),
            "an ancient mossy boulder with glowing ore": ("mossy_rock", "verdant"),
            "a cluster of glowcap mushrooms": ("mushroom", "arcane"),
            "an ember runic shortsword with a guard": ("sword", "ember"),
            "a heraldic round shield with a golden boss": ("shield", "royal"),
            "a royal treasure chest with gold bands": ("chest", "royal"),
            "an oak barrel with four iron hoops": ("barrel", "ember"),
            "a glowing purple mana potion flask": ("potion", "arcane"),
            "an armored sentry turret with twin barrels": ("turret", "frost"),
        }
        for prompt, (recipe, palette) in cases.items():
            with self.subTest(prompt=prompt):
                intent = parse_prompt(prompt)
                self.assertEqual(intent.recipe, recipe)
                self.assertEqual(intent.palette, palette)

    def test_detail_and_size_cues(self):
        large = parse_prompt("A huge, highly detailed arcane crystal cluster")
        self.assertEqual(large.recipe, "crystal_cluster")
        self.assertEqual(large.detail, "high")
        self.assertTrue(large.detail_detected)
        self.assertEqual(large.size, 1.4)
        self.assertTrue(large.size_detected)
        small = parse_prompt("tiny simple mushroom")
        self.assertEqual(small.recipe, "mushroom")
        self.assertEqual(small.detail, "low")
        self.assertEqual(small.size, 0.72)
        standard = parse_prompt("a stone boulder")
        self.assertEqual(standard.detail, "medium")
        self.assertEqual(standard.size, 1.0)
        self.assertFalse(standard.detail_detected)
        self.assertFalse(standard.size_detected)

    def test_palette_keywords_override_recipe_default(self):
        self.assertEqual(parse_prompt("crystal cluster in forest green").palette, "verdant")
        self.assertEqual(parse_prompt("purple arcane crystal cluster").palette, "arcane")
        self.assertEqual(parse_prompt("royal golden treasure chest").palette, "royal")
        self.assertEqual(parse_prompt("crimson ember sword").palette, "ember")
        self.assertEqual(parse_prompt("frost shield").palette, "frost")

    def test_unknown_prompt_falls_back_and_validation(self):
        intent = parse_prompt("zzzz qqqq blorf")
        self.assertEqual(intent.recipe, "crystal_cluster")
        self.assertFalse(intent.recipe_detected)
        self.assertEqual(intent.palette, "arcane")
        self.assertTrue(intent.palette_from_default)
        self.assertTrue(intent.notes)
        for bad in ("", "   ", "\n\t"):
            with self.assertRaises(ValueError):
                parse_prompt(bad)
        with self.assertRaises(ValueError):
            parse_prompt("x" * 601)
        self.assertEqual(parse_prompt("x" * 600).recipe, "crystal_cluster")

    def test_all_recipe_examples_resolve_to_their_recipe(self):
        for rid, recipe in RECIPES.items():
            with self.subTest(recipe=rid):
                intent = parse_prompt(recipe.example_prompt)
                self.assertEqual(intent.recipe, rid)
                self.assertTrue(intent.recipe_detected)
                self.assertTrue(recipe.example_prompt)
                self.assertIn(recipe.default_palette, PALETTES)

    def test_explicit_overrides_and_generator_validation(self):
        asset = generate_asset(
            "a crystal cluster", seed=9, recipe="shield", palette="verdant", detail="high", size=1.25
        )
        self.assertEqual(asset.manifest["recipe"], "shield")
        self.assertEqual(asset.manifest["palette"]["id"], "verdant")
        self.assertEqual(asset.manifest["options"]["detail"], "high")
        self.assertEqual(asset.manifest["options"]["size"], 1.25)
        self.assertEqual(asset.manifest["seed"], 9)
        with self.assertRaises(GenerationError):
            generate_asset("crystal cluster", recipe="dragon")
        with self.assertRaises(GenerationError):
            generate_asset("crystal cluster", palette="neon")
        with self.assertRaises(GenerationError):
            generate_asset("crystal cluster", detail="ultra")
        with self.assertRaises(GenerationError):
            generate_asset("crystal cluster", size=3.0)
        with self.assertRaises(GenerationError):
            generate_asset("crystal cluster", seed=-1)
        with self.assertRaises(GenerationError):
            generate_asset("crystal cluster", seed=True)
        with self.assertRaises(GenerationError):
            generate_asset("crystal cluster", name="../escape")


if __name__ == "__main__":
    unittest.main()
