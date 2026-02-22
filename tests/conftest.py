"""
Shared test fixtures.
"""

import pytest

from models import EnrichedDeedData, RawDeedData
from pipeline.enricher import enrich as _enrich

SAMPLE_COUNTIES = [
    {"name": "Santa Clara", "tax_rate": 0.012},
    {"name": "San Mateo", "tax_rate": 0.011},
    {"name": "Santa Cruz", "tax_rate": 0.010},
]


@pytest.fixture
def counties():
    return SAMPLE_COUNTIES


@pytest.fixture
def raw_deed() -> RawDeedData:
    """The expected LLM output for our test OCR text."""
    return RawDeedData(
        doc_id="DEED-TRUST-0042",
        county_raw="S. Clara",
        state="CA",
        date_signed="2024-01-15",
        date_recorded="2024-01-10",
        grantor="T.E.S.L.A. Holdings LLC",
        grantee="John & Sarah Connor",
        amount_numeric=1_250_000.00,
        amount_words="One Million Two Hundred Thousand Dollars",
        apn="992-001-XA",
        status="PRELIMINARY",
    )


@pytest.fixture
def enriched_deed(raw_deed, counties) -> EnrichedDeedData:
    """An enriched deed with known values for deterministic testing."""
    return _enrich(raw_deed, counties)


@pytest.fixture
def valid_raw_deed() -> RawDeedData:
    """A deed with NO issues — useful for happy-path tests."""
    return RawDeedData(
        doc_id="DEED-TRUST-0099",
        county_raw="Santa Clara",
        state="CA",
        date_signed="2024-01-10",
        date_recorded="2024-01-15",
        grantor="Acme Corp",
        grantee="Jane Doe",
        amount_numeric=500_000.00,
        amount_words="Five Hundred Thousand Dollars",
        apn="123-456-789",
        status="RECORDED",
    )
