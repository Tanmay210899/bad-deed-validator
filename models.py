"""
Pydantic models for every stage of the pipeline.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


# ── Stage 1: Raw extraction (what the LLM returns) ──────────────────────────

class RawDeedData(BaseModel):
    """Fields extracted verbatim from the OCR text by the LLM."""

    doc_id: str = Field(description="Document identifier, e.g. DEED-TRUST-0042")
    county_raw: str = Field(description="County as it appears in the text, e.g. S. Clara")
    state: str = Field(description="Two-letter state code, e.g. CA")
    date_signed: str = Field(description="Date signed in YYYY-MM-DD format")
    date_recorded: str = Field(description="Date recorded in YYYY-MM-DD format")
    grantor: str = Field(description="Grantor name exactly as written")
    grantee: str = Field(description="Grantee name exactly as written")
    amount_numeric: float = Field(description="Dollar amount from digits, e.g. 1250000.00")
    amount_words: str = Field(
        description="Written-out dollar amount verbatim, e.g. One Million Two Hundred Thousand Dollars"
    )
    apn: str = Field(description="Assessor Parcel Number, e.g. 992-001-XA")
    status: str = Field(description="Document status, e.g. PRELIMINARY")


# ── Stage 2: Enriched data (after county resolution & word→number) ───────────

class EnrichedDeedData(BaseModel):
    """RawDeedData augmented with resolved county info and parsed word amount."""

    # Carry forward all raw fields
    doc_id: str
    county_raw: str
    state: str
    date_signed: str
    date_recorded: str
    grantor: str
    grantee: str
    amount_numeric: float
    amount_words: str
    apn: str
    status: str

    # Enrichment fields
    county_canonical: str | None = Field(
        default=None, description="Canonical county name from reference data"
    )
    tax_rate: float | None = Field(
        default=None, description="Property tax rate from reference data"
    )
    estimated_tax: float | None = Field(
        default=None, description="Estimated annual property tax (amount × rate)"
    )
    amount_from_words: int | None = Field(
        default=None,
        description="Dollar amount parsed from the written-out words",
    )

    @classmethod
    def from_raw(cls, raw: RawDeedData, **enrichment_fields) -> EnrichedDeedData:
        return cls(**raw.model_dump(), **enrichment_fields)


# ── Stage 3: Validation ─────────────────────────────────────────────────────

class ValidationIssue(BaseModel):
    """A single problem found during validation."""

    field: str = Field(description="Which field(s) the issue relates to")
    severity: Literal["ERROR", "WARNING"] = Field(
        description="ERROR = must be fixed; WARNING = review recommended"
    )
    message: str = Field(description="Human-readable explanation of the issue")


class ValidationReport(BaseModel):
    """Final output of the pipeline."""

    deed: EnrichedDeedData
    issues: list[ValidationIssue] = Field(default_factory=list)
    is_valid: bool = Field(
        default=True,
        description="True only if zero ERRORs were found",
    )
