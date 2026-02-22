"""
Tests for the validator module — deterministic sanity checks.

No LLM calls; all pure Python logic.
"""

from models import EnrichedDeedData, RawDeedData
from pipeline.enricher import enrich
from pipeline.validator import validate
from tests.conftest import SAMPLE_COUNTIES


class TestDateOrdering:
    """The recorded-before-signed check."""

    def test_catches_date_inversion(self, enriched_deed):
        """Our test deed has recorded=Jan10 < signed=Jan15 → ERROR."""
        report = validate(enriched_deed)
        date_errors = [
            i for i in report.issues
            if i.field == "dates" and i.severity == "ERROR"
        ]
        assert len(date_errors) == 1
        assert "impossible chronology" in date_errors[0].message.lower()

    def test_valid_dates_pass(self, valid_raw_deed, counties):
        """signed=Jan10, recorded=Jan15 → no date error."""
        enriched = enrich(valid_raw_deed, counties)
        report = validate(enriched)
        date_errors = [
            i for i in report.issues
            if i.field == "dates" and i.severity == "ERROR"
        ]
        assert len(date_errors) == 0

    def test_same_day_is_ok(self, counties):
        """Signed and recorded on the same day is valid."""
        raw = RawDeedData(
            doc_id="TEST",
            county_raw="Santa Clara",
            state="CA",
            date_signed="2024-01-15",
            date_recorded="2024-01-15",
            grantor="A",
            grantee="B",
            amount_numeric=100_000,
            amount_words="One Hundred Thousand Dollars",
            apn="123-456-789",
            status="RECORDED",
        )
        enriched = enrich(raw, counties)
        report = validate(enriched)
        date_errors = [i for i in report.issues if i.field == "dates"]
        assert len(date_errors) == 0


class TestAmountMismatch:
    """The numeric-vs-words discrepancy check."""

    def test_catches_50k_discrepancy(self, enriched_deed):
        """$1,250,000 numeric vs $1,200,000 words → ERROR."""
        report = validate(enriched_deed)
        amount_errors = [
            i for i in report.issues
            if i.field == "amount" and i.severity == "ERROR"
        ]
        assert len(amount_errors) == 1
        assert "$50,000" in amount_errors[0].message

    def test_matching_amounts_pass(self, valid_raw_deed, counties):
        """$500,000 numeric matches "Five Hundred Thousand" → no error."""
        enriched = enrich(valid_raw_deed, counties)
        report = validate(enriched)
        amount_errors = [
            i for i in report.issues
            if i.field == "amount" and i.severity == "ERROR"
        ]
        assert len(amount_errors) == 0


class TestOverallValidity:
    """is_valid should be False when any ERROR exists."""

    def test_invalid_deed(self, enriched_deed):
        report = validate(enriched_deed)
        assert report.is_valid is False

    def test_valid_deed(self, valid_raw_deed, counties):
        enriched = enrich(valid_raw_deed, counties)
        report = validate(enriched)
        assert report.is_valid is True
