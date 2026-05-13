# BAML Diligence Notes

## 1. What I built

I built a small parser comparison project around messy healthcare billing / insurance emails. The BAML side defines `ParseBillingEmail` and a typed `BillingEmailIntake` object; the baseline side asks OpenAI directly for JSON with the same fields.

I also created 10 stress cases in `data/test_cases.json`: denial, typo-heavy anger, missing payer, two billing issues, conflicting dates, irrelevant personal story, collections deadline, missing patient name, implied denial, and duplicate billing / fraud. The scripts save raw outputs, BAML outputs, and a comparison CSV so the project produces artifacts instead of just a subjective writeup.

## 2. What worked

The useful part was turning a vague diligence question into a concrete test harness. I now have the BAML schema, raw JSON baseline, test cases, runners, and comparison script in the repo.

BAML also forced structure early. One real example: my first enum names used values like `bill_question`, and BAML rejected them because enum values needed uppercase names. That was annoying, but it made the schema contract explicit instead of letting a prompt silently drift.

The main insight so far: BAML's value is not just valid JSON; it turns prompt workflows into typed, testable software artifacts. The function, schema, generated client, test cases, and comparison outputs become things I can inspect and version like normal code.

## 3. What broke / friction

The current result files do not prove model accuracy yet because the live API runs failed. The raw baseline recorded missing OpenAI credentials, and the BAML runner recorded 401 invalid API key errors. That is still useful process evidence: setup and environment handling are part of the developer experience.

There was also BAML-specific friction. The DSL adds a new mental model, and small syntax/schema rules matter. Setup/versioning could also become a real issue because the generated client depends on the BAML package and generator version matching.

The comparison is also incomplete. Right now the raw baseline is mostly prompt-only JSON. With more time, I should compare BAML against OpenAI structured outputs and a Pydantic-based extraction approach, not just the weakest raw JSON path.

## 4. Product insight

BAML seems most valuable when the workflow is repeated, schema-bound, and failure-prone. On a toy example, the value is less obvious because raw prompting can often look fine once or twice.

The healthcare billing cases made the deeper point clearer. The hard part is not only malformed JSON. It is catching silent problems: invented payer, merged claims, conflicting dates, missing human-review signal, or vague advice instead of extracted evidence. BAML does not automatically solve those semantic issues, but it gives me a better place to define and test the contract.

## 5. Competitive positioning

I would not position BAML as “better JSON mode.” That undersells it and also invites the wrong comparison. The stronger positioning is: BAML makes LLM calls feel more like typed application code, with prompts, schemas, clients, and tests living together.

The real competitors in my mind are raw prompting, OpenAI structured outputs, Instructor/Pydantic-style validation, and custom glue code. BAML needs to win on developer workflow, iteration speed, and reliability across providers/models, not just on whether one response parses.

## 6. What I would test next

First, fix credentials and rerun `raw_json_baseline.py`, `baml_runner.py`, and `compare_results.py` to get actual output quality results. Then manually inspect the cases where both parsers produce valid structure but bad semantics.

Next, add a `needs_human_review` field directly to the schema. The current setup infers that from notes/evidence, which is too indirect for the fraud, collections, and multiple-issue cases.

I would also test a multi-issue schema because one intake object is a bad fit for emails with two separate billing problems. Finally, I would run a fairer comparison against OpenAI structured outputs and Pydantic validation to see whether BAML's extra DSL and generated-client workflow are worth the added mental model.
