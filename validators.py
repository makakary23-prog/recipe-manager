"""Проверка данных, которые пользователь вводит в программе."""

from models import Category, Ingredient, Recipe

MAX_TITLE = 200
MAX_NAME = 100
MAX_UNIT = 20
MAX_DESCRIPTION = 255


class ValidationError(ValueError):
    """Ошибка ввода. Текст этой ошибки показывается пользователю."""


def clean_text(value, field_name, max_length, required=True):
    """Убирает лишние пробелы и проверяет длину текста."""
    text = " ".join((value or "").split())
    if required and not text:
        raise ValidationError(f"Поле «{field_name}» не должно быть пустым.")
    if len(text) > max_length:
        raise ValidationError(
            f"Поле «{field_name}» не должно быть длиннее "
            f"{max_length} символов."
        )
    return text


def parse_int(value, field_name, minimum, maximum):
    """Превращает текст в целое число и проверяет диапазон."""
    text = "" if value is None else str(value).strip()
    try:
        number = int(text)
    except ValueError as error:
        raise ValidationError(
            f"Поле «{field_name}» должно быть целым числом."
        ) from error
    if not minimum <= number <= maximum:
        raise ValidationError(
            f"Поле «{field_name}» должно быть от {minimum} до {maximum}."
        )
    return number


def parse_amount(value):
    """Превращает текст в количество (число больше нуля)."""
    text = (value or "").strip().replace(",", ".")
    try:
        amount = float(text)
    except ValueError as error:
        raise ValidationError("Количество должно быть числом.") from error
    if not 0 < amount <= 100000:
        raise ValidationError(
            "Количество должно быть больше 0 и не больше 100000."
        )
    return round(amount, 2)


def parse_ingredients(text):
    """Разбирает список ингредиентов.

    Каждая строка: название; количество; единица измерения.
    """
    ingredients = []
    used_names = set()
    lines = (text or "").splitlines()
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split(";")]
        if len(parts) != 3:
            raise ValidationError(
                f"Строка {number}: нужен формат "
                "«название; количество; единица»."
            )
        try:
            name = clean_text(parts[0], "Ингредиент", MAX_NAME)
            amount = parse_amount(parts[1])
            unit = clean_text(parts[2], "Единица измерения", MAX_UNIT)
        except ValidationError as error:
            raise ValidationError(f"Строка {number}: {error}") from error
        if name.lower() in used_names:
            raise ValidationError(f"Ингредиент «{name}» указан дважды.")
        used_names.add(name.lower())
        ingredients.append(Ingredient(name=name, amount=amount, unit=unit))

    if not ingredients:
        raise ValidationError("Добавьте хотя бы один ингредиент.")
    return ingredients


def validate_recipe(title, description, category_id, servings,
                    cooking_time, ingredients_text):
    """Проверяет все поля рецепта и возвращает готовый объект Recipe."""
    return Recipe(
        title=clean_text(title, "Название", MAX_TITLE),
        description=(description or "").strip(),
        category_id=category_id,
        servings=parse_int(servings, "Порции", 1, 100),
        cooking_time=parse_int(
            cooking_time, "Время приготовления (мин)", 0, 1440
        ),
        ingredients=parse_ingredients(ingredients_text),
    )


def validate_category(name, description):
    """Проверяет название и описание категории."""
    return Category(
        name=clean_text(name, "Название категории", MAX_NAME),
        description=clean_text(
            description, "Описание", MAX_DESCRIPTION, required=False
        ),
    )
