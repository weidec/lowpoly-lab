"""Recipe metadata and shared context types."""

from __future__ import annotations

from dataclasses import dataclass, field
import random
from typing import Any, Callable

from ..mesh import Mesh

DETAIL_INDEX = {"low": 0, "medium": 1, "high": 2}
DETAIL_LABELS = {"low": "低模", "medium": "标准", "high": "精细"}


class RecipeError(ValueError):
    """Raised for invalid recipe arguments."""


@dataclass(frozen=True)
class RecipeContext:
    seed: int
    palette_id: str
    detail: str = "medium"
    size: float = 1.0

    def __post_init__(self) -> None:
        if self.detail not in DETAIL_INDEX:
            raise RecipeError(f"unknown detail level: {self.detail!r}")
        if not (0.5 <= float(self.size) <= 2.0):
            raise RecipeError("size must be between 0.5 and 2.0")

    @property
    def lod(self) -> int:
        return DETAIL_INDEX[self.detail]

    def rng(self, salt: int = 0) -> random.Random:
        return random.Random((int(self.seed) * 104729 + salt * 7919 + 17) & 0xFFFFFFFF)


@dataclass(frozen=True)
class Recipe:
    id: str
    name: str
    name_en: str
    category: str
    description: str
    tags: tuple[str, ...]
    default_palette: str
    example_prompt: str
    collider: str
    build: Callable[[RecipeContext], Mesh]
    keywords: tuple[str, ...] = ()
    accent: str = "#c8f169"
    extra: dict[str, Any] = field(default_factory=dict)

    def public(self) -> dict[str, Any]:
        """Metadata exposed through the HTTP API and manifest."""
        return {
            "id": self.id,
            "name": self.name,
            "name_en": self.name_en,
            "category": self.category,
            "description": self.description,
            "tags": list(self.tags),
            "default_palette": self.default_palette,
            "example_prompt": self.example_prompt,
            "collider": self.collider,
        }


def sides_for(ctx: RecipeContext, low: int, medium: int, high: int) -> int:
    return (low, medium, high)[ctx.lod]


def pick_for_detail(ctx: RecipeContext, low: int, medium: int, high: int) -> int:
    return (low, medium, high)[ctx.lod]
