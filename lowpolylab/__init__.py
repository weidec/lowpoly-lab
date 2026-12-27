"""LowPoly Lab - local procedural low-poly 3D asset generator."""

from .generator import VERSION, GeneratedAsset, GenerationError, generate_asset
from .pack import generate_seed_pack
from .palettes import PALETTES, PALETTE_IDS
from .prompt import PromptIntent, parse_prompt
from .recipes import RECIPES, RECIPE_IDS, RecipeContext

__version__ = VERSION

__all__ = [
    "PALETTES",
    "PALETTE_IDS",
    "RECIPES",
    "RECIPE_IDS",
    "GeneratedAsset",
    "GenerationError",
    "PromptIntent",
    "RecipeContext",
    "__version__",
    "generate_asset",
    "generate_seed_pack",
    "parse_prompt",
]
