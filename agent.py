"""
Payment Collection AI Agent — implements the required Agent.next() interface.
"""

from __future__ import annotations

import re
from typing import Optional

from api.client import PaymentAPIClient
from validation.amounts import parse_amount_confirmation
from extraction.llm_extractor import extract_slots_llm
from extraction.merge import merge_extracted_slots
from responses import templates
from state.slots import (
    MAX_PAYMENT_ATTEMPTS,
    MAX_VERIFICATION_ATTEMPTS,
    ConversationState,
    Phase,
)
from validation.amounts import validate_amount
from validation.cards import (
    luhn_check,
    validate_card_details,
    validate_cvv,
    validate_expiry_date,
)
from verification.engine import verify_identity


class Agent:
    """Conversational payment collection agent with internal state."""

    def __init__(self, api_client: Optional[PaymentAPIClient] = None):
        self._state = ConversationState()
        self._api = api_client or PaymentAPIClient()
        self._owns_api = api_client is None

    def _generate_context(self) -> str:
        s = self._state
        ctx = []
        if s.account_record:
            balance = float(s.account_record.get("balance", 0.0))
            ctx.append(f"Balance: ₹{balance:,.2f}")
        if s.phase == Phase.COLLECT_CARD:
            ctx.append(f"Missing card fields: {', '.join(s.missing_card_fields())}")
        if s.phase == Phase.COLLECT_VERIFICATION:
            if not s.provided_name:
                ctx.append("Waiting for: full name")
            else:
                ctx.append("Waiting for: secondary verification factor (dob, aadhaar last 4, or pincode)")
        return " | ".join(ctx) if ctx else "No specific context"

    def next(self, user_input: str) -> dict:
        """
        Process one turn of the conversation.
        """
        if self._state.phase == Phase.CLOSED:
            return {"message": templates.recap_closed()}

        context_str = self._generate_context()
        extracted, llm_message = extract_slots_llm(user_input, self._state.phase.name, context_str)
        merge_extracted_slots(self._state, extracted)

        override, det_message = self._advance(user_input)
        
        if override or not llm_message:
            message = det_message
        else:
            message = llm_message

        return {"message": message}

    def _advance(self, user_input: str) -> tuple[bool, str]:
        s = self._state

        if s.phase == Phase.GREETING:
            s.greeted = True
            s.phase = Phase.COLLECT_ACCOUNT_ID
            if s.account_id:
                return self._handle_account_id()
            return True, templates.greeting()

        if s.phase == Phase.COLLECT_ACCOUNT_ID:
            return self._handle_account_id()

        if s.phase == Phase.COLLECT_VERIFICATION:
            return self._handle_verification()

        if s.phase == Phase.COLLECT_AMOUNT:
            return self._handle_amount(user_input)

        if s.phase == Phase.COLLECT_CARD:
            return self._handle_card()

        return True, templates.recap_closed()

    def _handle_account_id(self) -> tuple[bool, str]:
        s = self._state
        if not s.account_id:
            return False, templates.ask_account_id()

        result = self._api.lookup_account(s.account_id)
        if not result.success:
            s.lookup_failed = True
            s.account_id = None
            if result.error_code == "network_error":
                return True, templates.api_network_error()
            return True, templates.account_not_found()

        s.account_record = result.data
        s.lookup_failed = False
        s.phase = Phase.COLLECT_VERIFICATION
        return self._handle_verification()

    def _handle_verification(self) -> tuple[bool, str]:
        s = self._state
        if s.verified:
            return self._after_verification()

        record = s.account_record or {}
        expected_name = (record.get("full_name") or "").strip()

        if s.invalid_dob_attempt:
            raw = s.invalid_dob_attempt
            s.invalid_dob_attempt = None
            return True, templates.invalid_date_format(raw)

        if s.invalid_aadhaar_attempt:
            s.invalid_aadhaar_attempt = None
            return True, templates.invalid_aadhaar_format()

        if s.invalid_pincode_attempt:
            s.invalid_pincode_attempt = None
            return True, templates.invalid_pincode_format()

        if not s.provided_name:
            return False, templates.ask_full_name()

        # Do not ask for secondary until the name matches exactly (assignment: strict).
        if s.provided_name != expected_name:
            s.provided_name = None
            return self._record_verification_failure(templates.name_mismatch)

        if not s.name_just_verified:
            s.name_just_verified = True
            if not s.has_secondary_factor():
                return True, templates.ask_secondary_factor()

        if not s.has_secondary_factor():
            return False, templates.ask_secondary_factor()

        ok = verify_identity(
            record,
            s.provided_name,
            dob=s.provided_dob,
            aadhaar_last4=s.provided_aadhaar_last4,
            pincode=s.provided_pincode,
        )

        if ok:
            s.verified = True
            return self._after_verification()

        s.provided_dob = None
        s.provided_aadhaar_last4 = None
        s.provided_pincode = None
        return self._record_verification_failure(templates.verification_secondary_mismatch)

    def _after_verification(self) -> tuple[bool, str]:
        s = self._state
        balance = float((s.account_record or {}).get("balance", 0))

        if balance <= 0:
            s.phase = Phase.CLOSED
            s.terminal_reason = "zero_balance"
            return True, templates.zero_balance_message()

        if not s.balance_shown:
            s.balance_shown = True
            s.phase = Phase.COLLECT_AMOUNT
            s.amount_confirmed = False
            return True, templates.balance_message(balance)

        return self._handle_amount("")

    def _handle_amount(self, user_input: str) -> tuple[bool, str]:
        s = self._state
        balance = float((s.account_record or {}).get("balance", 0))

        if s.amount is None:
            # Fallback to deterministic normalization for "pay in full" etc.
            from validation.amounts import normalize_amount
            s.amount = normalize_amount(user_input, balance=balance)

        if s.amount is None:
            return False, templates.ask_amount()

        ok_amt, err_code = validate_amount(s.amount, balance)
        if not ok_amt:
            self._reset_amount()
            return True, templates.invalid_amount_message(err_code or "invalid_amount", balance)

        if not s.amount_confirmed:
            conf = parse_amount_confirmation(user_input)
            if conf is False:
                self._reset_amount()
                return False, templates.ask_amount()
            if conf is True:
                s.amount_confirmed = True
                s.phase = Phase.COLLECT_CARD
                if not s.cardholder_name and s.provided_name:
                    s.cardholder_name = s.provided_name
                _, msg = self._handle_card()
                return True, msg
            return True, templates.confirm_amount(s.amount)

        s.phase = Phase.COLLECT_CARD
        if not s.cardholder_name and s.provided_name:
            s.cardholder_name = s.provided_name
        return self._handle_card()

    def _card_last_four(self) -> Optional[str]:
        raw = self._state.card_number
        if not raw:
            return None
        d = re.sub(r"\D", "", raw)
        return d[-4:] if len(d) >= 4 else None

    def _handle_card(self) -> tuple[bool, str]:
        s = self._state
        balance = float((s.account_record or {}).get("balance", 0))

        eager_failed, msg = self._eager_validate_card()
        if eager_failed:
            return True, msg

        missing = s.missing_card_fields()
        if missing:
            return False, templates.ask_card_summary(
                missing,
                mask_last4=self._card_last_four(),
                has_expiry=s.expiry_month is not None and s.expiry_year is not None,
                has_cvv=bool(s.cvv),
            )

        return self._finalize_card_collection(balance)

    def _eager_validate_card(self) -> tuple[bool, str]:
        s = self._state
        if s.card_number and not luhn_check(s.card_number):
            _, msg = self._payment_retry(
                templates.payment_error_message("invalid_card"),
                clear_card=True,
            )
            return True, msg

        if s.cvv and not validate_cvv(s.cvv, s.card_number):
            s.cvv = None
            return True, templates.payment_error_message("invalid_cvv")

        if s.expiry_month is not None and s.expiry_year is not None:
            if not validate_expiry_date(s.expiry_month, s.expiry_year):
                s.expiry_month = None
                s.expiry_year = None
                return True, templates.payment_error_message("invalid_expiry")

        return False, ""

    def _finalize_card_collection(self, balance: float) -> tuple[bool, str]:
        s = self._state
        assert s.amount is not None
        assert s.card_number and s.cvv
        assert s.expiry_month is not None and s.expiry_year is not None
        assert s.cardholder_name

        ok, error_code = validate_card_details(
            s.card_number,
            s.cvv,
            s.expiry_month,
            s.expiry_year,
        )
        if not ok:
            return self._payment_retry(
                templates.payment_error_message(error_code or "invalid_card"),
                clear_card=True,
            )

        return self._execute_payment(balance)

    def _execute_payment(self, balance: float) -> tuple[bool, str]:
        s = self._state
        result = self._api.process_payment(
            account_id=s.account_id or "",
            amount=s.amount or 0.0,
            cardholder_name=s.cardholder_name or "",
            card_number=s.card_number or "",
            cvv=s.cvv or "",
            expiry_month=s.expiry_month or 0,
            expiry_year=s.expiry_year or 0,
        )

        if result.success and result.transaction_id:
            s.transaction_id = result.transaction_id
            s.phase = Phase.CLOSED
            return True, templates.payment_success(
                result.transaction_id, s.amount or 0.0, s.account_id
            )

        s.payment_attempts += 1
        code = result.error_code or "payment_failed"

        if code in ("invalid_amount", "insufficient_balance"):
            self._reset_amount()
            s.phase = Phase.COLLECT_AMOUNT
            if code == "insufficient_balance":
                return True, templates.invalid_amount_message("insufficient_balance", balance)
            return True, templates.invalid_amount_message("invalid_amount", balance)

        if code in ("invalid_card", "invalid_cvv", "invalid_expiry"):
            return self._payment_retry(
                templates.payment_error_message(code),
                clear_card=True,
            )

        if s.payment_attempts >= MAX_PAYMENT_ATTEMPTS:
            s.phase = Phase.CLOSED
            s.terminal_reason = "payment_exhausted"
            return True, templates.payment_failed_terminal()

        return self._payment_retry(
            templates.payment_error_message(code),
            clear_card=True,
        )

    def _payment_retry(self, message: str, clear_card: bool = False) -> tuple[bool, str]:
        s = self._state
        if clear_card:
            s.card_number = None
            s.cvv = None
            s.expiry_month = None
            s.expiry_year = None
        s.phase = Phase.COLLECT_CARD
        return True, message

    def _record_verification_failure(self, template_func) -> tuple[bool, str]:
        s = self._state
        s.verification_attempts += 1
        attempts_left = MAX_VERIFICATION_ATTEMPTS - s.verification_attempts
        if attempts_left <= 0:
            s.phase = Phase.CLOSED
            s.terminal_reason = "verification_exhausted"
            return True, templates.verification_exhausted()
        return True, template_func(attempts_left)

    def _reset_amount(self) -> None:
        self._state.amount = None
        self._state.amount_confirmed = False

    def __del__(self) -> None:
        if getattr(self, "_owns_api", False) and getattr(self, "_api", None):
            try:
                self._api.close()
            except Exception:
                pass
