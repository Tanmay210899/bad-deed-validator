"""
Stage 3 — Deterministic Validation.

Every check here is pure Python logic — no LLM calls.
This is intentional: date ordering and arithmetic discrepancies are things
we can (and should) verify with certainty, not probability.
"""

from __future__ import annotations

from datetime import date

from models import EnrichedDeedData, ValidationIssue, ValidationReport


def _check_date_ordering(deed: EnrichedDeedData) -> list[ValidationIssue]:
    """
    ERROR if the document was recorded before it was signed.
    A deed cannot be recorded until after all parties have signed it.
    """
    issues: list[ValidationIssue] = []
    try:
        d_signed = date.fromisoformat(deed.date_signed)
        d_recorded = date.fromisoformat(deed.date_recorded)
    except (ValueError, TypeError):
        issues.append(
            ValidationIssue(
                field="dates",
                severity="ERROR",
                message=(
                    f"Could not parse dates — signed='{deed.date_signed}', "
                    f"recorded='{deed.date_recorded}'"
                ),
            )
        )
        return issues

    if d_recorded < d_signed:
        delta = (d_signed - d_recorded).days
        issues.append(
            ValidationIssue(
                field="dates",
                severity="ERROR",
                message=(
                    f"Document recorded ({deed.date_recorded}) BEFORE signed "
                    f"({deed.date_signed}) — impossible chronology "
                    f"({delta}-day discrepancy)"
                ),
            )
        )

    return issues


def _check_amount_mismatch(deed: EnrichedDeedData) -> list[ValidationIssue]:
    """
    ERROR if the numeric dollar amount disagrees with the written-out amount.
    Even a $1 discrepancy is flagged — this is a legal document.
    """
    issues: list[ValidationIssue] = []

    if deed.amount_from_words is None:
        issues.append(
            ValidationIssue(
                field="amount",
                severity="WARNING",
                message=(
                    f"Could not parse written-out amount '{deed.amount_words}' "
                    "— unable to cross-check against numeric amount"
                ),
            )
        )
        return issues

    numeric = int(deed.amount_numeric)
    words = deed.amount_from_words
    diff = abs(numeric - words)

    if diff != 0:
        issues.append(
            ValidationIssue(
                field="amount",
                severity="ERROR",
                message=(
                    f"Numeric amount (${numeric:,}) does not match written-out "
                    f"amount (${words:,}) — ${diff:,} discrepancy"
                ),
            )
        )

    return issues


def validate(deed: EnrichedDeedData) -> ValidationReport:
    """
    Run sanity checks against an enriched deed record.

    Returns a ValidationReport with is_valid=True only when there are
    zero ERROR-level issues.
    """
    issues: list[ValidationIssue] = []

    issues.extend(_check_date_ordering(deed))
    issues.extend(_check_amount_mismatch(deed))

    error_count = sum(1 for i in issues if i.severity == "ERROR")

    return ValidationReport(
        deed=deed,
        issues=issues,
        is_valid=(error_count == 0),
    )
