"""Репозитории: весь SQL для работы с сущностями приложения."""

from __future__ import annotations

from typing import Any

from db import Database
from models import Category, Ingredient, Recipe, RecipeIngredient

RECIPE_SORTS = {
    "title_asc": "r.title ASC",
    "title_desc": "r.title DESC",
    "time_asc": "r.cooking_time ASC, r.title ASC",
    "time_desc": "r.cooking_time DESC, r.title ASC",
    "new_first": "r.created_at DESC, r.id DESC",
    "old_first": "r.created_at ASC, r.id ASC",
}


class CategoryRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def list_all(self) -> list[Category]:
        rows = self.database.fetch_all(
            "SELECT id, name, description FROM categories ORDER BY name"
        )
        return [Category(**row) for row in rows]

    def get(self, category_id: int) -> Category | None:
        row = self.database.fetch_one(
            "SELECT id, name, description FROM categories WHERE id = %s",
            (category_id,),
        )
        return Category(**row) if row else None

    def create(self, name: str, description: str = "") -> int:
        last_id, _ = self.database.execute(
            "INSERT INTO categories (name, description) VALUES (%s, %s)",
            (name, description),
        )
        return last_id

    def update(self, category_id: int, name: str, description: str = "") -> None:
        self.database.execute(
            "UPDATE categories SET name = %s, description = %s WHERE id = %s",
            (name, description, category_id),
        )

    def delete(self, category_id: int) -> None:
        self.database.execute("DELETE FROM categories WHERE id = %s", (category_id,))

    def count(self) -> int:
        row = self.database.fetch_one("SELECT COUNT(*) AS total FROM categories")
        return int(row["total"]) if row else 0


class IngredientRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def list_all(self) -> list[Ingredient]:
        rows = self.database.fetch_all(
            "SELECT id, name, unit FROM ingredients ORDER BY name"
        )
        return [Ingredient(**row) for row in rows]

    def get(self, ingredient_id: int) -> Ingredient | None:
        row = self.database.fetch_one(
            "SELECT id, name, unit FROM ingredients WHERE id = %s",
            (ingredient_id,),
        )
        return Ingredient(**row) if row else None

    def create(self, name: str, unit: str = "г") -> int:
        last_id, _ = self.database.execute(
            "INSERT INTO ingredients (name, unit) VALUES (%s, %s)",
            (name, unit),
        )
        return last_id

    def update(self, ingredient_id: int, name: str, unit: str) -> None:
        self.database.execute(
            "UPDATE ingredients SET name = %s, unit = %s WHERE id = %s",
            (name, unit, ingredient_id),
        )

    def delete(self, ingredient_id: int) -> None:
        self.database.execute(
            "DELETE FROM ingredients WHERE id = %s", (ingredient_id,)
        )

    def count(self) -> int:
        row = self.database.fetch_one("SELECT COUNT(*) AS total FROM ingredients")
        return int(row["total"]) if row else 0


class RecipeRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    def list(
        self,
        search: str = "",
        category_id: int | None = None,
        ingredient_id: int | None = None,
        sort: str = "title_asc",
    ) -> list[dict[str, Any]]:
        conditions: list[str] = []
        params: list[Any] = []

        search = search.strip()
        if search:
            conditions.append("(r.title LIKE %s OR r.description LIKE %s)")
            pattern = f"%{search}%"
            params.extend([pattern, pattern])

        if category_id is not None:
            conditions.append("r.category_id = %s")
            params.append(category_id)

        if ingredient_id is not None:
            conditions.append(
                "EXISTS (SELECT 1 FROM recipe_ingredients ri "
                "WHERE ri.recipe_id = r.id AND ri.ingredient_id = %s)"
            )
            params.append(ingredient_id)

        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        order_sql = RECIPE_SORTS.get(sort, RECIPE_SORTS["title_asc"])

        sql = f"""
            SELECT
                r.id,
                r.title,
                r.category_id,
                COALESCE(c.name, 'Без категории') AS category_name,
                r.servings,
                r.cooking_time,
                r.created_at
            FROM recipes r
            LEFT JOIN categories c ON c.id = r.category_id
            {where_sql}
            ORDER BY {order_sql}
        """
        return self.database.fetch_all(sql, params)

    def get(self, recipe_id: int) -> Recipe | None:
        row = self.database.fetch_one(
            """
            SELECT
                r.id, r.title, r.description, r.category_id,
                COALESCE(c.name, 'Без категории') AS category_name,
                r.servings, r.cooking_time
            FROM recipes r
            LEFT JOIN categories c ON c.id = r.category_id
            WHERE r.id = %s
            """,
            (recipe_id,),
        )
        if not row:
            return None

        ingredient_rows = self.database.fetch_all(
            """
            SELECT ri.ingredient_id, i.name, ri.amount, i.unit
            FROM recipe_ingredients ri
            JOIN ingredients i ON i.id = ri.ingredient_id
            WHERE ri.recipe_id = %s
            ORDER BY i.name
            """,
            (recipe_id,),
        )
        ingredients = [
            RecipeIngredient(
                ingredient_id=item["ingredient_id"],
                name=item["name"],
                amount=float(item["amount"]),
                unit=item["unit"],
            )
            for item in ingredient_rows
        ]
        return Recipe(ingredients=ingredients, **row)

    def create(
        self,
        title: str,
        description: str,
        category_id: int | None,
        servings: int,
        cooking_time: int,
        ingredients: list[RecipeIngredient],
    ) -> int:
        with self.database.transaction() as cursor:
            cursor.execute(
                """
                INSERT INTO recipes
                    (title, description, category_id, servings, cooking_time)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (title, description, category_id, servings, cooking_time),
            )
            recipe_id = int(cursor.lastrowid)
            cursor.executemany(
                """
                INSERT INTO recipe_ingredients (recipe_id, ingredient_id, amount)
                VALUES (%s, %s, %s)
                """,
                [
                    (recipe_id, item.ingredient_id, item.amount)
                    for item in ingredients
                ],
            )
        return recipe_id

    def update(
        self,
        recipe_id: int,
        title: str,
        description: str,
        category_id: int | None,
        servings: int,
        cooking_time: int,
        ingredients: list[RecipeIngredient],
    ) -> None:
        with self.database.transaction() as cursor:
            cursor.execute(
                """
                UPDATE recipes
                SET title = %s, description = %s, category_id = %s,
                    servings = %s, cooking_time = %s
                WHERE id = %s
                """,
                (title, description, category_id, servings, cooking_time, recipe_id),
            )
            cursor.execute(
                "DELETE FROM recipe_ingredients WHERE recipe_id = %s",
                (recipe_id,),
            )
            cursor.executemany(
                """
                INSERT INTO recipe_ingredients (recipe_id, ingredient_id, amount)
                VALUES (%s, %s, %s)
                """,
                [
                    (recipe_id, item.ingredient_id, item.amount)
                    for item in ingredients
                ],
            )

    def delete(self, recipe_id: int) -> None:
        self.database.execute("DELETE FROM recipes WHERE id = %s", (recipe_id,))

    def count(self) -> int:
        row = self.database.fetch_one("SELECT COUNT(*) AS total FROM recipes")
        return int(row["total"]) if row else 0
