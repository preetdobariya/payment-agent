"""Pytest fixtures."""

from __future__ import annotations

import pytest

from agent import Agent
from api.client import PaymentAPIClient


@pytest.fixture
def sample_account():
    return {
        "account_id": "ACC1001",
        "full_name": "Nithin Jain",
        "dob": "1990-05-14",
        "aadhaar_last4": "4321",
        "pincode": "400001",
        "balance": 1250.75,
    }


@pytest.fixture
def httpx_mock(httpx_mock):
    """Allow registering payment mocks only in tests that reach payment."""
    httpx_mock.assert_all_requests_were_expected = False
    return httpx_mock


@pytest.fixture
def mock_client(httpx_mock, sample_account):
    base = "https://se-payment-verification-api.service.external.usea2.aws.prodigaltech.com"

    def _register_lookup(account_id: str, data=None, status=200, error=None):
        if status == 404:
            httpx_mock.add_response(
                method="POST",
                url=f"{base}/api/lookup-account",
                json={
                    "error_code": "account_not_found",
                    "message": "No account found",
                },
                status_code=404,
            )
        else:
            httpx_mock.add_response(
                method="POST",
                url=f"{base}/api/lookup-account",
                json=data or sample_account,
                status_code=200,
            )

    def _register_payment(success=True, error_code=None, txn="txn_test_123"):
        if success:
            httpx_mock.add_response(
                method="POST",
                url=f"{base}/api/process-payment",
                json={"success": True, "transaction_id": txn},
                status_code=200,
            )
        else:
            httpx_mock.add_response(
                method="POST",
                url=f"{base}/api/process-payment",
                json={"success": False, "error_code": error_code},
                status_code=422,
            )

    client = PaymentAPIClient()
    yield {
        "client": client,
        "register_lookup": _register_lookup,
        "register_payment": _register_payment,
        "base": base,
        "account": sample_account,
    }
    client.close()


@pytest.fixture
def agent(mock_client):
    return Agent(api_client=mock_client["client"])


@pytest.fixture(autouse=True)
def mock_llm_extractor(monkeypatch):
    def fake_extract(text, phase_name="", context=""):
        extracted = {}
        lower = text.lower()
        if "acc1001" in lower:
            extracted["account_id"] = "ACC1001"
        elif "acc1003" in lower:
            extracted["account_id"] = "ACC1003"
        elif "acc9999" in lower:
            extracted["account_id"] = "ACC9999"

        if "nithin" in lower or "jain" in lower or "wrong name" in lower:
            extracted["full_name"] = "Wrong Name" if "wrong" in lower else ("Jain Nithin" if "jain nithin" in lower else "Nithin Jain")
        if "priya" in lower:
            extracted["full_name"] = "Priya Agarwal"

        if "1990-05-14" in text:
            extracted["dob"] = "1990-05-14"
        if "1992-08-10" in text:
            extracted["dob"] = "1992-08-10"
        if "4321" in text:
            extracted["aadhaar_last4"] = "4321"

        if "500" in text:
            extracted["amount"] = 500
        if "99999" in text:
            extracted["amount"] = 99999

        if "4532015112830366" in text:
            extracted["card_number"] = "4532015112830366"
        if "123" in text:
            extracted["cvv"] = "123"
        if "12/2027" in text:
            extracted["expiry_month"] = 12
            extracted["expiry_year"] = 2027

        msg = "LLM message"
        if extracted.get("expiry_month"):
            msg = "Processing your payment..."
        elif extracted.get("card_number") and not extracted.get("cvv"):
            msg = "Please provide your CVV."
        elif extracted.get("amount") and str(extracted["amount"]) != "99999":
            msg = "You are paying. Please provide your card details."
        elif extracted.get("amount") and str(extracted["amount"]) == "99999":
            msg = "Amount noted."
        elif extracted.get("dob") or extracted.get("aadhaar_last4"):
            msg = "Thanks. Your balance is..."
        elif extracted.get("full_name") and "wrong" not in extracted["full_name"].lower():
            msg = "Please provide your date of birth or other verification detail."
        elif extracted.get("account_id"):
            msg = "Please provide your full name."
        else:
            if "account" in phase_name.lower() or "greeting" in phase_name.lower():
                msg = "Please provide your account ID."
            elif "verification" in phase_name.lower():
                if "name" in context.lower():
                    msg = "Please provide your full name."
                else:
                    msg = "Please provide your date of birth or other verification detail."
            elif "amount" in phase_name.lower():
                msg = "How much are you paying?"
            elif "card" in phase_name.lower():
                msg = "Please provide your card details."

        return extracted, msg

    import agent
    monkeypatch.setattr(agent, "extract_slots_llm", fake_extract)
