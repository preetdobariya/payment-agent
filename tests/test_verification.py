"""Verification engine unit tests."""

from verification.engine import verify_identity

ACCOUNT = {
    "full_name": "Nithin Jain",
    "dob": "1990-05-14",
    "aadhaar_last4": "4321",
    "pincode": "400001",
}


def test_verify_success_dob():
    assert verify_identity(ACCOUNT, "Nithin Jain", dob="1990-05-14")


def test_verify_success_aadhaar():
    assert verify_identity(ACCOUNT, "Nithin Jain", aadhaar_last4="4321")


def test_verify_success_pincode():
    assert verify_identity(ACCOUNT, "Nithin Jain", pincode="400001")


def test_verify_fails_wrong_name():
    assert not verify_identity(ACCOUNT, "nithin jain", dob="1990-05-14")


def test_verify_fails_name_only():
    assert not verify_identity(ACCOUNT, "Nithin Jain")


def test_verify_fails_wrong_secondary():
    assert not verify_identity(ACCOUNT, "Nithin Jain", dob="1990-05-15")


def test_leap_year_account():
    account = {
        "full_name": "Rahul Mehta",
        "dob": "1988-02-29",
        "aadhaar_last4": "1357",
        "pincode": "400004",
    }
    assert verify_identity(account, "Rahul Mehta", dob="1988-02-29")


def test_leap_year_adjacent_date_fails():
    account = {
        "full_name": "Rahul Mehta",
        "dob": "1988-02-29",
        "aadhaar_last4": "1357",
        "pincode": "400004",
    }
    assert not verify_identity(account, "Rahul Mehta", dob="1988-02-28")
