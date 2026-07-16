import re

PHONE_PATTERN = re.compile(r"^\+?[\d\s\-\(\)]{10,20}$")


def validate_phone(phone: str) -> str:
    """
    Валидация и нормализация номера телефона.

    Args:
        phone: Строка с номером телефона.

    Returns:
        Очищенный номер телефона (только цифры и опциональный +).

    Raises:
        ValueError: Если номер имеет невалидный формат.
    """
    if not PHONE_PATTERN.match(phone):
        raise ValueError("Invalid phone number format")

    cleaned = re.sub(r"[\s\-\(\)]", "", phone)
    digits_only = cleaned.lstrip("+")

    if len(digits_only) < 10 or len(digits_only) > 15:
        raise ValueError("Phone number must contain 10-15 digits")

    return cleaned