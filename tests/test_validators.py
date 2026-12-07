"""Автоматические тесты проверки данных. Запуск: python -m pytest"""

import pytest

from validators import (
    ValidationError,
    clean_text,
    parse_amount,
    parse_ingredients,
    validate_recipe,
)


def test_empty_title_is_error():
    with pytest.raises(ValidationError):
        validate_recipe("   ", "", None, 2, 30, "Соль; 1; г")


def test_title_longer_than_200_chars_is_error():
    with pytest.raises(ValidationError):
        validate_recipe("а" * 201, "", None, 2, 30, "Соль; 1; г")


def test_servings_and_time_must_be_numbers_in_range():
    with pytest.raises(ValidationError):
        validate_recipe("Борщ", "", None, "два", 30, "Соль; 1; г")
    with pytest.raises(ValidationError):
        validate_recipe("Борщ", "", None, 2, -5, "Соль; 1; г")


def test_amount_must_be_positive_number():
    assert parse_amount("1,5") == 1.5
    with pytest.raises(ValidationError):
        parse_amount("0")
    with pytest.raises(ValidationError):
        parse_amount("-2")


def test_ingredient_line_needs_name_amount_and_unit():
    with pytest.raises(ValidationError):
        parse_ingredients("Соль; 1")


def test_duplicate_ingredient_is_error():
    with pytest.raises(ValidationError):
        parse_ingredients("Соль; 1; г\nсоль; 2; г")


def test_valid_recipe_is_accepted_and_cleaned():
    recipe = validate_recipe(
        "  Борщ   красный ",
        "Суп",
        1,
        "4",
        "90",
        "Свёкла; 2; шт.\nМорковь; 1; шт.",
    )
    assert recipe.title == "Борщ красный"
    assert recipe.servings == 4
    assert recipe.cooking_time == 90
    assert len(recipe.ingredients) == 2


def test_clean_text_removes_extra_spaces():
    assert clean_text("  Хлеб   белый ", "Название", 50) == "Хлеб белый"
