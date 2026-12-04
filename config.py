"""Настройки подключения к MySQL и общие константы проекта."""

import os

APP_TITLE = "Менеджер рецептов"
APP_VERSION = "1.0"
APP_AUTHOR = "Мошкин Кирилл Борисович"
APP_GROUP = "Вариант 20 — УП.01"

# Параметры можно переопределить переменными окружения.
# Значения по умолчанию рассчитаны на локальный MySQL, установленный вместе с проектом.
DB_CONFIG = {
    "host": os.getenv("RECIPE_DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("RECIPE_DB_PORT", "3306")),
    "user": os.getenv("RECIPE_DB_USER", "recipe_app"),
    "password": os.getenv("RECIPE_DB_PASSWORD", "Recipe_App_2026!"),
    "database": os.getenv("RECIPE_DB_NAME", "recipe_manager"),
    "charset": "utf8mb4",
    "use_unicode": True,
    "autocommit": False,
    "connection_timeout": 5,
}
