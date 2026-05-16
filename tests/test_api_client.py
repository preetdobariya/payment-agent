"""API client tests with httpx mock."""

from api.client import PaymentAPIClient


def test_lookup_success(httpx_mock):
    base = "https://se-payment-verification-api.service.external.usea2.aws.prodigaltech.com"
    httpx_mock.add_response(
        method="POST",
        url=f"{base}/api/lookup-account",
        json={"account_id": "ACC1001", "full_name": "Nithin Jain", "balance": 100.0},
        status_code=200,
    )
    client = PaymentAPIClient()
    result = client.lookup_account("ACC1001")
    client.close()
    assert result.success
    assert result.data["account_id"] == "ACC1001"


def test_lookup_not_found(httpx_mock):
    base = "https://se-payment-verification-api.service.external.usea2.aws.prodigaltech.com"
    httpx_mock.add_response(
        method="POST",
        url=f"{base}/api/lookup-account",
        json={"error_code": "account_not_found", "message": "missing"},
        status_code=404,
    )
    client = PaymentAPIClient()
    result = client.lookup_account("ACC9999")
    client.close()
    assert not result.success
    assert result.error_code == "account_not_found"
