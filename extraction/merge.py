"""Merge extracted slots into conversation state."""

from __future__ import annotations

from typing import Any, FrozenSet

from state.slots import ConversationState, Phase
from validation.dates import normalize_dob

# Slots allowed per phase (out-of-order: name early, account_id early)
_PHASE_SLOTS: dict[Phase, FrozenSet[str]] = {
    Phase.GREETING: frozenset({"account_id", "full_name"}),
    Phase.COLLECT_ACCOUNT_ID: frozenset({"account_id", "full_name"}),
    Phase.COLLECT_VERIFICATION: frozenset(
        {"account_id", "full_name", "dob", "aadhaar_last4", "pincode"}
    ),
    Phase.COLLECT_AMOUNT: frozenset({"amount"}),
    Phase.COLLECT_CARD: frozenset(
        {
            "card_number",
            "cvv",
            "expiry_month",
            "expiry_year",
            "cardholder_name",
        }
    ),
    Phase.CLOSED: frozenset(),
}


def _extract_digits(value: Any) -> str:
    return "".join(c for c in str(value) if c.isdigit())


def merge_extracted_slots(state: ConversationState, extracted: dict[str, Any]) -> None:
    """Update conversation state slots from extracted dictionary (out-of-order safe)."""
    merged = _filter_by_phase(extracted, state.phase)

    if merged.get("account_id") and not state.account_id:
        acc = str(merged["account_id"]).upper().replace(" ", "")
        if acc.isdigit():
            acc = f"ACC{acc}"
        state.account_id = acc

    if merged.get("full_name"):
        state.provided_name = str(merged["full_name"]).strip()

    if merged.get("dob"):
        normalized = normalize_dob(str(merged["dob"]))
        if normalized:
            state.provided_dob = normalized
        else:
            state.invalid_dob_attempt = str(merged["dob"])

    if merged.get("aadhaar_last4"):
        digits = _extract_digits(merged["aadhaar_last4"])
        if len(digits) == 4:
            state.provided_aadhaar_last4 = digits
        else:
            state.invalid_aadhaar_attempt = str(merged["aadhaar_last4"])

    if merged.get("pincode"):
        digits = _extract_digits(merged["pincode"])
        if len(digits) == 6:
            state.provided_pincode = digits
        else:
            state.invalid_pincode_attempt = str(merged["pincode"])

    if merged.get("amount") is not None and state.phase == Phase.COLLECT_AMOUNT:
        try:
            state.amount = float(merged["amount"])
            state.amount_confirmed = False
        except (TypeError, ValueError):
            pass

    if merged.get("card_number"):
        state.card_number = _extract_digits(merged["card_number"])

    if merged.get("cvv"):
        state.cvv = _extract_digits(merged["cvv"])

    if merged.get("expiry_month") is not None and merged.get("expiry_year") is not None:
        try:
            state.expiry_month = int(merged["expiry_month"])
            year = int(merged["expiry_year"])
            if year < 100:
                year += 2000
            state.expiry_year = year
        except (TypeError, ValueError):
            pass

    if merged.get("cardholder_name"):
        state.cardholder_name = str(merged["cardholder_name"]).strip()


def _filter_by_phase(merged: dict[str, Any], phase: Phase) -> dict[str, Any]:
    allowed = _PHASE_SLOTS.get(phase, frozenset())
    return {k: v for k, v in merged.items() if k in allowed}


