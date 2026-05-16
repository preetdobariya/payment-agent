# Payment Collection AI Agent

Production-ready conversational agent for end-to-end payment collection, built for the Agent Engineer take-home assignment.

## Features

- Multi-turn context with slot accumulation (handles out-of-order input)
- Hybrid extraction: deterministic parsers + optional OpenAI LLM fallback
- Strict identity verification (exact name + secondary factor)
- Payment API integration with client-side validation
- Retry limits: 3 verification attempts, 2 payment attempts
- Exact `Agent.next(user_input) -> {"message": str}` interface for automated evaluation

## Requirements

- Python 3.10+
- Internet access for payment APIs
- Optional: `GROQ_API_KEY` (recommended) or `OPENAI_API_KEY` for LLM-assisted extraction

## Setup

```bash
cd payment-agent
python -m venv .venv

# Windows
.\.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env   # set GROQ_API_KEY (never commit .env)
```

## Run interactively

**Terminal CLI:**

```bash
python cli.py
```

**Browser UI (simple test frontend):**

```bash
pip install -r requirements-web.txt
streamlit run web_app.py
```

Opens a chat window at `http://localhost:8501` with session state in the sidebar (phase, verified, balance). Use **New conversation** to reset the agent.

## Run tests

```bash
pytest tests/
# or
python scripts/run_tests.py
```

See [EVALUATION.md](EVALUATION.md) for the full evaluation approach.

## API smoke test (live)

```bash
python scripts/smoke_test_api.py
```

## Evaluation scenarios (live API)

```bash
python eval/run_scenarios.py
python eval/metrics.py
```

## Project structure

```
agent.py              # Agent class (evaluation entry point)
api/client.py         # HTTP client for lookup & payment APIs
extraction/           # Deterministic + optional LLM slot extraction
verification/         # Strict identity verification
validation/           # Dates, amounts, card validation
state/slots.py        # Conversation state & phases
responses/templates.py
tests/                # Pytest unit & flow tests
eval/                 # Scenario runner & metrics
DESIGN.md             # Architecture & tradeoffs
SAMPLE_CONVERSATIONS.md
```

## Sample usage (matches assignment interface)

```python
from agent import Agent

agent = Agent()
agent.next("Hi")
# → {"message": "Hello! I'm here to help you with your outstanding balance..."}

agent.next("My account ID is ACC1001")
agent.next("Nithin Jain")
agent.next("DOB is 1990-05-14")
# → {"message": "Identity verified. Your outstanding balance is ₹1,250.75..."}

agent.next("500")
# → {"message": "You'll be paying ₹500.00. Reply yes to continue..."}
# After verification, confirm the amount (`yes` / `no` / new number) before card collection.
```

## Test accounts

| Account ID | Name | DOB | Balance |
|------------|------|-----|---------|
| ACC1001 | Nithin Jain | 1990-05-14 | ₹1,250.75 |
| ACC1002 | Rajarajeswari Balasubramaniam | 1985-11-23 | ₹540.00 |
| ACC1003 | Priya Agarwal | 1992-08-10 | ₹0.00 |
| ACC1004 | Rahul Mehta | 1988-02-29 | ₹3,200.50 |

## Assumptions

- Verification name matching is **case-sensitive** (per assignment).
- Without `GROQ_API_KEY` / `OPENAI_API_KEY`, extraction is parser-only (covers most assignment examples).
- "acc 1001", "ACC 1001", "account id: acc1001" all normalize to ACC1001
- Format errors (invalid dates, wrong-length Aadhaar) do not decrement the verification retry counter
- Retry limit for verification is 3 attempts total across name and secondary factor checks
- The PDF does not specify retry limits for card errors; all card errors are treated as user-fixable with no hard limit
- "Do NOT skip steps even if the user volunteers information early" is interpreted as phase-scoped — fields within the same logical phase group (name + secondary factor) can be provided together

### Groq models (free tier)

| Use case | Model ID | Why |
|----------|----------|-----|
| **Default (use this)** | `llama-3.3-70b-versatile` | Best at messy NL, long names, JSON mode, ~280 tok/s |
| **Fast fallback** | `llama-3.1-8b-instant` | Lower latency; OK for simple slot fills if 70B rate-limits |

Set in `.env`: `GROQ_MODEL=llama-3.3-70b-versatile`
- Card data is held in memory only for the current session and never logged.
- Successful payments do not update server-side balance (per API note).

## License

MIT (for take-home submission purposes).
