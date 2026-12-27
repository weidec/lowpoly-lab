"""Registry of procedural low-poly recipes."""

from __future__ import annotations

from .base import DETAIL_INDEX, DETAIL_LABELS, Recipe, RecipeContext, RecipeError
from . import barrel, chest, crystal_cluster, mushroom, mossy_rock, pine_tree, potion, shield, sword, turret

_MODULES = (
    crystal_cluster,
    pine_tree,
    mossy_rock,
    mushroom,
    sword,
    shield,
    chest,
    barrel,
    potion,
    turret,
)

RECIPES: dict[str, Recipe] = {module.RECIPE.id: module.RECIPE for module in _MODULES}
RECIPE_IDS: tuple[str, ...] = tuple(RECIPES)


def get_recipe(recipe_id: str) -> Recipe:
    try:
        return RECIPES[recipe_id]
    except KeyError as exc:
        raise RecipeError(f"unknown recipe: {recipe_id!r}") from exc


def recipes_public() -> list[dict[str, object]]:
    return [RECIPES[recipe_id].public() for recipe_id in RECIPE_IDS]


__all__ = [
    "DETAIL_INDEX",
    "DETAIL_LABELS",
    "RECIPES",
    "RECIPE_IDS",
    "Recipe",
    "RecipeContext",
    "RecipeError",
    "get_recipe",
    "recipes_public",
]
