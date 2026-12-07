"""Работа с таблицами MySQL: здесь только SQL-запросы."""

import db
from db import get_connection
from models import Category, Ingredient, Recipe

SORT_OPTIONS = {
    "Название (А-Я)": "r.title ASC",
    "Название (Я-А)": "r.title DESC",
    "Быстрые сначала": "r.cooking_time ASC, r.title ASC",
    "Долгие сначала": "r.cooking_time DESC, r.title ASC",
    "Сначала новые": "r.created_at DESC, r.id DESC",
}

INSERT_RECIPE = """
    INSERT INTO recipes
        (title, description, category_id, servings, cooking_time)
    VALUES (%s, %s, %s, %s, %s)
"""

UPDATE_RECIPE = """
    UPDATE recipes
    SET title = %s, description = %s, category_id = %s,
        servings = %s, cooking_time = %s
    WHERE id = %s
"""

INSERT_INGREDIENT = """
    INSERT INTO recipe_ingredients
        (recipe_id, ingredient_name, amount, unit)
    VALUES (%s, %s, %s, %s)
"""


class CategoryRepository:
    """CRUD для таблицы categories."""

    def list_all(self):
        rows = db.fetch_all(
            "SELECT id, name, description FROM categories ORDER BY name"
        )
        return [Category(**row) for row in rows]

    def add(self, category):
        return db.execute(
            "INSERT INTO categories (name, description) VALUES (%s, %s)",
            (category.name, category.description),
        )

    def update(self, category):
        db.execute(
            "UPDATE categories SET name = %s, description = %s WHERE id = %s",
            (category.name, category.description, category.id),
        )

    def delete(self, category_id):
        db.execute("DELETE FROM categories WHERE id = %s", (category_id,))


class RecipeRepository:
    """CRUD и поиск для таблиц recipes и recipe_ingredients."""

    def list(self, search="", category_id=None, product="",
             sort_label="Название (А-Я)"):
        conditions = []
        params = []

        if search.strip():
            conditions.append("(r.title LIKE %s OR r.description LIKE %s)")
            pattern = f"%{search.strip()}%"
            params.extend([pattern, pattern])

        if category_id is not None:
            conditions.append("r.category_id = %s")
            params.append(category_id)

        if product.strip():
            conditions.append(
                """EXISTS (
                    SELECT 1 FROM recipe_ingredients ri
                    WHERE ri.recipe_id = r.id
                      AND ri.ingredient_name LIKE %s
                )"""
            )
            params.append(f"%{product.strip()}%")

        where_sql = ""
        if conditions:
            where_sql = "WHERE " + " AND ".join(conditions)
        order_sql = SORT_OPTIONS[sort_label]

        sql = f"""
            SELECT r.id, r.title, r.servings, r.cooking_time,
                   COALESCE(c.name, 'Без категории') AS category_name
            FROM recipes r
            LEFT JOIN categories c ON c.id = r.category_id
            {where_sql}
            ORDER BY {order_sql}
        """
        return db.fetch_all(sql, tuple(params))

    def get(self, recipe_id):
        rows = db.fetch_all(
            """
            SELECT r.id, r.title, r.description, r.category_id,
                   r.servings, r.cooking_time,
                   COALESCE(c.name, 'Без категории') AS category_name
            FROM recipes r
            LEFT JOIN categories c ON c.id = r.category_id
            WHERE r.id = %s
            """,
            (recipe_id,),
        )
        if not rows:
            return None

        ingredient_rows = db.fetch_all(
            """
            SELECT ingredient_name, amount, unit
            FROM recipe_ingredients
            WHERE recipe_id = %s
            ORDER BY id
            """,
            (recipe_id,),
        )
        ingredients = [
            Ingredient(
                name=item["ingredient_name"],
                amount=float(item["amount"]),
                unit=item["unit"],
            )
            for item in ingredient_rows
        ]
        return Recipe(ingredients=ingredients, **rows[0])

    def add(self, recipe):
        connection = get_connection()
        cursor = connection.cursor()
        try:
            cursor.execute(
                INSERT_RECIPE,
                (recipe.title, recipe.description, recipe.category_id,
                 recipe.servings, recipe.cooking_time),
            )
            recipe_id = cursor.lastrowid
            self._insert_ingredients(cursor, recipe_id, recipe.ingredients)
            connection.commit()
            return recipe_id
        except Exception:
            connection.rollback()
            raise
        finally:
            cursor.close()
            connection.close()

    def update(self, recipe):
        connection = get_connection()
        cursor = connection.cursor()
        try:
            cursor.execute(
                UPDATE_RECIPE,
                (recipe.title, recipe.description, recipe.category_id,
                 recipe.servings, recipe.cooking_time, recipe.id),
            )
            cursor.execute(
                "DELETE FROM recipe_ingredients WHERE recipe_id = %s",
                (recipe.id,),
            )
            self._insert_ingredients(cursor, recipe.id, recipe.ingredients)
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            cursor.close()
            connection.close()

    def delete(self, recipe_id):
        db.execute("DELETE FROM recipes WHERE id = %s", (recipe_id,))

    @staticmethod
    def _insert_ingredients(cursor, recipe_id, ingredients):
        for item in ingredients:
            cursor.execute(
                INSERT_INGREDIENT,
                (recipe_id, item.name, item.amount, item.unit),
            )
