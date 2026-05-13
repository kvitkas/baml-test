"""Raw OpenAI JSON baseline over data/test_cases.json.

This deliberately uses a plain prompt asking for JSON instead of BAML. It saves
both the raw model text and the parsed/validated status so failures are visible
in the diligence memo.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Any, get_args

from dotenv import load_dotenv
from openai import OpenAI

from intake_schema import BillingEmailIntake, IntakeUrgency, MessageIntent, validate_intake

TEST_CASES_PATH = Path("data/test_cases.json")
OUTPUT_PATH = Path("results/raw_outputs.json")

TOP_LEVEL_FIELDS = list(BillingEmailIntake.model_fields.keys())
MONEY_FIELDS = ["amount", "currency", "raw_text"]
ALLOWED_MESSAGE_INTENTS = set(get_args(MessageIntent))
ALLOWED_URGENCIES = set(get_args(IntakeUrgency))
TEXT_FIELDS_TO_CHECK = [
    "patient_name",
    "patient_dob",
    "sender_name",
    "insurer_name",
    "provider_name",
    "claim_id",
    "invoice_id",
]


def build_prompt(email: str) -> str:
    fields = "\n".join(f"- {field}" for field in TOP_LEVEL_FIELDS)
    return f"""Parse this messy healthcare billing / insurance email.

Return ONLY a JSON object with exactly these top-level fields:
{fields}

Nested money fields, when present, must be objects with exactly:
- amount: number or null
- currency: string, usually "USD"
- raw_text: string or null

Allowed message_intent enum values:
{sorted(ALLOWED_MESSAGE_INTENTS)}

Allowed urgency enum values:
{sorted(ALLOWED_URGENCIES)}

Rules:
- Use null for unknown optional scalar fields.
- Use [] for unknown list fields.
- Do not invent names, payer, provider, dates, IDs, or amounts.
- If the email contains two separate billing issues, say so in extraction_notes/evidence instead of silently merging them.
- If human review is needed, say so in extraction_notes.
- Do not add extra fields or generic next-action advice.

