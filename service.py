"""Бизнес-логика и проверка входных данных."""

from __future__ import annotations

from typing import Any, Iterable

import mysql.connector

from models import Category, Ingredient, Recipe, RecipeIngredient
from repository import CategoryRepository, IngredientRepository, RecipeRepository


class ValidationError(ValueError):
    """Ошибка проверки введённых пользователем данных."""


class ServiceError(RuntimeError):
    """Ошибка бизнес-операции, которую можно показать пользователю."""


def normalize_text(value: str | None) -> str:
    return " ".join((value or "").split())


def parse_amount(value: str | float | int) -> float:
    if isinstance(value, (int, float)):
        amount = float(value)
    else:
        text = (value or "").strip().replace(",", ".")
        if not text:
            raise ValidationError("Укажите количество ингредиента.")
        try:
            amount = float(text)
        except ValueError as error:
            raise ValidationError("Количество должно быть числом.") from error
    if amount <= 0:
        raise ValidationError("Количество должно быть больше нуля.")
    if amount > 1_000_000:
        raise ValidationError("Слишком большое количество ингредиента.")
    return round(amount, 2)


def validate_recipe(
    title: str,
    cooking_time: int | str,
    servings: int | str,
    ingredients: Iterable[RecipeIngredient],
) -> tuple[str, int, int, list[RecipeIngredient]]:
    errors: list[str] = []

    clean_title = normalize_text(title)
    if not clean_title:
        errors.append("Название рецепта не может быть пустым.")
    elif len(clean_title) > 200:
        errors.append("Название рецепта не должно быть длиннее 200 символов.")

    try:
        clean_time = int(cooking_time)
    except (TypeError, ValueError):
        clean_time = -1
        errors.append("Время приготовления должно быть целым числом.")
    else:
        if clean_time < 0:
            errors.append("Время приготовления не может быть отрицательным.")
        elif clean_time > 1440:
            errors.append("Время приготовления не должно превышать 1440 минут.")

    try:
        clean_servings = int(servings)
    except (TypeError, ValueError):
        clean_servings = 0
        errors.append("Количество порций должно быть целым числом.")
    else:
        if clean_servings < 1:
            errors.append("Количество порций должно быть не меньше 1.")
        elif clean_servings > 100:
            errors.append("Количество порций не должно превышать 100.")

    clean_ingredients = list(ingredients)
    if not clean_ingredients:
        errors.append("Добавьте хотя бы один ингредиент.")
    seen: set[int] = set()
    for item in clean_ingredients:
        if item.ingredient_id in seen:
            errors.append(f"Ингредиент «{item.name}» добавлен дважды.")
        seen.add(item.ingredient_id)
        if item.amount <= 0:
            errors.append(f"Количество ингредиента «{item.name}» должно быть больше нуля.")

    if errors:
        raise ValidationError("\n".join(errors))
    return clean_title, clean_time, clean_servings, clean_ingredients


def validate_name(value: str, what: str) -> str:
    clean = normalize_text(value)
    if not clean:
        raise ValidationError(f"Название {what} не может быть пустым.")
    if len(clean) > 100:
        raise ValidationError(f"Название {what} не должно быть длиннее 100 символов.")
    return clean


