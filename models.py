"""Модели предметной области «Менеджер рецептов»."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Category:
    id: int | None
    name: str
    description: str = ""


@dataclass
class Ingredient:
    id: int | None
    name: str
    unit: str = "г"


@dataclass
class RecipeIngredient:
    ingredient_id: int
    name: str
    amount: float
    unit: str = "г"


@dataclass
class Recipe:
    id: int | None
    title: str
    description: str = ""
    category_id: int | None = None
    category_name: str = ""
    servings: int = 1
    cooking_time: int = 0
    ingredients: list[RecipeIngredient] = field(default_factory=list)
