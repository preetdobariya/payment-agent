# Design Document — Payment Collection AI Agent

## Architecture overview

The agent uses a **unified LLM-driven architecture** for understanding and response generation, coupled with a **deterministic validation layer** for strict enforcement.

```
User input + Context
        ↓
LLM Call (One API call)
        ↓
{ "extracted": {...}, "message": "Draft success response" }
        ↓
deterministic validation & state update (Validators, PaymentAPIClient)
        ↓
Pass? → Return LLM draft message
Fail? → Discard draft, return pre-written deterministic error template
```

### Components

| Module | Role |
|--------|------|
| `agent.py` | `Agent.next()` orchestration, phase transitions |
| `state/slots.py` | Persistent slots, retry counters, phase enum |
| `extraction/` | Deterministic parsers + optional OpenAI JSON extractor |
| `verification/engine.py` | Strict name + secondary factor matching |
| `validation/` | DOB normalization, amount/card checks before API |
| `api/client.py` | HTTP client, typed results, error codes |
| `responses/templates.py` | Consistent user-facing copy; no PII leakage |

## Key decisions

### 1. LLM-driven extraction with deterministic validation

**Decision:** LLM handles extraction and drafts the success-path response in a single call. Before the draft is shown to the user, deterministic validators run on all extracted fields. If validation passes, the LLM draft is shown as-is. If validation fails, the draft is discarded and a pre-written error message is shown instead.

**Why:** Natural language inputs like "it's Nithin, Nithin Jain" or "CVV is one two three" are straightforward for an LLM but require increasingly complex regex with high failure rates. Given a structured JSON schema, the LLM reliably handles messy inputs. Deterministic code is reserved for validation only (Luhn check, date arithmetic, amount range). This separation keeps validation strict and testable while making extraction robust.

**Tradeoff accepted:** LLM extraction adds latency (~300–500ms per turn) and requires an API call. For a payment flow where accuracy matters more than speed, this is the right tradeoff. A regex miss on a card CVV causes a failed turn and user frustration — the LLM call is cheaper than that. Furthermore, no second LLM call is needed for validation failures, since validation errors are finite and enumerable, allowing us to fall back to deterministic templates instantly.

### 2. Slot accumulator (out-of-order input)

All turns run through the LLM extractor. Slots fill even when the user volunteers information early. The validation layer still enforces step order deterministically: balance only after verification, payment only after amount + card.

**Out-of-order input handling:** The system reconciles the requirement to handle out-of-order information with the rule against skipping steps by using "Phase Grouping". Information provided early within the same logical phase group (e.g., name and DOB both belong to verification) is stored and used immediately. However, information belonging to a future phase (e.g., card details provided during amount collection) is filtered out and not stored. This ensures the user follows the mandatory sequence while still allowing for a natural, flexible conversation within each step, though it means a user who front-loads card details during amount collection will have to re-enter them once the payment phase is reached.

### 3. Card validation strategy

**Decision:** Each card field is validated immediately upon receipt rather than after all fields are collected. This minimises wasted turns — a user with an invalid card number is told immediately rather than after providing expiry and CVV. The payment API is only called once all three fields pass local validation. 

To further optimize UX, if an eager validation fails for CVV or expiry, only that specific field is cleared. This prevents the user from having to re-type their 16-digit card number for a minor CVV or expiry typo. However, if the card number itself fails the Luhn check, the entire card state is cleared for security and to ensure a fresh start.

### 4. Retry policy

| Stage | Limit | On exhaustion |
|-------|-------|----------------|
| Verification | 3 | Polite close, no payment |
| Payment (user-fixable errors) | 2 | Close with guidance |

The verification attempt counter is shared across both the name check and the secondary factor check. This is a deliberate design to cap total brute-force exposure to sensitive account data, even though it means a user who fails the name check multiple times has fewer attempts remaining for the secondary factor.

### 5. Security and Privacy

- Account record (DOB, Aadhaar, pincode) never included in user messages
- Card numbers not logged; memory-only for session
- Verification failures do not reveal which factor was wrong
- **Leap Year Handling & Format Errors:** DOB validation uses Python's `datetime.date` constructor, which raises `ValueError` for impossible dates like Feb 29 on non-leap years. This correctly rejects invalid dates (like 1986-02-29) while accepting valid leap years. Invalid dates return a format error rather than a verification failure, preserving the user's retry attempts. This logic also applies to incomplete Aadhaar or Pincode formats.
- **Cardholder Name Default:** To reduce user friction during payment collection, the `cardholder_name` automatically defaults to the verified account holder's `full_name`. This is acceptable as the primary user is expected to use their own card.

## Tradeoffs accepted

| Tradeoff | Rationale |
|----------|-----------|
| LLM dependency | Without API key, falls back to deterministic-only parser which covers ~80% of assignment examples but may miss edge cases like spoken digits |
| Case-sensitive names | Assignment requirement; real system would normalize unicode and handle diacritics |
| No persistent session store | Agent instance holds state in memory; production would use Redis or DB |
| Cardholder name defaults to account name | Reduces friction; production system might explicitly collect it |

## Evaluation approach

See `tests/` and `eval/`:

- **Unit tests:** verification rules, date/amount/card parsing, Luhn check
- **Flow tests (mocked HTTP):** happy path, verification exhaustion, zero balance, insufficient amount
- **Metrics:** `eval/metrics.py` — completion rate, verification accuracy, payment success rate

**Correctness definition per step:**

1. Account ID normalized before lookup
2. Lookup only when ID present and valid format
3. Verification only when name + secondary present; strict match
4. Balance shown only after `verified=True`
5. Payment API only when amount valid and card fields complete + client validation passes

## Known limitations / struggles

- Multiple numeric sequences in one message can confuse card vs amount extraction
- Leap-day DOB (ACC1004) relies on `dateutil` / `datetime` validation

## Future improvements

- Structured output schema with pydantic for all extractions
- Field-level card collection FSM with confirmation step
- Golden-transcript regression harness for evaluator personas
- Rate limiting and idempotency keys for payment retries
- Observability (masked spans, turn-level state snapshots for debugging)
