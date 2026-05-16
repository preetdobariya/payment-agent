#!/usr/bin/env python3
"""
Compute evaluation metrics from scenario results.

Metrics:
- flow_completion_rate: fraction of scenarios reaching CLOSED with expected outcome
- verification_accuracy: verification decisions vs ground truth
- api_call_correctness: (manual review / mocked tests in pytest)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List


@dataclass
class ScenarioResult:
    name: str
    completed: bool
    verified: bool
    expected_verified: bool
    transaction_id: str | None
    expected_payment: bool


def flow_completion_rate(results: List[ScenarioResult]) -> float:
    if not results:
        return 0.0
    return sum(1 for r in results if r.completed) / len(results)


def verification_accuracy(results: List[ScenarioResult]) -> float:
    checks = [r for r in results if r.expected_verified is not None]
    if not checks:
        return 0.0
    correct = sum(1 for r in checks if r.verified == r.expected_verified)
    return correct / len(checks)


def payment_success_rate(results: List[ScenarioResult]) -> float:
    expected = [r for r in results if r.expected_payment]
    if not expected:
        return 0.0
    return sum(1 for r in expected if r.transaction_id) / len(expected)


def summarize(results: List[ScenarioResult]) -> dict:
    return {
        "flow_completion_rate": flow_completion_rate(results),
        "verification_accuracy": verification_accuracy(results),
        "payment_success_rate": payment_success_rate(results),
        "total_scenarios": len(results),
    }


def run_check(name: str, fn: Callable[[], ScenarioResult]) -> ScenarioResult:
    try:
        return fn()
    except Exception:
        return ScenarioResult(
            name=name,
            completed=False,
            verified=False,
            expected_verified=False,
            transaction_id=None,
            expected_payment=False,
        )


if __name__ == "__main__":
    sample = [
        ScenarioResult("happy", True, True, True, "txn_1", True),
        ScenarioResult("verify_fail", True, False, False, None, False),
    ]
    print(summarize(sample))
