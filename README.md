Tested BAML as a developer tool for making LLM outputs more reliable.

I built a small extraction workflow around messy healthcare billing and insurance emails. The task was simple on purpose: take an unstructured email and turn it into a structured intake object with fields like payer, denial reason, urgency, missing documents, recommended next step, confidence, and whether a human should review it. 
I compared two approaches. The first was a normal prompt-only OpenAI baseline that asked the model to return JSON. The second used BAML to define a typed schema and structured extraction function. I then ran both against synthetic test emails designed to break the system: vague messages, angry messages, missing information, conflicting details, multiple billing issues, and urgent collections cases.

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
