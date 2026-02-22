"""
Tests for Pydantic models — serialisation and construction.
"""

from models import EnrichedDeedData, RawDeedData, ValidationIssue, ValidationReport


class TestRawDeedData:
    def test_roundtrip_json(self, raw_deed):
        """Serialize to JSON and back without loss."""
        json_str = raw_deed.model_dump_json()
        restored = RawDeedData.model_validate_json(json_str)
        assert restored == raw_deed

    def test_amount_numeric_is_float(self, raw_deed):
        assert isinstance(raw_deed.amount_numeric, float)


class TestEnrichedDeedData:
    def test_from_raw(self, raw_deed):
        enriched = EnrichedDeedData.from_raw(
            raw_deed,
            county_canonical="Santa Clara",
            tax_rate=0.012,
            estimated_tax=15_000.00,
            amount_from_words=1_200_000,
        )
        assert enriched.doc_id == raw_deed.doc_id
        assert enriched.county_canonical == "Santa Clara"
        assert enriched.amount_from_words == 1_200_000

    def test_from_raw_with_none_enrichments(self, raw_deed):
        enriched = EnrichedDeedData.from_raw(raw_deed)
        assert enriched.county_canonical is None
        assert enriched.tax_rate is None


class TestValidationReport:
    def test_empty_issues_is_valid(self, enriched_deed):
        report = ValidationReport(deed=enriched_deed, issues=[], is_valid=True)
        assert report.is_valid is True

    def test_report_with_error(self, enriched_deed):
        issue = ValidationIssue(
            field="test",
            severity="ERROR",
            message="Something is wrong",
        )
        report = ValidationReport(
            deed=enriched_deed,
            issues=[issue],
            is_valid=False,
        )
        assert report.is_valid is False
        assert len(report.issues) == 1
