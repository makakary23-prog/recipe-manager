"""Точка входа: запускает программу «Менеджер рецептов»."""

import sys
import tkinter as tk
from tkinter import messagebox

import mysql.connector

from db import get_connection
from service import RecipeService
from ui import RecipeApp


def check_database():
    """Проверяет подключение к MySQL. Возвращает текст ошибки или None."""
    try:
        get_connection().close()
    except mysql.connector.Error as error:
        return str(error)
    return None


def main():
    problem = check_database()
    if problem:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Нет подключения к MySQL",
            f"{problem}\n\nПроверьте, что служба MySQL84 запущена, "
            "и настройки в файле config.py.",
        )
        root.destroy()
        return 1

    app = RecipeApp(RecipeService())
    app.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
