"""Date of birth parsing and normalization."""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Optional

from dateutil import parser as date_parser

_MIN_BIRTH_YEAR = 1900


def normalize_dob(text: str) -> Optional[str]:
    """Parse flexible DOB text into YYYY-MM-DD or None if invalid."""
    if not text or not text.strip():
        return None
    cleaned = text.strip()
    if re.search(r"\bacc\s*\d+\b", cleaned, re.I):
        return None
    # Already ISO
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", cleaned):
        return _validate_iso(cleaned)
    # DD-MM-YYYY or DD/MM/YYYY
    m = re.search(r"\b(\d{1,2})[-/](\d{1,2})[-/](\d{2,4})\b", cleaned)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if y < 100:
            y += 1900 if y >= 30 else 2000
        try:
            iso = date(y, mo, d).isoformat()
            return iso if _plausible_birth_iso(iso) else None
        except ValueError:
            pass
    if not _looks_like_date_context(cleaned):
        return None
    try:
        parsed = date_parser.parse(cleaned, dayfirst=True, fuzzy=True)
        iso = parsed.date().isoformat()
        return iso if _plausible_birth_iso(iso) else None
    except (ValueError, OverflowError, TypeError):
        return None


def validate_dob_string(dob: str) -> bool:
    """Return True if dob is a valid calendar date in YYYY-MM-DD form."""
    return normalize_dob(dob) == dob if dob else False


def _validate_iso(iso: str) -> Optional[str]:
    try:
        datetime.strptime(iso, "%Y-%m-%d")
        return iso if _plausible_birth_iso(iso) else None
    except ValueError:
        return None


def _plausible_birth_iso(iso: str) -> bool:
    try:
        year = int(iso[:4])
    except ValueError:
        return False
    max_year = date.today().year
    return _MIN_BIRTH_YEAR <= year <= max_year


def _looks_like_date_context(text: str) -> bool:
    lower = text.lower()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text.strip()):
        return True
    if re.search(r"\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b", text):
        return True
    return any(
        k in lower
        for k in (
            "dob",
            "born",
            "birth",
            "birthday",
            "january",
            "february",
            "march",
            "april",
            "may",
            "june",
            "july",
            "august",
            "september",
            "october",
            "november",
            "december",
        )
    )
