"""Точка входа приложения «Менеджер рецептов»."""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox

from config import APP_TITLE, DB_CONFIG
from db import Database, apply_schema
from repository import CategoryRepository, IngredientRepository, RecipeRepository
from service import RecipeService
from ui import RecipeApp


def create_service() -> RecipeService:
    database = Database(DB_CONFIG)
    database.check_connection()
    apply_schema(database)
    return RecipeService(
        recipes=RecipeRepository(database),
        categories=CategoryRepository(database),
        ingredients=IngredientRepository(database),
    )


def show_startup_error(error: Exception) -> None:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "Не удалось подключиться к MySQL",
        "Приложение не может подключиться к базе данных.\n\n"
        f"{error}\n\n"
        "Что проверить:\n"
        "1. Сервер MySQL запущен (запустите start-mysql.bat).\n"
        "2. Порт 3306 не занят другим приложением.\n"
        "3. Параметры подключения в config.py совпадают с настройками MySQL.",
    )
    root.destroy()


def main() -> int:
    try:
        service = create_service()
    except Exception as error:
        show_startup_error(error)
        return 1

    app = RecipeApp(service)
    app.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
