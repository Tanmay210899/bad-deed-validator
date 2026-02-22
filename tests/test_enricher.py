"""
Tests for the enricher module — county resolution & word-amount parsing.

No LLM calls; all deterministic.
"""

from pipeline.enricher import enrich, parse_amount_words, resolve_county
from tests.conftest import SAMPLE_COUNTIES


class TestResolveCounty:
    """County abbreviation → canonical name resolution."""

    def test_abbreviation_s_clara(self, counties):
        name, rate = resolve_county("S. Clara", counties)
        assert name == "Santa Clara"
        assert rate == 0.012

    def test_abbreviation_s_mateo(self, counties):
        name, rate = resolve_county("S. Mateo", counties)
        assert name == "San Mateo"
        assert rate == 0.011

    def test_abbreviation_sta_cruz(self, counties):
        name, rate = resolve_county("Sta. Cruz", counties)
        assert name == "Santa Cruz"
        assert rate == 0.010

    def test_exact_canonical_name(self, counties):
        name, rate = resolve_county("Santa Clara", counties)
        assert name == "Santa Clara"
        assert rate == 0.012

    def test_case_insensitive(self, counties):
        name, rate = resolve_county("s. clara", counties)
        assert name == "Santa Clara"

    def test_extra_whitespace(self, counties):
        name, rate = resolve_county("  S. Clara  ", counties)
        assert name == "Santa Clara"

    def test_fuzzy_match_typo(self, counties):
        """A slight typo should still match via rapidfuzz."""
        name, rate = resolve_county("Santa Claara", counties)
        assert name == "Santa Clara"
        assert rate == 0.012

    def test_unknown_county_returns_none(self, counties):
        name, rate = resolve_county("Alameda", counties)
        assert name is None
        assert rate is None

    def test_empty_string(self, counties):
        name, rate = resolve_county("", counties)
        assert name is None
        assert rate is None


class TestParseAmountWords:
    """Written-out dollar amount → integer conversion."""

    def test_one_million_two_hundred_thousand(self):
        result = parse_amount_words("One Million Two Hundred Thousand Dollars")
        assert result == 1_200_000

    def test_five_hundred_fifty_thousand(self):
        result = parse_amount_words("Five Hundred Fifty Thousand")
        assert result == 550_000

    def test_one_million_two_hundred_fifty_thousand(self):
        result = parse_amount_words("One Million Two Hundred Fifty Thousand Dollars")
        assert result == 1_250_000

    def test_strips_dollars_suffix(self):
        result = parse_amount_words("Three Hundred Thousand Dollars")
        assert result == 300_000

    def test_empty_string(self):
        result = parse_amount_words("")
        assert result is None

    def test_garbage_input(self):
        result = parse_amount_words("not a number at all")
        assert result is None


class TestEnrich:
    """Full enrichment pipeline."""

    def test_county_resolved(self, raw_deed, counties):
        enriched = enrich(raw_deed, counties)
        assert enriched.county_canonical == "Santa Clara"
        assert enriched.tax_rate == 0.012

    def test_amount_from_words_parsed(self, raw_deed, counties):
        enriched = enrich(raw_deed, counties)
        assert enriched.amount_from_words == 1_200_000

    def test_estimated_tax_computed(self, raw_deed, counties):
        enriched = enrich(raw_deed, counties)
        expected_tax = round(1_250_000 * 0.012, 2)
        assert enriched.estimated_tax == expected_tax

    def test_raw_fields_preserved(self, raw_deed, counties):
        enriched = enrich(raw_deed, counties)
        assert enriched.doc_id == raw_deed.doc_id
        assert enriched.grantor == raw_deed.grantor
        assert enriched.date_signed == raw_deed.date_signed
