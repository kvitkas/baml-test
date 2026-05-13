"""Shared target schema for the BAML-vs-raw-JSON comparison.

This intentionally mirrors baml_src/billing.baml so the raw OpenAI baseline is
validated against the same shape BAML is asked to produce.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


MessageIntent = Literal[
    "BillQuestion",
    "ClaimDenial",
    "PriorAuthorization",
    "AppealStatus",
    "CoverageQuestion",
    "PaymentRequest",
    "Other",
    "Unknown",
]

IntakeUrgency = Literal["Low", "Medium", "High", "Unknown"]


class MoneyAmount(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: float | None = None
    currency: str = "USD"
    raw_text: str | None = None


class BillingEmailIntake(BaseModel):
    model_config = ConfigDict(extra="forbid")

    patient_name: str | None = None
    patient_dob: str | None = None
    sender_name: str | None = None
    sender_role: str | None = None
    insurer_name: str | None = None
    provider_name: str | None = None
    claim_id: str | None = None
    invoice_id: str | None = None
    date_of_service: str | None = None
    billing_amount: MoneyAmount | None = None
    patient_responsibility: MoneyAmount | None = None
    message_intent: MessageIntent = "Unknown"
    denial_or_appeal: bool = False
    prior_authorization_related: bool = False
    urgency: IntakeUrgency = "Unknown"
    missing_information: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    extraction_notes: str = ""

    @field_validator("missing_information", "evidence", mode="before")
    @classmethod
    def none_list_to_empty(cls, value: Any) -> Any:
        if value is None:
            return []
        return value


def intake_json_schema() -> dict[str, Any]:
    """Return the comparison schema for prompts or strict optional experiments."""

    return BillingEmailIntake.model_json_schema()


def validate_intake(value: Any) -> tuple[BillingEmailIntake | None, str | None]:
    """Validate an arbitrary value against the shared intake schema."""

    try:
        return BillingEmailIntake.model_validate(value), None
    except ValidationError as exc:
        return None, exc.errors(include_url=False).__repr__()


CRITICAL_FIELDS = [
    "patient_name",
    "insurer_name",
    "provider_name",
    "claim_id",
    "invoice_id",
    "date_of_service",
    "message_intent",
    "urgency",
]
