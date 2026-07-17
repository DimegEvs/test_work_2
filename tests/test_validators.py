import pytest

from app.utils.validators import validate_phone


def test_validate_phone_valid_with_plus():
    result = validate_phone("+79991234567")
    assert result == "+79991234567"


def test_validate_phone_valid_with_spaces():
    result = validate_phone("+7 999 123 45 67")
    assert result == "+79991234567"


def test_validate_phone_valid_with_dashes():
    result = validate_phone("+7-999-123-45-67")
    assert result == "+79991234567"


def test_validate_phone_valid_without_plus():
    result = validate_phone("89991234567")
    assert result == "89991234567"


def test_validate_phone_too_short():
    with pytest.raises(ValueError):
        validate_phone("12345")


def test_validate_phone_letters():
    with pytest.raises(ValueError):
        validate_phone("+7abc1234567")


def test_validate_phone_empty():
    with pytest.raises(ValueError):
        validate_phone("")
