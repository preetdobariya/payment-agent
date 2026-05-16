"""Validation helper tests."""

from validation.amounts import validate_amount
from validation.cards import luhn_check, validate_card_details


def test_luhn_valid_visa():
    assert luhn_check("4532015112830366")


def test_validate_amount_insufficient():
    ok, code = validate_amount(2000, 1250.75)
    assert not ok
    assert code == "insufficient_balance"


def test_invalid_luhn_not_expiry_error():
    ok, code = validate_card_details("4532015112830369", "123", 12, 2030)
    assert not ok
    assert code == "invalid_card"


def test_expired_valid_luhn_is_invalid_expiry():
    ok, code = validate_card_details("4532015112830366", "123", 12, 2002)
    assert not ok
    assert code == "invalid_expiry"
