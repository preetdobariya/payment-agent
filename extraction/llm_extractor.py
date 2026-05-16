"""Optional LLM-based slot extraction (Groq or OpenAI)."""

from __future__ import annotations

import json
import os
from typing import Any, Optional, Tuple

_EXTRACTION_SCHEMA = (
    "account_id",
    "full_name",
    "dob",
    "aadhaar_last4",
    "pincode",
    "amount",
    "card_number",
    "cvv",
    "expiry_month",
    "expiry_year",
    "cardholder_name",
)

# Groq model IDs (https://console.groq.com/docs/models)
GROQ_MODEL_DEFAULT = "llama-3.3-70b-versatile"
GROQ_MODEL_FAST = "llama-3.1-8b-instant"

_SYSTEM = """You are a payment collection agent. For each user message:
1. Extract any of these fields if present: account_id, full_name, dob (YYYY-MM-DD), aadhaar_last4, pincode, amount, card_number, cvv, expiry_month, expiry_year, cardholder_name
2. Respond naturally to the user, asking for the next required missing detail based on the current context.

Reply in this JSON format only:
{
  "extracted": { ...fields or null... },
  "message": "your response to the user"
}"""

_USER_TEMPLATE = """Current phase: {phase}
Context: {context}

User message: {text}"""


def llm_configured() -> bool:
    return bool(_groq_api_key() or _openai_api_key())


def extract_slots_llm(text: str, phase_name: str = "", context: str = "") -> Tuple[dict[str, Any], str]:
    """Call Groq (preferred) or OpenAI for structured extraction and response generation."""
    provider = _resolve_provider()
    if not provider:
        return {}, "I am unable to process your request as no LLM provider is configured."
    try:
        raw = _call_chat(provider, _USER_TEMPLATE.format(phase=phase_name, context=context, text=text))
        data = json.loads(raw)
        extracted = data.get("extracted", {})
        if not isinstance(extracted, dict):
            extracted = {}
        message = data.get("message", "")
        return {k: extracted.get(k) for k in _EXTRACTION_SCHEMA if extracted.get(k) is not None}, message
    except Exception:
        return {}, "I encountered an error processing your request."


def _groq_api_key() -> str:
    return os.environ.get("GROQ_API_KEY", "").strip()


def _openai_api_key() -> str:
    return os.environ.get("OPENAI_API_KEY", "").strip()


def _resolve_provider() -> Optional[Tuple[str, str, str]]:
    """Return (api_key, base_url, model) or None."""
    if _groq_api_key():
        model = os.environ.get("GROQ_MODEL", GROQ_MODEL_DEFAULT).strip()
        return (_groq_api_key(), "https://api.groq.com/openai/v1", model)
    if _openai_api_key():
        model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini").strip()
        return (_openai_api_key(), None, model)
    return None


_client_instance = None


def _get_client(provider: Tuple[str, str, str]) -> Any:
    global _client_instance
    if _client_instance is not None:
        return _client_instance

    from openai import OpenAI

    api_key, base_url, _ = provider
    kwargs: dict[str, Any] = {"api_key": api_key}
    if base_url:
        kwargs["base_url"] = base_url

    _client_instance = OpenAI(**kwargs)
    return _client_instance


def _call_chat(provider: Tuple[str, str, str], text: str) -> str:
    _, _, model = provider
    client = _get_client(provider)

    resp = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": text},
        ],
        response_format={"type": "json_object"},
    )
    return resp.choices[0].message.content or "{}"
