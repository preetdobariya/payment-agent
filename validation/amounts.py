"""Payment amount parsing and validation."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Optional, Tuple

_WORD_NUMBERS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
    "hundred": 100,
    "thousand": 1000,
    "lakh": 100000,
    "lac": 100000,
}


def normalize_amount(
    text: str, balance: Optional[float] = None
) -> Optional[float]:
    """Extract payment amount from natural language."""
    if not text:
        return None
    lower = text.lower()
    if re.search(r"\bacc\s*\d+\b", lower, re.I) and not re.search(
        r"(pay|rupee|rs|inr|₹|amount|thousand|hundred)", lower
    ):
        return None
    if any(
        phrase in lower
        for phrase in (
            "full amount",
            "full balance",
            "entire balance",
            "clear the full",
            "pay everything",
            "whole amount",
            "complete balance",
        )
    ):
        return balance
    # Numeric with optional currency symbols
    m = re.search(r"(?:₹|rs\.?|inr)?\s*(\d+(?:[.,]\d{1,2})?)", lower, re.I)
    if m:
        raw = m.group(1).replace(",", "")
        try:
            return float(Decimal(raw).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        except InvalidOperation:
            pass
    # Word amounts e.g. "a thousand rupees"
    amount = _parse_word_amount(lower)
    if amount is not None:
        return float(amount)
    return None


def _parse_word_amount(text: str) -> Optional[Decimal]:
    if "thousand" in text:
        m = re.search(r"(\d+)\s*thousand", text)
        if m:
            return Decimal(m.group(1)) * 1000
        if re.search(r"\ba\s+thousand\b", text):
            return Decimal(1000)
    tokens = re.findall(r"[a-z]+", text)
    total = 0
    current = 0
    found = False
    for tok in tokens:
        if tok not in _WORD_NUMBERS:
            continue
        found = True
        val = _WORD_NUMBERS[tok]
        if val == 100:
            current = max(current, 1) * 100
        elif val == 1000:
            current = max(current, 1) * 1000
        elif val >= 100000:
            current = max(current, 1) * val
        else:
            current += val
    if found:
        total += current
        return Decimal(total)
    return None


def validate_amount(amount: float, balance: float) -> Tuple[bool, Optional[str]]:
    """Validate amount before API call. Returns (ok, error_code)."""
    try:
        d = Decimal(str(amount)).quantize(Decimal("0.01"))
    except InvalidOperation:
        return False, "invalid_amount"
    if d <= 0:
        return False, "invalid_amount"
    if d.as_tuple().exponent < -2:
        return False, "invalid_amount"
    if float(d) > balance:
        return False, "insufficient_balance"
    return True, None


def parse_amount_confirmation(text: str):
    if not text or not text.strip(): return None
    t = text.strip().lower()
    import re
    if re.search(r"\b(no|nope|wrong|change|different|cancel)\b", t): return False
    if re.search(r"\b(yes|yeah|yep|correct|right|ok|okay|confirm|sure)\b", t): return True
    if t in ("y", "n"): return True if t == "y" else False
    return None
