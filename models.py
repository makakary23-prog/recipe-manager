"""Классы данных: категория, ингредиент и рецепт."""

from dataclasses import dataclass, field


@dataclass
class Category:
    """Категория рецептов."""

    name: str
    description: str = ""
    id: int | None = None


@dataclass
class Ingredient:
    """Один ингредиент в составе рецепта."""

    name: str
    amount: float
    unit: str


@dataclass
class Recipe:
    """Рецепт со списком ингредиентов."""

    title: str
    description: str
    category_id: int | None
    servings: int
    cooking_time: int
    ingredients: list[Ingredient] = field(default_factory=list)
    id: int | None = None
    category_name: str = ""
