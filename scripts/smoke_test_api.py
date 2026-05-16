#!/usr/bin/env python3
"""Smoke-test lookup API against sample accounts."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from api.client import PaymentAPIClient

ACCOUNTS = ["ACC1001", "ACC1002", "ACC1003", "ACC1004"]


def main() -> None:
    client = PaymentAPIClient()
    try:
        for acc in ACCOUNTS:
            result = client.lookup_account(acc)
            if result.success:
                data = result.data or {}
                print(
                    f"{acc}: OK balance={data.get('balance')} name={data.get('full_name')}"
                )
            else:
                print(f"{acc}: FAIL {result.error_code}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
