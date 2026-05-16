"""HTTP client for payment collection APIs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import httpx

DEFAULT_BASE_URL = (
    "https://se-payment-verification-api.service.external.usea2.aws.prodigaltech.com"
)


@dataclass
class LookupResult:
    success: bool
    data: Optional[dict[str, Any]] = None
    error_code: Optional[str] = None
    message: Optional[str] = None


@dataclass
class PaymentResult:
    success: bool
    transaction_id: Optional[str] = None
    error_code: Optional[str] = None
    message: Optional[str] = None


class PaymentAPIClient:
    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        client: Optional[httpx.Client] = None,
    ):
        self.base_url = base_url.rstrip("/")
        self._owns_client = client is None
        self._client = client or httpx.Client(timeout=30.0)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def lookup_account(self, account_id: str) -> LookupResult:
        try:
            resp = self._client.post(
                f"{self.base_url}/api/lookup-account",
                json={"account_id": account_id},
            )
        except httpx.HTTPError as exc:
            return LookupResult(
                success=False,
                error_code="network_error",
                message=str(exc),
            )
        if resp.status_code == 200:
            return LookupResult(success=True, data=resp.json())
        if resp.status_code == 404:
            body = resp.json()
            return LookupResult(
                success=False,
                error_code=body.get("error_code", "account_not_found"),
                message=body.get("message"),
            )
        return LookupResult(
            success=False,
            error_code="unexpected_error",
            message=resp.text,
        )

    def process_payment(
        self,
        account_id: str,
        amount: float,
        cardholder_name: str,
        card_number: str,
        cvv: str,
        expiry_month: int,
        expiry_year: int,
    ) -> PaymentResult:
        payload = {
            "account_id": account_id,
            "amount": round(float(amount), 2),
            "payment_method": {
                "type": "card",
                "card": {
                    "cardholder_name": cardholder_name,
                    "card_number": card_number,
                    "cvv": cvv,
                    "expiry_month": expiry_month,
                    "expiry_year": expiry_year,
                },
            },
        }
        try:
            resp = self._client.post(
                f"{self.base_url}/api/process-payment",
                json=payload,
            )
        except httpx.HTTPError as exc:
            return PaymentResult(
                success=False,
                error_code="network_error",
                message=str(exc),
            )
        body = resp.json()
        if resp.status_code == 200 and body.get("success"):
            return PaymentResult(
                success=True,
                transaction_id=body.get("transaction_id"),
            )
        return PaymentResult(
            success=False,
            error_code=body.get("error_code", "payment_failed"),
            message=body.get("message"),
        )
