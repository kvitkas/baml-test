# BSV AI Fellows: BAML Reliability Diligence Mini-Project

This is a small hands-on Track 1 project: compare a BAML structured extractor against a prompt-only raw OpenAI JSON baseline on messy synthetic healthcare billing / insurance emails.

The goal is evidence of process, not a polished company summary. The useful artifacts are the schema, messy cases, failure modes, result table, and notes.

## Files

- `baml_src/billing.baml` — BAML schema and `ParseBillingEmail` function.
- `baseline_raw_openai.py` — direct OpenAI baseline that asks for JSON and validates it in Python.
- `intake_schema.py` — shared Pydantic schema used to validate the raw baseline and normalize BAML output.
- `data/test_emails.json` — messy synthetic test emails with lightweight expected anchors.
- `run_compare.py` — runner that compares BAML vs raw JSON and writes results.
- `results/results.md` — generated comparison table.
- `notes/diligence_notes.md` — memo notes to update while testing.

## Run

```bash
# Regenerate the BAML Python client after schema edits
.venv/bin/baml generate

# No API calls; confirms the harness and writes placeholder result files
.venv/bin/python run_compare.py --dry-run

# Live comparison; requires OPENAI_API_KEY in .env or the environment
.venv/bin/python run_compare.py

# Follow-up experiment: compare BAML against OpenAI JSON mode instead of prompt-only raw JSON
.venv/bin/python run_compare.py --baseline-json-mode
```

## What to watch for

- Does raw JSON ever fail parsing or schema validation?
- Does BAML return a typed object when raw JSON drifts?
- Are semantic errors still present even when both outputs are valid?
- Which cases force a schema rethink, especially the multi-claim email?
