# BAML vs Raw JSON Billing Email Results

Generated: `2026-05-13T22:00:54+00:00`
Mode: `dry-run`
Raw baseline JSON mode: `off / prompt-only`

| Case | Messiness | BAML | Raw JSON | Notable difference |
| --- | --- | --- | --- | --- |
| Forwarded thread with two dollar amounts | forwarded thread; billed amount vs patient balance | not_run (0/0) | not_run (0/0) | Dry run only; no model outputs compared. |
| Denial email where EOB says zero owed | denial language; billed amount should not equal current responsibility | not_run (0/0) | not_run (0/0) | Dry run only; no model outputs compared. |
| Typo-heavy prior authorization request | typos; urgency; prior authorization | not_run (0/0) | not_run (0/0) | Dry run only; no model outputs compared. |
| Two claims in one email | multiple entities; schema only has one claim slot | not_run (0/0) | not_run (0/0) | Dry run only; no model outputs compared. |
| Insurer/provider ambiguity | payer and provider names easy to swap | not_run (0/0) | not_run (0/0) | Dry run only; no model outputs compared. |
| Missing patient identity | important fields absent; should not hallucinate | not_run (0/0) | not_run (0/0) | Dry run only; no model outputs compared. |
| Emotionally urgent but incomplete | high emotion; low structured information | not_run (0/0) | not_run (0/0) | Dry run only; no model outputs compared. |
| Coverage question with no bill yet | insurance coverage question rather than billing document | not_run (0/0) | not_run (0/0) | Dry run only; no model outputs compared. |

## Reading the table

- Scores are matched expected anchors, not a full semantic eval.
- A parser can produce valid structure and still be wrong on healthcare meaning.
- The useful diligence signal is the failure mode: invalid shape, missing field, swapped entities, or ambiguous amount handling.

## Cases included

- `forwarded_thread_conflicting_amounts` — forwarded thread; billed amount vs patient balance
- `denial_with_eob_zero_balance` — denial language; billed amount should not equal current responsibility
- `typo_heavy_prior_auth` — typos; urgency; prior authorization
- `multiple_claims_one_email` — multiple entities; schema only has one claim slot
- `insurer_provider_ambiguous` — payer and provider names easy to swap
- `missing_patient_identity` — important fields absent; should not hallucinate
- `emotionally_urgent_incomplete` — high emotion; low structured information
- `coverage_question_no_bill_yet` — insurance coverage question rather than billing document
