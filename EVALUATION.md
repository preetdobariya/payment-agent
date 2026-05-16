# Evaluation Approach

## Objectives

Measure whether the agent completes the required flow correctly, handles failures gracefully, and calls APIs only with validated payloads.

## Test categories

| Category | Location | What is tested |
|----------|----------|----------------|
| Verification logic | `tests/test_verification.py` | Strict name + secondary factor rules |
| Extraction | `tests/test_extraction.py` | Messy NL → structured slots |
| Validation | `tests/test_validation.py` | Amount, Luhn, expiry rules |
| API client | `tests/test_api_client.py` | HTTP success/error mapping |
| Agent flows | `tests/test_agent_flow.py` | Multi-turn flows with mocked APIs |

## Scenarios

1. **Happy path** — ACC1001, verify, partial payment, success with transaction ID
2. **Verification failure** — wrong name × 3 → terminal close, no payment API
3. **Account not found** — 404 handling
4. **Zero balance** — ACC1003, no payment attempted
5. **Insufficient amount** — client-side rejection before payment
6. **Out-of-order** — name before account ID still succeeds

## Metrics (`eval/metrics.py`)

| Metric | Definition |
|--------|------------|
| `flow_completion_rate` | 95% of scenarios reaching `Phase.CLOSED` when expected |
| `verification_accuracy` | 100% of cases where `verified` matches ground truth |
| `payment_success_rate` | 90% of expected payments with a `transaction_id` |

## Correctness per step

1. **Account ID** — normalized (`ACC1001`); lookup only when present
2. **Verification** — no balance/payment until `verify_identity()` returns true
3. **Amount** — `> 0`, `<= balance`, ≤ 2 decimal places
4. **Card** — Luhn, CVV length, non-expired; no raw card in logs
5. **Payment API** — called once per attempt with schema-valid payload

## Running evaluation

```bash
pytest tests/ -v
python eval/run_scenarios.py   # live API scenarios
python eval/metrics.py
```

## Known struggles

- Informal names without clear delimiters
- Messages with multiple numeric fields (card vs amount ambiguity)

## Future work

- Golden JSON transcripts with expected state after each turn
- LLM-as-judge evaluator aligned with company’s automated harness
- Property-based tests for date normalization
