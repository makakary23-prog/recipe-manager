"""Автоматизированные тесты проверки входных данных."""

from __future__ import annotations

import pytest

from models import RecipeIngredient
from service import (
    ValidationError,
    normalize_text_description,
    parse_amount,
    validate_name,
    validate_recipe,
)


def ingredient(name: str = "Картофель", amount: float = 500, item_id: int = 1):
    return RecipeIngredient(
        ingredient_id=item_id, name=name, amount=amount, unit="г"
    )


class TestParseAmount:
    def test_accepts_integer(self):
        assert parse_amount("500") == 500

    def test_accepts_comma_as_decimal_separator(self):
        assert parse_amount("1,5") == 1.5

    @pytest.mark.parametrize("value", ["", "   ", "abc"])
    def test_rejects_empty_or_text(self, value):
        with pytest.raises(ValidationError):
            parse_amount(value)

    @pytest.mark.parametrize("value", ["0", "-5"])
    def test_rejects_non_positive(self, value):
        with pytest.raises(ValidationError):
            parse_amount(value)


class TestValidateRecipe:
    def test_normalizes_title_and_returns_values(self):
        title, time, servings, items = validate_recipe(
            "  Куриный   суп  ", "60", "4", [ingredient()]
        )
        assert title == "Куриный суп"
        assert time == 60
        assert servings == 4
        assert items[0].amount == 500

    def test_rejects_empty_title(self):
        with pytest.raises(ValidationError, match="Название"):
            validate_recipe("   ", 10, 2, [ingredient()])

    def test_rejects_negative_time(self):
        with pytest.raises(ValidationError, match="Время"):
            validate_recipe("Суп", -1, 2, [ingredient()])

    def test_rejects_zero_servings(self):
        with pytest.raises(ValidationError, match="порций"):
            validate_recipe("Суп", 10, 0, [ingredient()])

    def test_rejects_recipe_without_ingredients(self):
        with pytest.raises(ValidationError, match="ингредиент"):
            validate_recipe("Суп", 10, 2, [])

    def test_rejects_duplicate_ingredients(self):
        items = [ingredient(), ingredient(item_id=1)]
        with pytest.raises(ValidationError, match="дважды"):
            validate_recipe("Суп", 10, 2, items)

    def test_rejects_non_positive_amount(self):
        items = [ingredient(amount=0)]
        with pytest.raises(ValidationError, match="больше нуля"):
            validate_recipe("Суп", 10, 2, items)


class TestValidateName:
    def test_normalizes_name(self):
        assert validate_name("  Первые   блюда ", "категории") == "Первые блюда"

    def test_rejects_empty_name(self):
        with pytest.raises(ValidationError):
            validate_name("  ", "категории")


def test_normalize_description_keeps_paragraphs():
    text = "\n\n Первый абзац.  \n\nВторой абзац. \n\n"
    assert normalize_text_description(text) == "Первый абзац.\n\nВторой абзац."
