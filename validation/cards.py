"""Card number, CVV, and expiry validation."""

from __future__ import annotations

import re
from datetime import date
from typing import Optional, Tuple


def luhn_check(card_number: str) -> bool:
    digits = [int(d) for d in card_number if d.isdigit()]
    if len(digits) < 13 or len(digits) > 19:
        return False
    checksum = 0
    reverse = digits[::-1]
    for i, d in enumerate(reverse):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0


def validate_cvv(cvv: str, card_number: Optional[str] = None) -> bool:
    cvv_digits = re.sub(r"\D", "", cvv)
    # If we don't have the card number yet, we can't be 100% sure about Amex,
    # but we can at least check if it's 3 or 4 digits.
    if not card_number:
        return len(cvv_digits) in (3, 4)
    
    digits = re.sub(r"\D", "", card_number)
    is_amex = digits.startswith(("34", "37"))
    expected_cvv_len = 4 if is_amex else 3
    return len(cvv_digits) == expected_cvv_len


def validate_expiry_date(expiry_month: int, expiry_year: int) -> bool:
    if not (1 <= expiry_month <= 12):
        return False
    ey = expiry_year + 2000 if expiry_year < 100 else expiry_year
    today = date.today()
    if ey < today.year or (ey == today.year and expiry_month < today.month):
        return False
    return True


def validate_card_details(
    card_number: str,
    cvv: str,
    expiry_month: int,
    expiry_year: int,
) -> Tuple[bool, Optional[str]]:
    """
    Client-side validation before payment API.
    Order: format → Luhn → CVV → calendar expiry → not expired.
    Expired-but-otherwise-valid cards return invalid_expiry (not invalid_card).
    """
    digits = re.sub(r"\D", "", card_number)
    if len(digits) < 13 or len(digits) > 19:
        return False, "invalid_card"
    if "*" in card_number or "x" in card_number.lower():
        return False, "invalid_card"
    if not luhn_check(digits):
        return False, "invalid_card"

    if not validate_cvv(cvv, card_number):
        return False, "invalid_cvv"

    if not validate_expiry_date(expiry_month, expiry_year):
        return False, "invalid_expiry"

    return True, None