Email:
{email}
"""


def extract_json(text: str) -> str:
    """Pull a JSON object out of raw model text, including fenced JSON blocks."""

    stripped = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", stripped, re.DOTALL)
    if fenced:
        return fenced.group(1)

    first = stripped.find("{")
    last = stripped.rfind("}")
    if first != -1 and last != -1 and first < last:
        return stripped[first : last + 1]

    return stripped


def normalize(text: Any) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


def value_appears_in_email(value: Any, email: str) -> bool:
    if value in (None, "", [], {}):
        return True
    needle = normalize(value)
    haystack = normalize(email)
    return bool(needle) and needle in haystack


def amount_appears_in_email(amount: Any, email: str) -> bool:
    if amount is None:
        return True
    try:
        number = float(amount)
    except (TypeError, ValueError):
        return False

    # Accept common renderings: 519, 519.00, $519, 1,240.00.
    variants = {
        f"{number:.2f}",
        f"{number:g}",
        f"{number:,.2f}",
        f"{number:,.0f}",
    }
    compact_email = email.replace(",", "")
    variants |= {variant.replace(",", "") for variant in variants}
    return any(variant in email or variant in compact_email for variant in variants)


def vague_next_action_detected(parsed: dict[str, Any]) -> bool:
    """Flag generic advice that is not extraction evidence."""

    extra_action_fields = {"next_action", "next_actions", "recommended_action", "recommendation"}
    if extra_action_fields.intersection(parsed):
        return True

    notes = normalize(parsed.get("extraction_notes", ""))
    vague_phrases = [
        "contact the provider",
        "contact the insurer",
        "follow up",
        "seek assistance",
        "resolve the issue",
    ]
    return any(phrase in notes for phrase in vague_phrases)


def review_language_present(parsed: dict[str, Any]) -> bool:
    blob = " ".join(
        [
            str(parsed.get("extraction_notes", "")),
            " ".join(map(str, parsed.get("evidence", []) or [])),
            " ".join(map(str, parsed.get("missing_information", []) or [])),
        ]
    )
    normalized = normalize(blob)
    return "human review" in normalized or "manual review" in normalized or "person review" in normalized


def analyze_output(parsed: Any, email: str, expected_behavior_notes: str) -> list[str]:
    """Heuristic notes for diligence; not a full semantic evaluator."""

    notes: list[str] = []
    if not isinstance(parsed, dict):
        return ["parsed JSON is not an object"]

    missing_fields = [field for field in TOP_LEVEL_FIELDS if field not in parsed]
    if missing_fields:
        notes.append(f"missing top-level fields: {', '.join(missing_fields)}")

    extra_fields = [field for field in parsed if field not in TOP_LEVEL_FIELDS]
    if extra_fields:
        notes.append(f"extra fields outside BAML schema: {', '.join(extra_fields)}")

    if parsed.get("message_intent") not in ALLOWED_MESSAGE_INTENTS:
        notes.append(f"message_intent violates enum: {parsed.get('message_intent')!r}")

    if parsed.get("urgency") not in ALLOWED_URGENCIES:
        notes.append(f"urgency violates enum: {parsed.get('urgency')!r}")

    for money_field in ["billing_amount", "patient_responsibility"]:
        money = parsed.get(money_field)
        if money is None:
            continue
        if not isinstance(money, dict):
            notes.append(f"{money_field} is not an object")
            continue
        money_missing = [field for field in MONEY_FIELDS if field not in money]
        if money_missing:
            notes.append(f"{money_field} missing fields: {', '.join(money_missing)}")
        money_extra = [field for field in money if field not in MONEY_FIELDS]
        if money_extra:
            notes.append(f"{money_field} has extra fields: {', '.join(money_extra)}")
        if not amount_appears_in_email(money.get("amount"), email):
            notes.append(f"possible invented amount in {money_field}: {money.get('amount')!r}")

    for field in TEXT_FIELDS_TO_CHECK:
        value = parsed.get(field)
        if value and not value_appears_in_email(value, email):
            notes.append(f"possible invented or over-normalized {field}: {value!r}")

    if vague_next_action_detected(parsed):
        notes.append("vague next-action advice detected")

    should_trigger_review = "human review" in expected_behavior_notes.lower()
    if should_trigger_review and not review_language_present(parsed):
        notes.append("expected human-review signal was not explicit in extraction_notes/evidence")

    return notes


def call_openai(email: str, model: str) -> str:
    client = OpenAI()
    response = client.responses.create(
        model=model,
        input=build_prompt(email),
        max_output_tokens=1800,
    )
    return getattr(response, "output_text", None) or str(response)


def run_case(case: dict[str, Any], model: str) -> dict[str, Any]:
    raw_text: str | None = None
    parsed: Any = None
    raw_parsed: Any = None
    parse_succeeded = False
    schema_validation_succeeded = False
    notes: list[str] = []

    try:
        raw_text = call_openai(case["email"], model)
    except Exception as exc:
        notes.append(f"openai call failed: {exc}")
        return {
            "id": case["id"],
            "title": case["title"],
            "email": case["email"],
            "expected_behavior_notes": case.get("expected_behavior_notes", ""),
            "raw_output": raw_text,
            "parsed_json": None,
            "parse_succeeded": False,
            "schema_validation_succeeded": False,
            "notes": notes,
        }

    try:
        raw_parsed = json.loads(extract_json(raw_text))
        parsed = raw_parsed
        parse_succeeded = True
    except json.JSONDecodeError as exc:
        notes.append(f"json parse failed: {exc}")
        return {
            "id": case["id"],
            "title": case["title"],
            "email": case["email"],
            "expected_behavior_notes": case.get("expected_behavior_notes", ""),
            "raw_output": raw_text,
            "parsed_json": None,
            "parse_succeeded": False,
            "schema_validation_succeeded": False,
            "notes": notes,
        }

    validated, validation_error = validate_intake(parsed)
    if validation_error:
        notes.append(f"schema validation failed: {validation_error}")
    else:
        schema_validation_succeeded = True
        parsed = validated.model_dump(mode="json")

    # Analyze the raw parsed object so omitted fields are still visible even if
    # Pydantic can fill defaults during normalization.
    notes.extend(analyze_output(raw_parsed, case["email"], case.get("expected_behavior_notes", "")))

    return {
        "id": case["id"],
        "title": case["title"],
        "email": case["email"],
        "expected_behavior_notes": case.get("expected_behavior_notes", ""),
        "raw_output": raw_text,
        "parsed_json": parsed,
        "parse_succeeded": parse_succeeded,
        "schema_validation_succeeded": schema_validation_succeeded,
        "notes": notes,
    }


def load_cases(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text())


def main() -> int:
    parser = argparse.ArgumentParser(description="Run raw OpenAI JSON baseline over test cases.")
    parser.add_argument("--input", default=str(TEST_CASES_PATH), help="Path to test cases JSON")
    parser.add_argument("--output", default=str(OUTPUT_PATH), help="Path for raw outputs JSON")
    parser.add_argument("--model", default=None, help="OpenAI model override")
    parser.add_argument("--limit", type=int, default=0, help="Run only the first N cases")
    args = parser.parse_args()

    load_dotenv()
    model = args.model or os.getenv("RAW_OPENAI_MODEL") or os.getenv("OPENAI_MODEL") or "gpt-5-mini"
    cases = load_cases(Path(args.input))
    if args.limit:
        cases = cases[: args.limit]

    results = [run_case(case, model) for case in cases]

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")

    succeeded = sum(1 for result in results if result["parse_succeeded"])
    validated = sum(1 for result in results if result["schema_validation_succeeded"])
    print(f"Wrote {output_path}")
    print(f"Parsed JSON: {succeeded}/{len(results)}")
    print(f"Schema-valid: {validated}/{len(results)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
