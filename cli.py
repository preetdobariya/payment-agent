#!/usr/bin/env python3
"""Interactive CLI for the payment collection agent."""

from dotenv import load_dotenv
load_dotenv()

from agent import Agent


def main() -> None:
    agent = Agent()
    print("Payment Collection Agent (type 'quit' to exit)\n")
    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break
        if user_input.lower() in ("quit", "exit", "q"):
            print("Goodbye.")
            break
        if not user_input:
            continue
        response = agent.next(user_input)
        print(f"Agent: {response['message']}\n")
        if agent._state.phase.value == "closed":
            break


if __name__ == "__main__":
    main()
