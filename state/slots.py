"""Conversation state and phase tracking."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class Phase(Enum):
    GREETING = "greeting"
    COLLECT_ACCOUNT_ID = "collect_account_id"
    COLLECT_VERIFICATION = "collect_verification"
    COLLECT_AMOUNT = "collect_amount"
    COLLECT_CARD = "collect_card"
    CLOSED = "closed"


MAX_VERIFICATION_ATTEMPTS = 3
MAX_PAYMENT_ATTEMPTS = 2


@dataclass
class ConversationState:
    phase: Phase = Phase.GREETING
    account_id: Optional[str] = None
    account_record: Optional[dict[str, Any]] = None
    provided_name: Optional[str] = None
    provided_dob: Optional[str] = None
    provided_aadhaar_last4: Optional[str] = None
    provided_pincode: Optional[str] = None
    verified: bool = False
    balance_shown: bool = False
    verification_attempts: int = 0
    amount: Optional[float] = None
    amount_confirmed: bool = False
    card_number: Optional[str] = None
    cvv: Optional[str] = None
    expiry_month: Optional[int] = None
    expiry_year: Optional[int] = None
    cardholder_name: Optional[str] = None
    payment_attempts: int = 0
    transaction_id: Optional[str] = None
    last_error: Optional[str] = None
    lookup_failed: bool = False
    terminal_reason: Optional[str] = None
    greeted: bool = False
    name_just_verified: bool = False
    invalid_dob_attempt: Optional[str] = None
    invalid_aadhaar_attempt: Optional[str] = None
    invalid_pincode_attempt: Optional[str] = None

    def has_secondary_factor(self) -> bool:
        return bool(
            self.provided_dob or self.provided_aadhaar_last4 or self.provided_pincode
        )

    def has_verification_inputs(self) -> bool:
        return bool(self.provided_name and self.has_secondary_factor())

    def card_fields_complete(self) -> bool:
        return all(
            [
                self.card_number,
                self.cvv,
                self.expiry_month is not None,
                self.expiry_year is not None,
                self.cardholder_name,
            ]
        )

    def missing_card_fields(self) -> list[str]:
        missing = []
        if not self.cardholder_name:
            missing.append("cardholder_name")
        if not self.card_number:
            missing.append("card_number")
        if self.expiry_month is None or self.expiry_year is None:
            missing.append("expiry")
        if not self.cvv:
            missing.append("cvv")
        return missing
