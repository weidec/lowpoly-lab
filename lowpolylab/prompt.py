"""Local, deterministic keyword/intent parser for Chinese and English prompts."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Iterable

from .palettes import PALETTES
from .recipes import RECIPES, RECIPE_IDS

# ---------------------------------------------------------------------------
# Keyword tables: (keyword, weight).  ASCII keywords match on word boundaries
# with simple English plurals; Chinese keywords match as substrings.

RECIPE_KEYWORDS: dict[str, tuple[tuple[str, float], ...]] = {
    "crystal_cluster": (
        ("水晶矿簇", 5.0), ("水晶簇", 4.2), ("冰晶矿簇", 4.4), ("晶簇", 3.4), ("水晶矿", 4.0),
        ("紫水晶", 4.0), ("冰晶", 2.7), ("晶矿", 3.4), ("矿簇", 3.4), ("矿石", 2.2),
        ("矿脉", 2.4), ("晶石", 2.4), ("晶柱", 2.6), ("宝石簇", 3.6),
        ("crystal cluster", 5.0), ("crystal", 3.0), ("crystals", 3.0), ("crystal node", 4.0),
        ("ore node", 4.0), ("ore", 2.5), ("geode", 3.5), ("quartz", 3.3), ("mineral", 2.2),
        ("gemstone cluster", 4.5),
    ),
    "pine_tree": (
        ("松树", 3.8), ("针叶树", 3.8), ("针叶林", 2.8), ("云杉", 3.6), ("冷杉", 3.6),
        ("树冠", 2.2), ("树木", 2.4), ("古树", 2.6), ("大树", 2.4), ("森林", 2.4),
        ("松", 2.0), ("树", 1.5),
        ("pine tree", 4.2), ("pine", 3.4), ("fir", 3.4), ("spruce", 3.5), ("conifer", 3.6),
        ("coniferous", 3.4), ("evergreen", 2.6), ("tree", 2.2), ("trees", 2.2), ("forest", 2.3),
        ("woodland", 1.8),
    ),
    "mossy_rock": (
        ("苔藓巨石", 4.8), ("苔藓岩", 4.2), ("苔藓", 3.0), ("巨石", 3.8), ("巨岩", 3.5),
        ("岩石", 3.2), ("石块", 3.2), ("石头", 2.8), ("岩体", 2.8), ("石堆", 2.8),
        ("岩块", 2.8), ("山石", 2.8), ("鹅卵石", 2.4), ("岩基", 2.2),
        ("mossy rock", 4.6), ("mossbound boulder", 5.0), ("mossy boulder", 4.6),
        ("boulder", 3.6), ("rock", 2.6), ("rocks", 2.6), ("stone", 2.6), ("stones", 2.6),
        ("moss", 2.4), ("mossy", 2.4), ("cliff", 2.4),
    ),
    "mushroom": (
        ("荧光蘑菇", 4.4), ("蘑菇", 3.8), ("菌菇", 3.8), ("毒菇", 3.8), ("菌类", 3.0),
        ("蕈", 3.0), ("伞盖", 2.0), ("菌褶", 2.2), ("孢子", 1.5),
        ("glowcap", 3.8), ("mushroom", 3.8), ("mushrooms", 3.8), ("toadstool", 3.8),
        ("fungus", 3.2), ("fungi", 3.2), ("shroom", 3.2), ("spore", 1.2), ("spores", 1.2),
    ),
    "sword": (
        ("符文短剑", 5.0), ("符文剑", 4.4), ("短剑", 4.2), ("长剑", 4.2), ("宝剑", 4.2),
        ("大剑", 4.0), ("圣剑", 4.2), ("魔剑", 4.2), ("匕首", 3.8), ("刀剑", 3.4),
        ("剑身", 3.0), ("剑", 2.3), ("刀刃", 2.8), ("利刃", 2.4),
        ("shortsword", 4.2), ("broadsword", 4.2), ("longsword", 4.2), ("sword", 3.2),
        ("swords", 3.2), ("blade", 2.7), ("blades", 2.7), ("dagger", 3.8), ("rapier", 3.5),
        ("saber", 3.5), ("sabre", 3.5), ("katana", 3.5),
    ),
    "shield": (
        ("纹章圆盾", 5.0), ("纹章盾", 4.4), ("圆盾", 4.2), ("木盾", 3.8), ("盾牌", 3.8),
        ("护盾", 3.4), ("巨盾", 3.8), ("盾", 2.8),
        ("round shield", 4.4), ("heraldic shield", 4.6), ("shield", 3.3), ("shields", 3.3),
        ("buckler", 3.6), ("aegis", 3.4),
    ),
    "chest": (
        ("皇家宝箱", 4.8), ("藏宝箱", 4.4), ("战利品箱", 4.4), ("宝箱", 4.2), ("宝盒", 3.8),
        ("储物箱", 3.4), ("木箱", 3.2), ("箱子", 2.8), ("箱", 1.6),
        ("treasure chest", 4.8), ("treasure box", 4.0), ("loot box", 3.6), ("strongbox", 3.4),
        ("coffer", 3.4), ("chest", 3.4), ("chests", 3.4), ("trunk", 2.4),
    ),
    "barrel": (
        ("橡木酒桶", 4.8), ("橡木桶", 4.4), ("木酒桶", 4.2), ("酒桶", 4.2), ("木桶", 4.2),
        ("水桶", 3.4), ("大桶", 3.4), ("小桶", 3.2), ("桶子", 2.8), ("桶", 2.3),
        ("oak barrel", 4.6), ("barrel", 3.5), ("barrels", 3.5), ("keg", 3.5), ("cask", 3.5),
    ),
    "potion": (
        ("荧光魔药", 4.8), ("魔法药水", 4.6), ("荧光药水", 4.4), ("药水", 4.0), ("魔药", 4.2),
        ("药瓶", 4.0), ("烧瓶", 3.8), ("玻璃瓶", 3.4), ("药剂", 3.4), ("药液", 3.2),
        ("灵药", 3.4), ("圣水", 3.2), ("瓶子", 2.6), ("瓶", 1.5),
        ("glow elixir", 4.6), ("mana potion", 4.4), ("health potion", 4.4), ("potion", 3.8),
        ("potions", 3.8), ("elixir", 3.6), ("flask", 3.4), ("vial", 3.4), ("bottle", 2.8),
        ("brew", 2.4), ("concoction", 3.0), ("tonic", 2.8),
    ),
    "turret": (
        ("哨戒炮塔", 5.0), ("自动炮塔", 4.8), ("哨戒炮", 4.4), ("炮塔", 4.2), ("炮台", 3.8),
        ("机器人", 4.0), ("机甲", 4.0), ("机械哨兵", 4.4), ("哨兵", 3.6), ("自动炮", 4.0),
        ("无人机", 3.6), ("炮管", 2.2), ("机械", 1.8), ("炮", 1.3),
        ("sentry turret", 5.0), ("auto turret", 4.6), ("turret", 3.8), ("sentry", 3.4),
        ("robot", 3.8), ("robots", 3.8), ("mech", 3.8), ("mecha", 3.8), ("automaton", 3.8),
        ("cannon", 2.6), ("drone", 3.0), ("twin barrels", 1.8),
    ),
}

PALETTE_KEYWORDS: dict[str, tuple[tuple[str, float], ...]] = {
    "arcane": (
        ("奥术", 3.4), ("秘法", 3.4), ("秘术", 3.4), ("蓝紫", 3.0), ("紫色", 2.8),
        ("虚空", 2.8), ("星界", 2.8), ("星辰", 2.4), ("魔法", 2.2), ("魔幻", 2.2),
        ("神秘", 2.2), ("紫", 1.9), ("符文", 1.3), ("荧光", 1.3), ("发光", 1.0),
        ("arcane", 3.4), ("mystic", 2.8), ("mystical", 2.8), ("void", 2.8),
        ("purple", 2.8), ("violet", 2.8), ("astral", 2.8), ("celestial", 2.4),
        ("magic", 2.3), ("magical", 2.3), ("rune", 1.3), ("runic", 1.3),
        ("glowing", 1.0), ("glow", 1.0), ("enchantment", 1.6),
    ),
    "ember": (
        ("余烬", 3.8), ("熔炉", 3.4), ("熔岩", 3.4), ("岩浆", 3.4), ("火山", 3.4),
        ("炽焰", 3.4), ("烈焰", 3.4), ("火焰", 3.0), ("熔", 1.8), ("炎", 1.7),
        ("地狱", 2.4), ("锻造", 2.6), ("赤红", 2.8), ("红色", 2.4), ("橙色", 2.2),
        ("火", 1.8), ("红", 1.2), ("橙", 1.5), ("烬", 2.0), ("琥珀", 1.6),
        ("ember", 3.6), ("embers", 3.6), ("flame", 3.0), ("flames", 3.0), ("fire", 2.6),
        ("lava", 3.4), ("magma", 3.4), ("volcano", 3.4), ("forge", 3.0), ("forged", 2.4),
        ("inferno", 3.2), ("molten", 3.0), ("crimson", 2.4), ("red", 1.6),
        ("orange", 1.8), ("blaze", 2.8), ("scorch", 2.4), ("ash", 1.5),
    ),
    "frost": (
        ("霜境", 3.8), ("冰川", 3.4), ("极地", 3.4), ("冰晶", 2.4), ("冰霜", 3.2),
        ("寒冰", 3.2), ("冰封", 3.2), ("冰雪", 3.0), ("冰蓝", 3.2), ("极寒", 3.2),
        ("蓝色", 2.2), ("青色", 2.0), ("寒光", 2.2), ("寒冷", 2.2), ("霜", 2.5),
        ("雪", 2.3), ("冰", 2.2), ("寒", 1.6), ("冻", 1.8), ("蓝", 1.5), ("冬", 1.8),
        ("frost", 3.4), ("frozen", 3.0), ("glacier", 3.4), ("glacial", 3.4),
        ("icy", 2.6), ("ice", 2.4), ("snow", 2.6), ("snowy", 2.6), ("winter", 2.2),
        ("arctic", 3.0), ("blizzard", 2.8), ("cyan", 1.7), ("blue", 1.6), ("teal", 1.6),
        ("cold", 2.0), ("crystal blue", 3.0), ("aurora", 2.2),
    ),
    "verdant": (
        ("森语", 3.8), ("森林", 2.8), ("丛林", 2.8), ("苔原", 3.2), ("青苔", 3.0),
        ("苔藓", 2.6), ("草丛", 2.2), ("草木", 2.6), ("自然", 2.5), ("绿色", 2.5),
        ("翠绿", 2.8), ("木系", 2.6), ("德鲁伊", 2.8), ("林间", 2.4), ("原野", 2.2),
        ("生机", 2.2), ("草", 1.4), ("绿", 1.6), ("叶", 1.3), ("藤蔓", 2.2),
        ("verdant", 3.4), ("forest", 2.8), ("woodland", 2.6), ("moss", 2.5),
        ("mossy", 2.5), ("nature", 2.4), ("green", 2.2), ("emerald", 2.0),
        ("jungle", 3.0), ("grove", 2.6), ("overgrown", 2.6), ("druid", 2.8),
        ("leafy", 2.2), ("botanical", 2.2),
    ),
    "royal": (
        ("赤金", 3.8), ("王庭", 3.8), ("皇家", 3.4), ("国王", 3.2), ("女王", 3.2),
        ("王室", 3.2), ("圣骑士", 3.0), ("骑士", 2.6), ("太阳", 2.4), ("金色", 2.4),
        ("黄金", 2.4), ("鎏金", 2.8), ("红蓝", 3.0), ("纹章", 2.4), ("王冠", 2.4),
        ("贵族", 2.4), ("红色与蓝色", 3.2),
        ("royal", 3.4), ("regal", 3.4), ("king", 2.8), ("queen", 2.8), ("kingly", 2.8),
        ("heraldic", 2.8), ("gold", 2.4), ("golden", 2.4), ("red and blue", 2.8),
        ("paladin", 3.0), ("solar", 2.2), ("crown", 2.4), ("noble", 2.4),
    ),
}

DETAIL_KEYWORDS: dict[str, tuple[tuple[str, float], ...]] = {
    "low": (
        ("低多边形", 3.2), ("低面数", 3.0), ("低模", 3.0), ("极简", 2.8), ("简单", 2.4),
        ("简洁", 2.4), ("轻量", 2.4), ("粗略", 2.2), ("粗糙", 2.0), ("块面", 2.2),
        ("low-poly", 3.0), ("low poly", 3.0), ("lowpoly", 3.0), ("minimal", 2.6),
        ("simple", 2.4), ("chunky", 2.2), ("basic", 2.2), ("lightweight", 2.2),
        ("low detail", 2.8), ("coarse", 2.0),
    ),
    "medium": (
        ("标准", 2.0), ("中等", 2.2), ("常规", 2.0), ("适中", 2.0),
        ("standard", 2.0), ("medium", 2.0), ("balanced", 2.0),
    ),
    "high": (
        ("高精细", 3.4), ("高精度", 3.2), ("细节丰富", 3.2), ("高模", 3.0),
        ("高多边形", 3.0), ("精细", 2.6), ("精致", 2.4), ("复杂", 2.4), ("华丽", 2.2),
        ("high-poly", 3.0), ("high poly", 3.0), ("highpoly", 3.0), ("detailed", 2.8),
        ("intricate", 2.6), ("ornate", 2.6), ("elaborate", 2.6), ("high detail", 2.8),
        ("fine detail", 2.6),
    ),
}

SIZE_KEYWORDS: dict[str, tuple[tuple[str, float], ...]] = {
    "large": (
        ("巨大", 3.2), ("巨型", 3.2), ("庞大", 3.0), ("大型", 2.8), ("大号", 2.4),
        ("高大", 2.4), ("壮硕", 2.2), ("宽阔", 2.0), ("很大", 2.4), ("大", 0.8),
        ("huge", 3.2), ("giant", 3.2), ("colossal", 3.2), ("massive", 3.0),
        ("large", 2.8), ("oversized", 2.6), ("bulky", 2.2), ("big", 2.2),
    ),
    "small": (
        ("迷你", 3.2), ("微型", 3.2), ("小巧", 3.0), ("小型", 2.8), ("小号", 2.4),
        ("娇小", 2.6), ("很小", 2.6), ("小", 0.8),
        ("tiny", 3.2), ("miniature", 3.0), ("mini", 2.8), ("small", 2.6),
        ("little", 2.0), ("compact", 2.2), ("pocket", 1.8),
    ),
}

DETAIL_DESCRIPTIONS = {"low": "低模", "medium": "标准", "high": "精细"}
SIZE_VALUES = {"large": 1.4, "small": 0.72}
_RECIPE_PRIORITY = {rid: index for index, rid in enumerate(RECIPE_IDS)}
_PALETTE_PRIORITY = {pid: index for index, pid in enumerate(PALETTES)}
_ASCII_RE_CACHE: dict[str, re.Pattern[str]] = {}


def _normalize(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text


def _compile_ascii(keyword: str) -> re.Pattern[str]:
    pattern = _ASCII_RE_CACHE.get(keyword)
    if pattern is not None:
        return pattern
    word = re.escape(keyword)
    plural = "" if keyword.endswith("s") else "(?:s|es)?"
    pattern = re.compile(r"(?<![a-z0-9])" + word + plural + r"(?![a-z0-9])")
    _ASCII_RE_CACHE[keyword] = pattern
    return pattern


def _keyword_matches(text: str, keyword: str) -> bool:
    if keyword.isascii():
        return bool(_compile_ascii(keyword).search(text))
    return keyword in text


def _score_table(
    text: str, table: dict[str, Iterable[tuple[str, float]]]
) -> tuple[dict[str, float], dict[str, list[str]]]:
    scores: dict[str, float] = {}
    matches: dict[str, list[str]] = {}
    for key, entries in table.items():
        total = 0.0
        hits: list[str] = []
        for keyword, weight in entries:
            if _keyword_matches(text, keyword):
                total += weight
                hits.append(keyword)
        scores[key] = round(total, 3)
        if hits:
            matches[key] = hits
    return scores, matches


def _pick(
    scores: dict[str, float],
    priority: dict[str, int],
    *,
    threshold: float = 0.0,
) -> tuple[str | None, float]:
    ranked = sorted(scores.items(), key=lambda item: (-item[1], priority.get(item[0], 999)))
    if not ranked or ranked[0][1] <= threshold:
        return None, ranked[0][1] if ranked else 0.0
    return ranked[0][0], ranked[0][1]


@dataclass(frozen=True)
class PromptIntent:
    prompt: str
    recipe: str
    recipe_name: str
    recipe_detected: bool
    recipe_confidence: float
    palette: str
    palette_name: str
    palette_detected: bool
    palette_from_default: bool
    palette_confidence: float
    detail: str
    detail_label: str
    detail_detected: bool
    size: float
    size_detected: bool
    size_label: str
    matched_recipe_keywords: tuple[str, ...] = ()
    matched_palette_keywords: tuple[str, ...] = ()
    recipe_scores: dict[str, float] = field(default_factory=dict)
    palette_scores: dict[str, float] = field(default_factory=dict)
    notes: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "prompt": self.prompt,
            "recipe": self.recipe,
            "recipe_name": self.recipe_name,
            "recipe_detected": self.recipe_detected,
            "recipe_confidence": self.recipe_confidence,
            "palette": self.palette,
            "palette_name": self.palette_name,
            "palette_detected": self.palette_detected,
            "palette_from_default": self.palette_from_default,
            "palette_confidence": self.palette_confidence,
            "detail": self.detail,
            "detail_label": self.detail_label,
            "detail_detected": self.detail_detected,
            "size": self.size,
            "size_detected": self.size_detected,
            "size_label": self.size_label,
            "matched_recipe_keywords": list(self.matched_recipe_keywords),
            "matched_palette_keywords": list(self.matched_palette_keywords),
            "recipe_scores": dict(self.recipe_scores),
            "palette_scores": dict(self.palette_scores),
            "notes": list(self.notes),
        }


def parse_prompt(prompt: str) -> PromptIntent:
    """Map a free-form Chinese/English prompt to a recipe and style options.

    The parser is intentionally local, inspectable and deterministic.  Unknown
    prompts fall back to the crystal cluster so every request still yields a
    usable mesh.
    """
    if not isinstance(prompt, str):
        raise ValueError("prompt must be a string")
    original = prompt.strip()
    if not original:
        raise ValueError("prompt must not be empty")
    if len(original) > 600:
        raise ValueError("prompt is too long (max 600 characters)")
    text = _normalize(original)
    notes: list[str] = []

    recipe_scores, recipe_matches = _score_table(text, RECIPE_KEYWORDS)
    recipe, recipe_score = _pick(recipe_scores, _RECIPE_PRIORITY)
    recipe_detected = recipe is not None
    if recipe is None:
        recipe = "crystal_cluster"
        notes.append("未识别到明确配方关键词，已回退到「水晶矿簇」。")
    else:
        ranked = sorted(recipe_scores.items(), key=lambda item: (-item[1], _RECIPE_PRIORITY[item[0]]))
        if len(ranked) > 1 and ranked[1][1] > 0 and recipe_score - ranked[1][1] < 0.6:
            second = RECIPES[ranked[1][0]].name
            notes.append(
                f"提示词同时包含多个配方线索，按匹配强度选择「{RECIPES[recipe].name}」（次选：{second}）。"
            )

    palette_scores, palette_matches = _score_table(text, PALETTE_KEYWORDS)
    palette, palette_score = _pick(palette_scores, _PALETTE_PRIORITY, threshold=0.9)
    palette_detected = palette is not None
    palette_from_default = False
    if palette is None:
        palette = RECIPES[recipe].default_palette
        palette_score = 0.0
        palette_from_default = True
        notes.append(f"未识别到配色线索，使用「{RECIPES[recipe].name}」的默认配色「{PALETTES[palette]['name']}」。")
    else:
        ranked_palettes = sorted(palette_scores.items(), key=lambda item: (-item[1], _PALETTE_PRIORITY[item[0]]))
        if len(ranked_palettes) > 1 and ranked_palettes[1][1] > 0.9 and palette_score - ranked_palettes[1][1] < 0.5:
            notes.append(
                f"配色线索较为混合，已选择匹配度更高的「{PALETTES[palette]['name']}」。"
            )

    detail_scores, detail_matches = _score_table(text, DETAIL_KEYWORDS)
    detail, detail_score = _pick(detail_scores, {"low": 0, "medium": 1, "high": 2}, threshold=0.0)
    if detail is None:
        detail = "medium"
    detail_detected = detail_score > 0.0

    size_scores, _ = _score_table(text, SIZE_KEYWORDS)
    size_key, size_score = _pick(size_scores, {"large": 0, "small": 1})
    if size_key is None:
        size = 1.0
        size_label = "标准"
        size_detected = False
    else:
        size = SIZE_VALUES[size_key]
        size_label = "大型" if size_key == "large" else "小型"
        size_detected = True

    matched_recipe = tuple(recipe_matches.get(recipe, []))
    matched_palette = tuple(palette_matches.get(palette, []))
    confidence = round(min(1.0, max(0.0, recipe_score / 5.0)), 3)

    return PromptIntent(
        prompt=original,
        recipe=recipe,
        recipe_name=RECIPES[recipe].name,
        recipe_detected=recipe_detected,
        recipe_confidence=confidence,
        palette=palette,
        palette_name=PALETTES[palette]["name"],
        palette_detected=palette_detected,
        palette_from_default=palette_from_default,
        palette_confidence=round(min(1.0, palette_score / 3.5), 3),
        detail=detail,
        detail_label=DETAIL_DESCRIPTIONS[detail],
        detail_detected=detail_detected,
        size=size,
        size_detected=size_detected,
        size_label=size_label,
        matched_recipe_keywords=matched_recipe,
        matched_palette_keywords=matched_palette,
        recipe_scores=recipe_scores,
        palette_scores=palette_scores,
        notes=tuple(notes),
    )