class RecipeService:
    """Единая точка входа для интерфейса: проверки + операции с репозиториями."""

    def __init__(
        self,
        recipes: RecipeRepository,
        categories: CategoryRepository,
        ingredients: IngredientRepository,
    ) -> None:
        self.recipes = recipes
        self.categories = categories
        self.ingredients = ingredients

    # ---------- Рецепты ----------

    def list_recipes(
        self,
        search: str = "",
        category_id: int | None = None,
        ingredient_id: int | None = None,
        sort: str = "title_asc",
    ) -> list[dict[str, Any]]:
        return self.recipes.list(search, category_id, ingredient_id, sort)

    def get_recipe(self, recipe_id: int) -> Recipe:
        recipe = self.recipes.get(recipe_id)
        if recipe is None:
            raise ServiceError("Рецепт не найден. Возможно, он был удалён.")
        return recipe

    def create_recipe(
        self,
        title: str,
        description: str,
        category_id: int | None,
        servings: int | str,
        cooking_time: int | str,
        ingredients: Iterable[RecipeIngredient],
    ) -> int:
        clean_title, clean_time, clean_servings, clean_ingredients = validate_recipe(
            title, cooking_time, servings, ingredients
        )
        try:
            return self.recipes.create(
                clean_title,
                normalize_text_description(description),
                category_id,
                clean_servings,
                clean_time,
                clean_ingredients,
            )
        except mysql.connector.Error as error:
            raise ServiceError(f"Не удалось сохранить рецепт: {error}") from error

    def update_recipe(
        self,
        recipe_id: int,
        title: str,
        description: str,
        category_id: int | None,
        servings: int | str,
        cooking_time: int | str,
        ingredients: Iterable[RecipeIngredient],
    ) -> None:
        clean_title, clean_time, clean_servings, clean_ingredients = validate_recipe(
            title, cooking_time, servings, ingredients
        )
        try:
            self.recipes.update(
                recipe_id,
                clean_title,
                normalize_text_description(description),
                category_id,
                clean_servings,
                clean_time,
                clean_ingredients,
            )
        except mysql.connector.Error as error:
            raise ServiceError(f"Не удалось изменить рецепт: {error}") from error

    def delete_recipe(self, recipe_id: int) -> None:
        try:
            self.recipes.delete(recipe_id)
        except mysql.connector.Error as error:
            raise ServiceError(f"Не удалось удалить рецепт: {error}") from error

    def recipe_count(self) -> int:
        return self.recipes.count()

    # ---------- Категории ----------

    def list_categories(self) -> list[Category]:
        return self.categories.list_all()

    def create_category(self, name: str, description: str = "") -> int:
        clean_name = validate_name(name, "категории")
        clean_description = normalize_text(description)[:255]
        try:
            return self.categories.create(clean_name, clean_description)
        except mysql.connector.IntegrityError as error:
            raise ServiceError("Категория с таким названием уже существует.") from error
        except mysql.connector.Error as error:
            raise ServiceError(f"Не удалось добавить категорию: {error}") from error

    def update_category(
        self, category_id: int, name: str, description: str = ""
    ) -> None:
        clean_name = validate_name(name, "категории")
        clean_description = normalize_text(description)[:255]
        try:
            self.categories.update(category_id, clean_name, clean_description)
        except mysql.connector.IntegrityError as error:
            raise ServiceError("Категория с таким названием уже существует.") from error
        except mysql.connector.Error as error:
            raise ServiceError(f"Не удалось изменить категорию: {error}") from error

    def delete_category(self, category_id: int) -> None:
        try:
            self.categories.delete(category_id)
        except mysql.connector.Error as error:
            raise ServiceError(f"Не удалось удалить категорию: {error}") from error

    # ---------- Ингредиенты ----------

    def list_ingredients(self) -> list[Ingredient]:
        return self.ingredients.list_all()

    def create_ingredient(self, name: str, unit: str = "г") -> int:
        clean_name = validate_name(name, "ингредиента")
        clean_unit = validate_name(unit, "единицы измерения")
        try:
            return self.ingredients.create(clean_name, clean_unit)
        except mysql.connector.IntegrityError as error:
            raise ServiceError("Ингредиент с таким названием уже существует.") from error
        except mysql.connector.Error as error:
            raise ServiceError(f"Не удалось добавить ингредиент: {error}") from error

    def update_ingredient(self, ingredient_id: int, name: str, unit: str) -> None:
        clean_name = validate_name(name, "ингредиента")
        clean_unit = validate_name(unit, "единицы измерения")
        try:
            self.ingredients.update(ingredient_id, clean_name, clean_unit)
        except mysql.connector.IntegrityError as error:
            raise ServiceError("Ингредиент с таким названием уже существует.") from error
        except mysql.connector.Error as error:
            raise ServiceError(f"Не удалось изменить ингредиент: {error}") from error

    def delete_ingredient(self, ingredient_id: int) -> None:
        try:
            self.ingredients.delete(ingredient_id)
        except mysql.connector.IntegrityError as error:
            raise ServiceError(
                "Ингредиент используется в рецептах и не может быть удалён."
            ) from error
        except mysql.connector.Error as error:
            raise ServiceError(f"Не удалось удалить ингредиент: {error}") from error


def normalize_text_description(value: str | None) -> str:
    """Убирает лишние пробелы по краям, но сохраняет абзацы описания."""
    lines = [line.strip() for line in (value or "").replace("\r\n", "\n").split("\n")]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)
