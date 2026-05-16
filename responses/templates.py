"""User-facing message templates."""

from __future__ import annotations


def greeting() -> str:
    return "Hello! I'm here to help you with your outstanding balance. Please share your account ID to get started."


def ask_account_id() -> str:
    return "Please share your account ID (for example, ACC1001)."


def account_not_found() -> str:
    return (
        "I couldn't find an account with that ID. "
        "Please double-check your account ID and try again."
    )


def api_network_error() -> str:
    return "We're having trouble connecting to our records right now. Please try again in a moment."


def ask_full_name() -> str:
    return "Thank you. To verify your identity, please provide your full name exactly as it appears on your account."


def ask_secondary_factor() -> str:
    return (
        "Thanks. Please provide one verification detail we have on file for you: "
        "your date of birth (any common format), "
        "the last four digits of your ID number on record, "
        "or your postal code."
    )


def name_mismatch(attempts_left: int) -> str:
    suffix = _attempts_remaining_phrase(attempts_left)
    return (
        "I'm sorry — that name doesn't match what we have on file for this account. "
        "Please type your full name exactly as it appears on your account statement."
        + suffix
    )


def verification_secondary_mismatch(attempts_left: int) -> str:
    suffix = _attempts_remaining_phrase(attempts_left)
    return (
        "I'm sorry, that verification detail didn't match our records. "
        "Please try again with another detail we have on file: "
        "your date of birth, the last four digits of your ID on record, or your postal code."
        + suffix
    )


def verification_exhausted() -> str:
    return (
        "We're unable to verify your identity after several tries. "
        "For your security, I can't proceed with payment. "
        "Please contact customer support for assistance. Goodbye."
    )


def invalid_date_format(raw_date: str) -> str:
    return (
        f"{raw_date} is not a valid calendar date. "
        "Please check and try again."
    )


def invalid_aadhaar_format() -> str:
    return "Aadhaar last 4 must be exactly 4 digits. Please re-enter."


def invalid_pincode_format() -> str:
    return "Pincode must be exactly 6 digits. Please re-enter."


def _attempts_remaining_phrase(attempts_left: int) -> str:
    if attempts_left <= 0:
        return ""
    if attempts_left == 1:
        return " You have 1 attempt remaining."
    return f" You have {attempts_left} attempts remaining."


def balance_message(balance: float) -> str:
    return (
        f"Identity verified. Your outstanding balance is ₹{balance:,.2f}. "
        "How much would you like to pay today?"
    )


def zero_balance_message() -> str:
    return (
        "Identity verified. Your account has no outstanding balance right now, "
        "so no payment is needed. Thank you for checking in. Goodbye."
    )


def ask_amount() -> str:
    return (
        "How much would you like to pay? You may pay up to your full balance "
        "or a smaller partial amount."
    )


def confirm_amount(amount: float) -> str:
    return (
        f"You'll be paying ₹{amount:,.2f}. "
        "Reply yes to continue, no to enter a different amount, or type a new amount."
    )


def ask_card_field(field: str) -> str:
    prompts = {
        "cardholder_name": "Please provide the cardholder name as it appears on the card.",
        "card_number": "Please provide your card number.",
        "expiry": "Please provide the card expiry (month and year, e.g. 12/2027 or Dec 2029).",
        "cvv": "Please provide the card CVV.",
    }
    return prompts.get(field, "Please provide your card details.")


def card_collection_progress(
    missing: list[str], mask_last4: str | None, has_expiry: bool, has_cvv: bool
) -> str:
    """Acknowledge what we have; mask PAN."""
    parts = []
    if mask_last4:
        parts.append(f"I have your card ending in ••••{mask_last4}")
    if has_expiry:
        parts.append("expiry noted")
    if has_cvv:
        parts.append("CVV noted")
    head = ""
    if parts:
        head = ", ".join(parts).capitalize() + ". "
    need = ", ".join(m.replace("_", " ") for m in missing)
    return head + f"I still need: {need}. Please send the missing details."


def ask_card_summary(
    missing: list[str],
    mask_last4: str | None = None,
    has_expiry: bool = False,
    has_cvv: bool = False,
) -> str:
    if len(missing) == 1 and not mask_last4 and not has_expiry and not has_cvv:
        return ask_card_field(missing[0])
    return card_collection_progress(missing, mask_last4, has_expiry, has_cvv)


def invalid_amount_message(error_code: str, balance: float) -> str:
    if error_code == "insufficient_balance":
        return (
            f"That amount exceeds your outstanding balance of ₹{balance:,.2f}. "
            "Please enter an amount less than or equal to your balance."
        )
    return "Please enter a valid payment amount (greater than zero, up to two decimal places)."


def payment_error_message(error_code: str) -> str:
    messages = {
        "invalid_card": (
            "The card number doesn't look valid (check the digits). "
            "Please re-enter your card number."
        ),
        "invalid_cvv": (
            "The CVV doesn't look right. "
            "Use 3 digits for most cards, or 4 for Amex."
        ),
        "invalid_expiry": (
            "The expiry date is missing, invalid, or the card appears to be expired. "
            "Please check the month and year and try again."
        ),
        "insufficient_balance": (
            "That amount exceeds your outstanding balance. Please enter a lower amount."
        ),
        "invalid_amount": "Please enter a valid payment amount.",
        "network_error": (
            "We're having a temporary issue processing payments. Please try again shortly."
        ),
    }
    return messages.get(
        error_code,
        "We couldn't complete your payment. Please check your details and try again.",
    )


def payment_success(
    transaction_id: str, amount: float, account_id: str | None
) -> str:
    aid = account_id or "your account"
    return (
        "Payment successful.\n"
        f"• Account: {aid}\n"
        f"• Amount paid: ₹{amount:,.2f}\n"
        f"• Transaction ID: {transaction_id}\n"
        "\n"
        "Thank you. Goodbye."
    )


def payment_failed_terminal() -> str:
    return (
        "We couldn't complete your payment after several attempts. "
        "Please try again later or use a different payment method. Goodbye."
    )


def recap_closed() -> str:
    return "Thank you for using our payment service. Have a great day!"
