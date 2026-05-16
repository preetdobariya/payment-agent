"""Strict identity verification against account lookup data."""

from __future__ import annotations

from typing import Any, Optional


def verify_identity(
    account_record: dict[str, Any],
    name: str,
    dob: Optional[str] = None,
    aadhaar_last4: Optional[str] = None,
    pincode: Optional[str] = None,
) -> bool:
    """
    User is verified if full name matches exactly (case-sensitive)
    AND at least one secondary factor matches.
    """
    if name != account_record["full_name"]:
        return False
    if dob and dob == account_record["dob"]:
        return True
    if aadhaar_last4 and aadhaar_last4 == account_record["aadhaar_last4"]:
        return True
    if pincode and pincode == account_record["pincode"]:
        return True
    return False
