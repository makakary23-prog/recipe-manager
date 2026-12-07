"""Подключение к MySQL и выполнение SQL-запросов."""

import mysql.connector

from config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER


def get_connection():
    """Открывает подключение к базе recipe_manager."""
    return mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        charset="utf8mb4",
    )


def fetch_all(sql, params=()):
    """Выполняет SELECT и возвращает все строки как словари."""
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def execute(sql, params=()):
    """Выполняет INSERT, UPDATE или DELETE и возвращает id новой строки."""
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(sql, params)
        connection.commit()
        return cursor.lastrowid
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


def run_script(path):
    """Выполняет все команды из SQL-файла (они разделены знаком ';')."""
    with open(path, encoding="utf-8") as file:
        text = file.read()
    connection = get_connection()
    cursor = connection.cursor()
    try:
        for statement in text.split(";"):
            if statement.strip():
                cursor.execute(statement)
        connection.commit()
    finally:
        cursor.close()
        connection.close()
