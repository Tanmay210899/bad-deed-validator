"""_
Bad Deed Validator — main pipeline entry point.

Pipeline stages:
  1. EXTRACT  — LLM (Gemini) parses raw OCR text → structured data
  2. ENRICH   — Resolve county abbreviation, parse word-amount, compute tax
  3. VALIDATE — Deterministic checks (dates, amounts)
  4. REPORT   — Pretty-print + optional timestamped JSON

Usage:
    python main.py                        # run on the built-in OCR sample
    python main.py --input samples/ok.txt # run on a custom OCR text file
    python main.py --mock                 # skip LLM, use hard-coded fixture
    python main.py --json                 # also save output/report_<id>_<ts>.json
"""

from __future__ import annotations

import argparse
import sys

from config import RAW_OCR_TEXT, load_counties
from models import RawDeedData
from pipeline.enricher import enrich
from pipeline.extractor import extract_deed_data
from pipeline.report import print_report, save_report_json
from pipeline.validator import validate


def _mock_extraction() -> RawDeedData:
    """
    Return a hard-coded RawDeedData that mirrors what the LLM would extract
    from RAW_OCR_TEXT.  Useful for testing the pipeline without an API key.
    """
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a deed recording document")
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Use mock extraction data instead of calling the LLM",
    )
    parser.add_argument(
        "--input",
        metavar="FILE",
        help="Path to a plain-text OCR file to validate (default: built-in sample)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Save a timestamped JSON report to output/",
    )
    args = parser.parse_args()

    # ── Stage 1: Extract ────────────────────────────────────────────────
    print("Stage 1/4: Extracting fields from OCR text...")
    if args.mock:
        print("  (using mock data — no LLM call)")
        raw_deed = _mock_extraction()
    else:
        # Determine which OCR text to use
        if args.input:
            try:
                ocr_text = open(args.input).read()
                print(f"  Using input file: {args.input}")
            except FileNotFoundError:
                print(f"\n  ERROR: File not found — '{args.input}'\n")
                return 1
        else:
            ocr_text = RAW_OCR_TEXT

        try:
            raw_deed = extract_deed_data(ocr_text)
        except EnvironmentError as e:
            print(f"\n  ERROR: {e}")
            print("  Tip: run with --mock to skip the LLM call.\n")
            return 1
        except Exception as e:
            print(f"\n  ERROR during LLM extraction: {e}")
            return 1

    print(f"  ✓ Extracted {raw_deed.doc_id}")

    # ── Stage 2: Enrich ─────────────────────────────────────────────────
    print("Stage 2/4: Enriching data...")
    counties = load_counties()
    enriched_deed = enrich(raw_deed, counties)
    print(f"  ✓ County: '{enriched_deed.county_raw}' → {enriched_deed.county_canonical or 'UNRESOLVED'}")
    if enriched_deed.amount_from_words is not None:
        print(f"  ✓ Words → ${enriched_deed.amount_from_words:,}")

    # ── Stage 3: Validate ───────────────────────────────────────────────
    print("Stage 3/4: Running validation checks...")
    report = validate(enriched_deed)
    error_count = sum(1 for i in report.issues if i.severity == "ERROR")
    warn_count = sum(1 for i in report.issues if i.severity == "WARNING")
    print(f"  ✓ Found {error_count} error(s), {warn_count} warning(s)")

    # ── Stage 4: Report ─────────────────────────────────────────────────
    print("Stage 4/4: Generating report...")
    print_report(report)

    if args.json:
        json_path = save_report_json(report)
        print(f"  JSON report saved to {json_path}\n")

    # Exit code: 0 = valid, 1 = issues found
    return 0 if report.is_valid else 1


if __name__ == "__main__":
    sys.exit(main())
