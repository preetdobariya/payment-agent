"""End-to-end agent flow tests with mocked HTTP."""

from agent import Agent
from state.slots import Phase


def test_happy_path(agent, mock_client):
    mock_client["register_lookup"]("ACC1001")
    mock_client["register_payment"](success=True, txn="txn_abc123")

    r1 = agent.next("Hi")
    assert "account ID" in r1["message"]

    r2 = agent.next("ACC1001")
    assert "name" in r2["message"].lower()

    r3 = agent.next("Nithin Jain")
    assert any(
        k in r3["message"].lower()
        for k in ("birth", "verification", "postal", "detail")
    )

    r4 = agent.next("1990-05-14")
    assert "verified" in r4["message"].lower() or "balance" in r4["message"].lower()
    assert agent._state.verified

    r5 = agent.next("500")
    assert "paying" in r5["message"].lower() or "500" in r5["message"]

    agent.next("yes")
    assert agent._state.amount_confirmed

    agent.next("4532015112830366")
    agent.next("cvv 123")
    final = agent.next("12/2027")

    assert agent._state.phase == Phase.CLOSED
    assert agent._state.transaction_id == "txn_abc123"
    assert "transaction" in final["message"].lower() or "successful" in final["message"].lower()


def test_verification_failure_exhausts(agent, mock_client):
    mock_client["register_lookup"]("ACC1001")
    agent.next("Hi")
    agent.next("ACC1001")
    for _ in range(3):
        agent.next("Wrong Name")
    assert agent._state.phase == Phase.CLOSED
    assert agent._state.terminal_reason == "verification_exhausted"


def test_account_not_found(agent, mock_client):
    mock_client["register_lookup"]("ACC9999", status=404)
    agent.next("Hi")
    r = agent.next("ACC9999")
    assert "couldn't find" in r["message"].lower() or "find" in r["message"].lower()


def test_zero_balance(agent, mock_client, httpx_mock):
    base = mock_client["base"]
    httpx_mock.add_response(
        method="POST",
        url=f"{base}/api/lookup-account",
        json={
            "account_id": "ACC1003",
            "full_name": "Priya Agarwal",
            "dob": "1992-08-10",
            "aadhaar_last4": "2468",
            "pincode": "400003",
            "balance": 0.0,
        },
        status_code=200,
    )
    agent.next("Hi")
    agent.next("ACC1003")
    agent.next("Priya Agarwal")
    r = agent.next("1992-08-10")
    assert "no outstanding" in r["message"].lower() or "no payment" in r["message"].lower()
    assert agent._state.phase == Phase.CLOSED


def test_payment_insufficient_balance(agent, mock_client):
    mock_client["register_lookup"]("ACC1001")
    agent.next("Hi")
    agent.next("ACC1001")
    agent.next("Nithin Jain")
    agent.next("1990-05-14")
    r = agent.next("99999")
    assert "exceeds" in r["message"].lower() or "balance" in r["message"].lower()


def test_out_of_order_name(agent, mock_client):
    mock_client["register_lookup"]("ACC1001")
    agent.next("Hi")
    agent.next("Nithin Jain")
    r = agent.next("ACC1001")
    assert agent._state.provided_name == "Nithin Jain"
    assert agent._state.account_record is not None


def test_secondary_persists_after_wrong_name(agent, mock_client):
    mock_client["register_lookup"]("ACC1001")
    agent.next("Hi")
    agent.next("ACC1001")
    agent.next("Jain Nithin")
    agent.next("last four of my Aadhaar is 4321")
    assert agent._state.provided_aadhaar_last4 == "4321"
    r = agent.next("Nithin Jain")
    assert agent._state.verified
    assert agent._state.provided_aadhaar_last4 == "4321"
    assert "balance" in r["message"].lower()
