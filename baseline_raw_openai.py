"""Prompt-only OpenAI JSON baseline for the BAML diligence project."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

from intake_schema import BillingEmailIntake, intake_json_schema, validate_intake


@dataclass
class RawParseResult:
    success: bool
    output: dict[str, Any] | None
    raw_text: str | None
    error: str | None


BASELINE_PROMPT = """You parse messy healthcare billing and insurance emails into JSON.

Return ONLY one JSON object with this exact top-level shape:
{schema}

Rules:
- Use only information present in the email.
- Use null for unknown optional scalar fields and [] for unknown lists.
- Do not invent dates, names, IDs, insurers, providers, or dollar amounts.
- Distinguish total billed amount from the patient's current balance.
- confidence must be a number from 0.0 to 1.0.

Email:
{email}
"""


def _extract_json_object(text: str) -> str:
    """Best-effort extraction for raw LLM JSON that may include prose/fences."""

    stripped = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", stripped, re.DOTALL)
    if fenced:
        return fenced.group(1)

    first = stripped.find("{")
    last = stripped.rfind("}")
    if first != -1 and last != -1 and first < last:
        return stripped[first : last + 1]

    return stripped


def parse_billing_email_raw(
    email: str,
    *,
    model: str | None = None,
    use_json_mode: bool = False,
) -> RawParseResult:
    """Call OpenAI directly and validate the returned JSON in Python.

    The default intentionally avoids strict JSON schema mode so this remains a
    prompt-only baseline. Pass use_json_mode=True to test a stronger OpenAI JSON
    mode baseline as a follow-up experiment.
    """

    load_dotenv()
    model = model or os.getenv("RAW_OPENAI_MODEL") or os.getenv("OPENAI_MODEL") or "gpt-5-mini"
    client = OpenAI()
    prompt = BASELINE_PROMPT.format(
        schema=json.dumps(intake_json_schema(), indent=2),
        email=email,
    )

    kwargs: dict[str, Any] = {
        "model": model,
        "input": prompt,
        "max_output_tokens": 1800,
    }
    if use_json_mode:
        kwargs["text"] = {"format": {"type": "json_object"}}

    try:
        response = client.responses.create(**kwargs)
        raw_text = getattr(response, "output_text", None) or str(response)
    except Exception as exc:  # network/API/auth failures belong in the evidence log
        return RawParseResult(False, None, None, f"openai_call_failed: {exc}")

    try:
        parsed = json.loads(_extract_json_object(raw_text))
    except json.JSONDecodeError as exc:
        return RawParseResult(False, None, raw_text, f"invalid_json: {exc}")

    validated, validation_error = validate_intake(parsed)
    if validation_error:
        return RawParseResult(False, parsed, raw_text, f"schema_validation_failed: {validation_error}")

    assert isinstance(validated, BillingEmailIntake)
    return RawParseResult(True, validated.model_dump(mode="json"), raw_text, None)
