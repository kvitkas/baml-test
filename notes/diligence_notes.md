# Diligence Notes: BAML for Messy Billing Email Intake

## Setup hypothesis

BAML may improve reliability over raw JSON by making the target schema explicit, generating typed clients, and surfacing schema/parse failures earlier. This project tests that hypothesis with synthetic messy healthcare billing emails.

## What to record while running

- Which cases broke raw JSON parsing or validation?
- Which cases produced valid structure but wrong healthcare meaning?
- Did BAML make errors easier to inspect, reproduce, or fix?
- Did schema edits feel faster than prompt-only edits?
- What remained hard even with BAML: multiple claims, ambiguous amounts, missing identity, or urgency?

## Early implementation notes

- The first schema intentionally supports only one claim/invoice even though one test email has two claims. That is deliberate: it tests whether the tooling makes schema limitations obvious.
- The raw baseline is prompt-only by default. A follow-up run can enable `--baseline-json-mode` to compare against OpenAI JSON mode.
- The result table uses expected anchors as a lightweight eval, not a complete ground truth.

## Memo angles

- Reliability is not just valid JSON; it is also detecting ambiguity without hallucinating.
- BAML's value should be judged on iteration/debuggability as much as first-run accuracy.
- A production pipeline would still need human review, richer evals, and probably a multi-claim schema.
