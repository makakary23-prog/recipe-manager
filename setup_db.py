"""Создаёт таблицы в MySQL и добавляет демонстрационные данные.

Запуск: python setup_db.py
Все старые данные программы будут удалены.
"""

import os

from db import run_script
from models import Category, Ingredient, Recipe
from repository import CategoryRepository, RecipeRepository

SCHEMA_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "sql", "schema.sql"
)

CATEGORIES = [
    Category("Завтраки", "Блюда для утра"),
    Category("Супы", "Первые блюда"),
    Category("Основные блюда", "Горячее на обед и ужин"),
    Category("Десерты", "Сладкое к чаю"),
]

RECIPES = [
    Recipe(
        title="Омлет с сыром",
        description="Быстрый завтрак.\n1. Взбить яйца с молоком.\n"
                    "2. Вылить на сковороду.\n3. Посыпать сыром.",
        category_id=None,
        category_name="Завтраки",
        servings=1,
        cooking_time=10,
        ingredients=[
            Ingredient("Яйцо куриное", 2, "шт."),
            Ingredient("Молоко", 50, "мл"),
            Ingredient("Сыр", 30, "г"),
            Ingredient("Соль", 1, "щепотка"),
        ],
    ),
    Recipe(
        title="Борщ",
        description="Классический борщ.\n1. Сварить бульон.\n"
                    "2. Добавить овощи.\n3. Варить 20 минут.",
        category_id=None,
        category_name="Супы",
        servings=4,
        cooking_time=90,
        ingredients=[
            Ingredient("Говядина", 500, "г"),
            Ingredient("Свёкла", 2, "шт."),
            Ingredient("Капуста", 300, "г"),
            Ingredient("Картофель", 3, "шт."),
            Ingredient("Морковь", 1, "шт."),
            Ingredient("Лук", 1, "шт."),
        ],
    ),
    Recipe(
        title="Паста карбонара",
        description="Паста с беконом и сливочным соусом.\n"
                    "1. Отварить пасту.\n2. Обжарить бекон.\n"
                    "3. Смешать с яйцом и сыром.",
        category_id=None,
        category_name="Основные блюда",
        servings=2,
        cooking_time=25,
        ingredients=[
            Ingredient("Спагетти", 200, "г"),
            Ingredient("Бекон", 100, "г"),
            Ingredient("Яйцо куриное", 2, "шт."),
            Ingredient("Сыр", 50, "г"),
        ],
    ),
    Recipe(
        title="Шоколадный брауни",
        description="Влажный шоколадный пирог.\n1. Растопить шоколад.\n"
                    "2. Смешать с сахаром и яйцами.\n3. Выпекать 25 минут.",
        category_id=None,
        category_name="Десерты",
        servings=6,
        cooking_time=40,
        ingredients=[
            Ingredient("Шоколад тёмный", 100, "г"),
            Ingredient("Сливочное масло", 100, "г"),
            Ingredient("Сахар", 150, "г"),
            Ingredient("Яйцо куриное", 2, "шт."),
            Ingredient("Мука", 80, "г"),
        ],
    ),
]


def main():
    run_script(SCHEMA_PATH)
    print("Таблицы созданы.")

    category_repo = CategoryRepository()
    category_ids = {}
    for category in CATEGORIES:
        category_ids[category.name] = category_repo.add(category)
    print(f"Категорий добавлено: {len(category_ids)}")

    recipe_repo = RecipeRepository()
    for recipe in RECIPES:
        recipe.category_id = category_ids[recipe.category_name]
        recipe_repo.add(recipe)
    print(f"Рецептов добавлено: {len(RECIPES)}")


if __name__ == "__main__":
    main()
