# Process Log

## Why I chose BAML

I picked BAML because this project is about developer tools, and BAML makes a specific claim I can actually test: structured LLM outputs should be easier to define, call, and debug than hand-rolled JSON prompts.

Healthcare billing emails felt like a good stress case because they are messy in normal human ways. People mix up the insurer and provider. They forward old threads. They mention three different dollar amounts. They ask for help before they know the claim number. If a tool only works on clean examples, I do not learn much.

## What I expected before testing

My starting expectation was that BAML would mostly help with shape reliability. I expected fewer malformed outputs, fewer missing fields, and less schema drift.

I did not expect BAML to magically solve the hard semantic parts. For example, if an email has two claims in one message, the model still has to decide what to do with a schema that only has one claim slot. If a denial reason is implied but not stated, BAML can structure the answer, but it cannot make the ambiguity disappear.

## What I tried first

I started with a small BAML function called `ParseBillingEmail` and a matching raw OpenAI JSON baseline.

The first version focused on a single intake object with fields like patient name, insurer, provider, claim ID, invoice ID, date of service, billed amount, patient responsibility, urgency, missing information, evidence, and notes.

Then I wrote messy test cases instead of clean examples. I wanted the cases to force uncomfortable behavior:

- two billing issues in one email
- missing payer
- missing patient name
- conflicting dates
- typo-heavy anger
- collections deadline
- implied denial reason
- possible duplicate billing / fraud

## What broke or was confusing

The first BAML schema had enum values like `bill_question` and `claim_denial`. BAML rejected them because enum values need to start with uppercase letters. That was a small but useful reminder: BAML is stricter than a prompt, and that strictness shows up immediately.

I changed the enum values to names like `BillQuestion`, `ClaimDenial`, and `PriorAuthorization`. That also meant the raw JSON baseline had to use the same enum values, or the comparison would be unfair.

Another confusing part was deciding what counts as a parser failure. Valid JSON is not enough. A model can return valid JSON and still invent a payer, silently merge two claims, or give generic advice like “contact your insurer” instead of extracting facts. So the comparison script needs simple issue notes, not just pass/fail.

The schema itself also exposed a limitation: one intake object is awkward for emails with two separate billing issues. That is not a BAML bug. It is a schema design problem that BAML makes more obvious.

## What changed after testing failure cases

The failure cases changed what I was looking for.

At first I was mostly thinking: “Does BAML produce valid structured output more reliably than raw JSON?”

After writing the cases, the better question became: “When the model is wrong or uncertain, does the tooling make that wrongness easier to see?”

The important failures are not only parsing failures. They are also semantic failures:

- choosing one date when the email has conflicting dates
- treating two billing issues as one
- inventing an insurer when the sender says they do not know it
- missing that collections or fraud should trigger human review
- giving vague next steps instead of evidence-backed extraction notes

This made me think BAML’s value is less about making LLMs “correct” and more about making the contract explicit enough that errors are easier to catch and discuss.

## What I would test next with more time

I would add a second schema that supports multiple billing issues instead of forcing everything into one intake object. Then I would rerun the two-issue and duplicate-billing cases to see whether the failures were model failures or schema failures.

I would also run the raw baseline in three modes:

1. plain prompt-only JSON
2. OpenAI JSON mode
3. strict JSON schema mode, if available for the model

That would make the comparison fairer. BAML should not only be compared against the weakest raw prompting setup.

I would add a small human review flag directly to the schema. Right now human review is inferred from notes and evidence, which is too indirect.

I would also keep a manual column for “semantically acceptable” because automated checks will miss some healthcare-specific mistakes. For this domain, a valid object can still be unsafe or misleading.

Finally, I would track iteration time. If BAML makes schema changes and client usage faster, that is part of the diligence result too, not just model accuracy.
