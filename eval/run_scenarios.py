#!/usr/bin/env python3
"""Run scripted conversation scenarios against the agent."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent import Agent

SCENARIOS = {
    "happy_structured": [
        "Hi",
        "ACC1001",
        "Nithin Jain",
        "1990-05-14",
        "500",
        "yes",
        "4532015112830366",
        "123",
        "12/2027",
        "Nithin Jain",
    ],
    "messy_account": [
        "Hello",
        "yeah my account is ACC 1001",
        "my name is Nithin Jain",
        "born 14 May 1990",
        "pay 500 rupees",
        "yes",
        "card 4532 0151 1283 0366 cvv 123 expires 12/2027 name Nithin Jain",
    ],
}


def run_scenario(name: str, turns: list[str], live_api: bool = False) -> dict:
    agent = Agent()
    transcript = []
    for user_input in turns:
        response = agent.next(user_input)
        transcript.append({"user": user_input, "agent": response["message"]})
        if agent._state.phase.value == "closed":
            break
    return {
        "scenario": name,
        "completed": agent._state.phase.value == "closed",
        "verified": agent._state.verified,
        "transaction_id": agent._state.transaction_id,
        "transcript": transcript,
    }


def main() -> None:
    for name, turns in SCENARIOS.items():
        print(f"\n=== {name} ===")
        result = run_scenario(name, turns, live_api=True)
        for turn in result["transcript"]:
            print(f"User: {turn['user']}")
            print(f"Agent: {turn['agent']}\n")
        print(
            f"Completed={result['completed']} verified={result['verified']} "
            f"txn={result['transaction_id']}"
        )


if __name__ == "__main__":
    main()
