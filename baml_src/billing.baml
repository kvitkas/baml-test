// Structured extraction target for the BSV AI Fellows diligence project.
// The point is not to prove perfect healthcare understanding. It is to see
// whether BAML makes messy billing-email extraction more reliable and easier
// to debug than prompt-only JSON.

enum MessageIntent {
  BillQuestion
  ClaimDenial
  PriorAuthorization
  AppealStatus
  CoverageQuestion
  PaymentRequest
  Other
  Unknown
}

enum IntakeUrgency {
  Low
  Medium
  High
  Unknown
}

class MoneyAmount {
  amount float?
  currency string
  raw_text string?
}

class BillingEmailIntake {
  patient_name string?
  patient_dob string?
  sender_name string?
  sender_role string?
  insurer_name string?
  provider_name string?
  claim_id string?
  invoice_id string?
  date_of_service string?
  billing_amount MoneyAmount?
  patient_responsibility MoneyAmount?
  message_intent MessageIntent
  denial_or_appeal bool
  prior_authorization_related bool
  urgency IntakeUrgency
  missing_information string[]
  evidence string[]
  confidence float
  extraction_notes string
}

function ParseBillingEmail(email: string) -> BillingEmailIntake {
  client "openai-responses/gpt-5-mini"
  prompt #"
    You parse messy healthcare billing and insurance emails into a structured
    intake object for a human operations reviewer.

    Rules:
    - Use only information present in the email.
    - If a field is not present, return null for optional fields or [] for lists.
    - Do not invent dates, names, IDs, insurers, providers, or dollar amounts.
    - Prefer the most recent message in a forwarded thread, but keep useful
      evidence from quoted context when it clearly refers to the same case.
    - Distinguish the total billed amount from the patient's current balance or
      responsibility. If unclear, put the ambiguous text in evidence and notes.
    - Dates should be ISO-like YYYY-MM-DD when the email gives enough context;
      otherwise preserve the raw date phrase.
    - Currency should usually be USD for US healthcare bills unless the email
      says otherwise.
    - message_intent must be one of BillQuestion, ClaimDenial,
      PriorAuthorization, AppealStatus, CoverageQuestion, PaymentRequest,
      Other, or Unknown.
    - urgency must be one of Low, Medium, High, or Unknown.
    - confidence is a number from 0.0 to 1.0 reflecting extraction confidence,
      not whether the patient is likely correct.

    Email:
    {{ email }}

    {{ ctx.output_format }}
  "#
}

test billing_denial_example {
  functions [ParseBillingEmail]
  args {
    email #"
      Subject: Claim denied again??

      Hi, I received an EOB from Northstar Health Plan saying claim CLM-88291
      for my son Evan Brooks was denied because the urgent care visit on
      2026-04-18 was "out of network." The clinic was Lakeside Pediatrics.
      The bill says $438.20 but the EOB says I owe $0 while they review an
      appeal. Can someone tell me what to send next?
    "#
  }
}
