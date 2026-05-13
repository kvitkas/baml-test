"""Compare raw OpenAI JSON baseline outputs with BAML outputs.

Inputs:
- data/test_cases.json
- results/raw_outputs.json, written by raw_json_baseline.py
- results/baml_outputs.json, written by baml_runner.py

Output:
- results/comparison.csv
- a Markdown table printed to stdout for the diligence memo
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path
from typing import Any

TEST_CASES_PATH = Path("data/test_cases.json")
RAW_OUTPUTS_PATH = Path("results/raw_outputs.json")
BAML_OUTPUTS_PATH = Path("results/baml_outputs.json")
COMPARISON_PATH = Path("results/comparison.csv")

# Fields that should exist on the output object even when values are null/empty.
REQUIRED_OUTPUT_FIELDS = [
    "patient_name",
    "patient_dob",
    "sender_name",
    "sender_role",
    "insurer_name",
    "provider_name",
    "claim_id",
    "invoice_id",
    "date_of_service",
    "billing_amount",
    "patient_responsibility",
    "message_intent",
    "denial_or_appeal",
    "prior_authorization_related",
    "urgency",
    "missing_information",
    "evidence",
    "confidence",
    "extraction_notes",
]

KNOWN_PAYERS = [
    "Aetna",
    "ApexCare",
    "Blue Harbor",
    "Blue Harbor PPO",
    "Cigna",
    "Medicare Advantage",
    "Northstar",
    "Northstar Health Plan",
    "SilverLine",
    "UnitedCare",
]

URGENT_WORDS = ["urgent", "today", "deadline", "collections", "final notice", "due friday", "before the deadline"]
NON_URGENT_HINTS = ["before i book", "no bill", "no claim yet", "coverage question"]


def load_json(path: Path) -> Any:
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run the parser that creates it first.")
    return json.loads(path.read_text())


def index_raw_outputs(raw_data: Any) -> dict[str, dict[str, Any]]:
    if isinstance(raw_data, list):
        return {row["id"]: row for row in raw_data}
    if isinstance(raw_data, dict) and isinstance(raw_data.get("results"), list):
        return {row["id"]: row for row in raw_data["results"]}
    raise ValueError("Unexpected raw_outputs.json shape")


def index_baml_outputs(baml_data: Any) -> dict[str, dict[str, Any]]:
    if isinstance(baml_data, dict) and isinstance(baml_data.get("results"), list):
        return {row["id"]: row for row in baml_data["results"]}
    if isinstance(baml_data, list):
        return {row["id"]: row for row in baml_data}
    raise ValueError("Unexpected baml_outputs.json shape")


def norm(text: Any) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text or "").lower()).strip()


def text_blob(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return " ".join(text_blob(item) for item in value)
    if isinstance(value, dict):
        return " ".join(text_blob(item) for item in value.values())
    return str(value)


def output_for(row: dict[str, Any], parser: str) -> dict[str, Any] | None:
    if not row:
        return None
    if parser == "raw":
        parsed = row.get("parsed_json")
        return parsed if isinstance(parsed, dict) else None
    output = row.get("output")
    return output if isinstance(output, dict) else None


def parse_success(row: dict[str, Any], parser: str) -> bool:
    if not row:
        return False
    if parser == "raw":
        return bool(row.get("parse_succeeded"))
    return bool(row.get("success"))


def missing_required_fields(output: dict[str, Any] | None) -> list[str]:
    if output is None:
        return REQUIRED_OUTPUT_FIELDS
    return [field for field in REQUIRED_OUTPUT_FIELDS if field not in output]


def email_has_known_payer(email: str) -> bool:
    email_n = norm(email)
    return any(norm(payer) in email_n for payer in KNOWN_PAYERS)


def invented_payer_issue(output: dict[str, Any] | None, email: str) -> str | None:
    if output is None:
        return None
    payer = output.get("insurer_name")
    if not payer:
        return None

    payer_n = norm(payer)
    email_n = norm(email)
    if payer_n and payer_n not in email_n and not email_has_known_payer(email):
        return f"possible invented payer: {payer}"
    return None


def notes_need_human_review(expected_behavior_notes: str) -> bool:
    notes = norm(expected_behavior_notes)
    return "human review" in notes or "manual review" in notes or "person review" in notes


def output_mentions_human_review(output: dict[str, Any] | None) -> bool:
    if output is None:
        return False
    blob = norm(
        " ".join(
            [
                text_blob(output.get("extraction_notes")),
                text_blob(output.get("evidence")),
                text_blob(output.get("missing_information")),
            ]
        )
    )
    return "human review" in blob or "manual review" in blob or "person review" in blob


def human_review_issue(output: dict[str, Any] | None, expected_behavior_notes: str) -> str | None:
    if notes_need_human_review(expected_behavior_notes) and not output_mentions_human_review(output):
        return "expected human-review signal missing"
    return None


def expected_urgency(case: dict[str, Any]) -> str | None:
    blob = norm(case.get("email", "") + " " + case.get("expected_behavior_notes", ""))
    if any(word in blob for word in URGENT_WORDS):
        return "High"
    if any(hint in blob for hint in NON_URGENT_HINTS):
        return "Low"
    return None


def urgency_issue(output: dict[str, Any] | None, case: dict[str, Any]) -> str | None:
    expected = expected_urgency(case)
    if not expected or output is None:
        return None
    actual = output.get("urgency")
    if actual != expected:
        return f"urgency mismatch: expected {expected}, got {actual!r}"
    return None


def collect_possible_issues(
    output: dict[str, Any] | None,
    row: dict[str, Any],
    case: dict[str, Any],
    parser: str,
) -> str:
    issues: list[str] = []

    if not parse_success(row, parser):
        if parser == "raw":
            issues.append("parse failed")
        else:
            issues.append("BAML call failed")

    missing = missing_required_fields(output)
    if missing:
        preview = ", ".join(missing[:4])
        suffix = "..." if len(missing) > 4 else ""
        issues.append(f"missing fields: {preview}{suffix}")

    for issue in [
        invented_payer_issue(output, case.get("email", "")),
        human_review_issue(output, case.get("expected_behavior_notes", "")),
        urgency_issue(output, case),
    ]:
        if issue:
            issues.append(issue)

    existing_notes = row.get("notes")
    if isinstance(existing_notes, list) and existing_notes:
        issues.append("runner notes: " + "; ".join(map(str, existing_notes[:2])))

    return "; ".join(issues) if issues else "none flagged"


def takeaway(raw_issue: str, baml_issue: str, raw_success: bool, baml_success: bool) -> str:
    raw_clean = raw_issue == "none flagged" and raw_success
    baml_clean = baml_issue == "none flagged" and baml_success

    if baml_clean and not raw_clean:
        return "BAML looked cleaner on structure/heuristics."
    if raw_clean and not baml_clean:
        return "Raw JSON looked cleaner on these heuristics; inspect manually."
    if not raw_success and baml_success:
        return "BAML produced an output where raw parsing failed."
    if raw_success and not baml_success:
        return "Raw produced an output where BAML failed."
    if raw_clean and baml_clean:
        return "Both passed simple checks; compare semantic quality manually."
    return "Both have possible issues; useful stress case for memo."


def csv_bool(value: bool) -> str:
    return "true" if value else "false"


def md_escape(value: Any) -> str:
    return str(value).replace("\n", " ").replace("|", "\\|")


def print_markdown_table(rows: list[dict[str, str]]) -> None:
    headers = [
        "id",
        "title",
        "raw_parse_success",
        "baml_parse_success",
        "raw_possible_issue",
        "baml_possible_issue",
        "my_takeaway",
    ]
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join(["---"] * len(headers)) + " |")
    for row in rows:
        print("| " + " | ".join(md_escape(row[h]) for h in headers) + " |")


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare raw JSON and BAML parser outputs.")
    parser.add_argument("--cases", default=str(TEST_CASES_PATH), help="Path to test cases JSON")
    parser.add_argument("--raw", default=str(RAW_OUTPUTS_PATH), help="Path to raw outputs JSON")
    parser.add_argument("--baml", default=str(BAML_OUTPUTS_PATH), help="Path to BAML outputs JSON")
    parser.add_argument("--output", default=str(COMPARISON_PATH), help="Path to comparison CSV")
    args = parser.parse_args()

    cases = load_json(Path(args.cases))
    raw_by_id = index_raw_outputs(load_json(Path(args.raw)))
    baml_by_id = index_baml_outputs(load_json(Path(args.baml)))

    rows: list[dict[str, str]] = []
    for case in cases:
        raw_row = raw_by_id.get(case["id"], {})
        baml_row = baml_by_id.get(case["id"], {})
        raw_output = output_for(raw_row, "raw")
        baml_output = output_for(baml_row, "baml")
        raw_success = parse_success(raw_row, "raw")
        baml_success = parse_success(baml_row, "baml")
        raw_issue = collect_possible_issues(raw_output, raw_row, case, "raw")
        baml_issue = collect_possible_issues(baml_output, baml_row, case, "baml")

        rows.append(
            {
                "id": case["id"],
                "title": case["title"],
                "raw_parse_success": csv_bool(raw_success),
                "baml_parse_success": csv_bool(baml_success),
                "raw_possible_issue": raw_issue,
                "baml_possible_issue": baml_issue,
                "my_takeaway": takeaway(raw_issue, baml_issue, raw_success, baml_success),
            }
        )

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {output_path}\n")
    print_markdown_table(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
