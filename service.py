"""Бизнес-логика: проверяет данные и вызывает репозитории."""

import mysql.connector

from repository import SORT_OPTIONS, CategoryRepository, RecipeRepository
from validators import validate_category, validate_recipe


class ServiceError(Exception):
    """Ошибка при работе с базой данных. Текст показывается пользователю."""


class RecipeService:
    """Единая точка, через которую окно программы работает с данными."""

    def __init__(self):
        self.recipes = RecipeRepository()
        self.categories = CategoryRepository()

    @staticmethod
    def sort_options():
        return list(SORT_OPTIONS)

    def list_recipes(self, search="", category_id=None, product="",
                     sort_label="Название (А-Я)"):
        return self._call(
            self.recipes.list, search, category_id, product, sort_label
        )

    def get_recipe(self, recipe_id):
        recipe = self._call(self.recipes.get, recipe_id)
        if recipe is None:
            raise ServiceError("Рецепт не найден. Возможно, его уже удалили.")
        return recipe

    def save_recipe(self, title, description, category_id, servings,
                    cooking_time, ingredients_text, recipe_id=None):
        recipe = validate_recipe(
            title, description, category_id, servings,
            cooking_time, ingredients_text,
        )
        if recipe_id is None:
            return self._call(self.recipes.add, recipe)
        recipe.id = recipe_id
        self._call(self.recipes.update, recipe)
        return recipe_id

    def delete_recipe(self, recipe_id):
        self._call(self.recipes.delete, recipe_id)

    def list_categories(self):
        return self._call(self.categories.list_all)

    def save_category(self, name, description, category_id=None):
        category = validate_category(name, description)
        category.id = category_id
        try:
            if category_id is None:
                self.categories.add(category)
            else:
                self.categories.update(category)
        except mysql.connector.IntegrityError as error:
            raise ServiceError(
                "Категория с таким названием уже есть."
            ) from error
        except mysql.connector.Error as error:
            raise ServiceError(f"Ошибка базы данных: {error}") from error

    def delete_category(self, category_id):
        self._call(self.categories.delete, category_id)

    @staticmethod
    def _call(function, *args):
        """Вызывает функцию репозитория и переводит ошибки MySQL."""
        try:
            return function(*args)
        except mysql.connector.Error as error:
            raise ServiceError(f"Ошибка базы данных: {error}") from error
