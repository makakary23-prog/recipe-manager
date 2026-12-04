"""Быстрая проверка бизнес-логики и MySQL без запуска графического интерфейса."""

from __future__ import annotations

from config import DB_CONFIG
from db import Database
from repository import CategoryRepository, IngredientRepository, RecipeRepository
from service import RecipeService


def main() -> None:
    database = Database(DB_CONFIG)
    service = RecipeService(
        RecipeRepository(database),
        CategoryRepository(database),
        IngredientRepository(database),
    )

    recipes = service.list_recipes()
    print(f"Всего рецептов: {len(recipes)}")
    assert recipes, "В базе должны быть демонстрационные рецепты"

    first = service.get_recipe(int(recipes[0]["id"]))
    print(f"Первый рецепт: {first.title}")
    print(f"Категория: {first.category_name}")
    print(f"Ингредиентов: {len(first.ingredients)}")
    assert first.ingredients, "У рецепта должен быть состав"

    search = service.list_recipes(search="суп")
    print(f"Поиск «суп»: {len(search)}")

    ingredients = service.list_ingredients()
    ingredient = ingredients[0]
    filtered = service.list_recipes(ingredient_id=int(ingredient.id))
    print(f"Рецепты с ингредиентом «{ingredient.name}»: {len(filtered)}")

    categories = service.list_categories()
    print(f"Категорий: {len(categories)}")

    print("Проверка успешно завершена.")


if __name__ == "__main__":
    main()
