#!/usr/bin/env python3
"""Quick sanity check without pytest."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import Agent
from extraction.deterministic import extract_slots_deterministic
from verification.engine import verify_identity


def main() -> None:
    slots = extract_slots_deterministic("yeah my account number is ACC1001 I think")
    assert slots["account_id"] == "ACC1001", slots

    account = {
        "full_name": "Nithin Jain",
        "dob": "1990-05-14",
        "aadhaar_last4": "4321",
        "pincode": "400001",
    }
    assert verify_identity(account, "Nithin Jain", dob="1990-05-14")

    agent = Agent()
    r = agent.next("Hi")
    assert "message" in r
    print("quick_check: OK")


if __name__ == "__main__":
    main()
