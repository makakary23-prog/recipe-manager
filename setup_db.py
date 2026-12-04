"""Создание таблиц и заполнение базы демонстрационными данными.

Запуск:
    py setup_db.py

Скрипт безопасен для повторного запуска: схема создаётся через CREATE TABLE
IF NOT EXISTS, а демонстрационные данные добавляются только в пустую базу.
"""

from __future__ import annotations

from config import DB_CONFIG
from db import Database, apply_schema

CATEGORIES = [
    ("Супы", "Первые блюда"),
    ("Салаты", "Холодные и тёплые салаты"),
    ("Горячее", "Основные блюда"),
    ("Десерты", "Сладкие блюда и выпечка"),
    ("Напитки", "Напитки и коктейли"),
]

INGREDIENTS = [
    ("Вода", "мл"),
    ("Говядина", "г"),
    ("Капуста", "г"),
    ("Картофель", "г"),
    ("Курица", "г"),
    ("Лук", "г"),
    ("Масло растительное", "мл"),
    ("Молоко", "мл"),
    ("Морковь", "г"),
    ("Мука", "г"),
    ("Огурец", "г"),
    ("Перец чёрный", "г"),
    ("Помидор", "г"),
    ("Рис", "г"),
    ("Сахар", "г"),
    ("Сметана", "г"),
    ("Соль", "г"),
    ("Сыр", "г"),
    ("Чеснок", "г"),
    ("Яйцо", "шт"),
]

RECIPES = [
    {
        "title": "Куриный суп с овощами",
        "description": (
            "Лёгкий домашний суп на курином бульоне. Курицу отварить до готовности, "
            "добавить нарезанный картофель, морковь и лук, варить 15–20 минут. "
            "В конце посолить и поперчить."
        ),
        "category": "Супы",
        "servings": 4,
        "cooking_time": 60,
        "ingredients": [
            ("Курица", 500),
            ("Картофель", 400),
            ("Морковь", 150),
            ("Лук", 100),
            ("Вода", 2000),
            ("Соль", 5),
            ("Перец чёрный", 2),
        ],
    },
    {
        "title": "Овощной салат",
        "description": (
            "Свежий летний салат. Помидоры и огурцы нарезать, лук нашинковать, "
            "заправить растительным маслом и посолить."
        ),
        "category": "Салаты",
        "servings": 2,
        "cooking_time": 15,
        "ingredients": [
            ("Помидор", 200),
            ("Огурец", 200),
            ("Лук", 50),
            ("Масло растительное", 30),
            ("Соль", 3),
        ],
    },
    {
        "title": "Картофельная запеканка с сыром",
        "description": (
            "Картофель отварить и размять с молоком. Выложить половину в форму, "
            "добавить слой сыра, накрыть оставшимся картофелем. Запекать 25 минут "
            "при 180 °C."
        ),
        "category": "Горячее",
        "servings": 4,
        "cooking_time": 50,
        "ingredients": [
            ("Картофель", 800),
            ("Сыр", 200),
            ("Молоко", 150),
            ("Сметана", 100),
            ("Яйцо", 2),
            ("Соль", 5),
        ],
    },
    {
        "title": "Домашние блины",
        "description": (
            "Взбить яйца с сахаром и солью, влить молоко, всыпать муку и перемешать "
            "до однородности. Жарить тонкие блины на разогретой сковороде."
        ),
        "category": "Десерты",
        "servings": 4,
        "cooking_time": 30,
        "ingredients": [
            ("Мука", 300),
            ("Молоко", 500),
            ("Яйцо", 3),
            ("Сахар", 30),
            ("Соль", 3),
            ("Масло растительное", 30),
        ],
    },
]


def seed_demo_data(database: Database) -> bool:
    """Добавляет демонстрационные данные, если база ещё пустая."""
    row = database.fetch_one("SELECT COUNT(*) AS total FROM recipes")
    if row and int(row["total"]) > 0:
        print("Демонстрационные данные уже есть — пропускаю заполнение.")
        return False

    with database.transaction() as cursor:
        for name, description in CATEGORIES:
            cursor.execute(
                """
                INSERT INTO categories (name, description)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE name = VALUES(name)
                """,
                (name, description),
            )

        for name, unit in INGREDIENTS:
            cursor.execute(
                """
                INSERT INTO ingredients (name, unit)
                VALUES (%s, %s)
                ON DUPLICATE KEY UPDATE unit = VALUES(unit)
                """,
                (name, unit),
            )

        for recipe in RECIPES:
            cursor.execute(
                """
                INSERT INTO recipes
                    (title, description, category_id, servings, cooking_time)
                VALUES (
                    %s, %s,
                    (SELECT id FROM categories WHERE name = %s),
                    %s, %s
                )
                """,
                (
                    recipe["title"],
                    recipe["description"],
                    recipe["category"],
                    recipe["servings"],
                    recipe["cooking_time"],
                ),
            )
            recipe_id = int(cursor.lastrowid)
            for ingredient_name, amount in recipe["ingredients"]:
                cursor.execute(
                    """
                    INSERT INTO recipe_ingredients
                        (recipe_id, ingredient_id, amount)
                    VALUES (
                        %s,
                        (SELECT id FROM ingredients WHERE name = %s),
                        %s
                    )
                    """,
                    (recipe_id, ingredient_name, amount),
                )

    print(f"Добавлено рецептов: {len(RECIPES)}.")
    return True


def main() -> None:
    database = Database(DB_CONFIG)
    database.check_connection()
    print(f"Подключение к MySQL установлено: {DB_CONFIG['host']}:{DB_CONFIG['port']}")
    print(f"База данных: {DB_CONFIG['database']}")

    apply_schema(database)
    print("Схема базы данных применена.")

    seed_demo_data(database)

    categories = database.fetch_one("SELECT COUNT(*) AS total FROM categories")
    ingredients = database.fetch_one("SELECT COUNT(*) AS total FROM ingredients")
    recipes = database.fetch_one("SELECT COUNT(*) AS total FROM recipes")
    print(
        "Итого: категорий — {c}, ингредиентов — {i}, рецептов — {r}".format(
            c=categories["total"],
            i=ingredients["total"],
            r=recipes["total"],
        )
    )


if __name__ == "__main__":
    main()
