"""Run the generated BAML parser over data/test_cases.json.

This is the BAML side of the diligence comparison. It uses the sync generated
client (`from baml_client import b`) and records one result per test case,
including clear error text when a case fails.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

TEST_CASES_PATH = Path("data/test_cases.json")
OUTPUT_PATH = Path("results/baml_outputs.json")


def load_cases(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text())


def to_jsonable(value: Any) -> Any:
    """Convert generated BAML/Pydantic objects into plain JSON values."""

    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    return json.loads(json.dumps(value, default=str))


def run_case(case: dict[str, Any], b: Any) -> dict[str, Any]:
    try:
        result = b.ParseBillingEmail(case["email"])
        output = to_jsonable(result)
        return {
            "id": case["id"],
            "title": case["title"],
            "success": True,
            "error": None,
            "output": output,
        }
    except Exception as exc:
        return {
            "id": case["id"],
            "title": case["title"],
            "success": False,
            "error": f"{type(exc).__name__}: {exc}",
            "output": None,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run BAML ParseBillingEmail over test cases.")
    parser.add_argument("--input", default=str(TEST_CASES_PATH), help="Path to test cases JSON")
    parser.add_argument("--output", default=str(OUTPUT_PATH), help="Path for BAML outputs JSON")
    parser.add_argument("--limit", type=int, default=0, help="Run only the first N cases")
    args = parser.parse_args()

    load_dotenv()

    try:
        from baml_client import b
    except Exception as exc:
        print(f"Failed to import generated BAML sync client: {type(exc).__name__}: {exc}")
        print("Try regenerating it with: .venv/bin/baml generate")
        return 1

    cases = load_cases(Path(args.input))
    if args.limit:
        cases = cases[: args.limit]

    results = [run_case(case, b) for case in cases]

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(
            {
                "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "input": str(Path(args.input)),
                "results": results,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )

    succeeded = sum(1 for result in results if result["success"])
    failed = len(results) - succeeded
    print(f"Wrote {output_path}")
    print(f"BAML ParseBillingEmail successes: {succeeded}/{len(results)}")
    print(f"BAML ParseBillingEmail failures: {failed}/{len(results)}")
    for result in results:
        status = "ok" if result["success"] else "failed"
        print(f"- {result['id']}: {status}")
        if result["error"]:
            print(f"  error: {result['error']}")

    return 0 if failed == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
