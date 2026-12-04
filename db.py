"""Работа с MySQL: подключение, транзакции, применение схемы."""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Any, Iterable, Iterator

import mysql.connector


class Database:
    """Небольшая обёртка над mysql-connector-python.

    Соединение открывается на одну операцию и закрывается автоматически.
    Для операций, которые должны выполняться атомарно, используется transaction().
    """

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = dict(config)

    def connect(self, with_database: bool = True):
        config = dict(self.config)
        if not with_database:
            config.pop("database", None)
        return mysql.connector.connect(**config)

    def check_connection(self) -> None:
        connection = self.connect()
        try:
            connection.ping(reconnect=False, attempts=1, delay=0)
        finally:
            connection.close()

    @contextmanager
    def cursor(self, dictionary: bool = True) -> Iterator[Any]:
        connection = self.connect()
        cursor = connection.cursor(dictionary=dictionary)
        try:
            yield cursor
        finally:
            cursor.close()
            connection.close()

    @contextmanager
    def transaction(self) -> Iterator[Any]:
        connection = self.connect()
        cursor = connection.cursor(dictionary=True)
        try:
            yield cursor
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            cursor.close()
            connection.close()

    def fetch_all(self, sql: str, params: Iterable[Any] = ()) -> list[dict[str, Any]]:
        with self.cursor() as cursor:
            cursor.execute(sql, tuple(params))
            return list(cursor.fetchall())

    def fetch_one(self, sql: str, params: Iterable[Any] = ()) -> dict[str, Any] | None:
        with self.cursor() as cursor:
            cursor.execute(sql, tuple(params))
            return cursor.fetchone()

    def execute(self, sql: str, params: Iterable[Any] = ()) -> tuple[int, int]:
        connection = self.connect()
        cursor = connection.cursor()
        try:
            cursor.execute(sql, tuple(params))
            connection.commit()
            return cursor.lastrowid, cursor.rowcount
        except Exception:
            connection.rollback()
            raise
        finally:
            cursor.close()
            connection.close()


def read_sql_file(path: str) -> str:
    with open(path, "r", encoding="utf-8") as file:
        return file.read()


def split_statements(sql: str) -> list[str]:
    """Разбивает SQL-файл на отдельные команды по точке с запятой.

    В схеме проекта нет хранимых процедур и триггеров, поэтому простого
    разбиения достаточно.
    """
    statements = []
    for chunk in sql.split(";"):
        cleaned = chunk.strip()
        if cleaned:
            statements.append(cleaned)
    return statements


def apply_schema(database: Database, schema_path: str | None = None) -> None:
    if schema_path is None:
        schema_path = os.path.join(os.path.dirname(__file__), "sql", "schema.sql")
    statements = split_statements(read_sql_file(schema_path))
    with database.transaction() as cursor:
        for statement in statements:
            cursor.execute(statement)
