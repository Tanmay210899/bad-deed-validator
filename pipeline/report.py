"""
Stage 4 — Report Generation.

Formats the ValidationReport into a human-readable console output
and optionally writes a JSON file.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from models import ValidationReport

# ── ANSI colours (degrade gracefully if piped) ───────────────────────────────
RED = "\033[91m"
YELLOW = "\033[93m"
GREEN = "\033[92m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"


def _severity_colour(severity: str) -> str:
    return RED if severity == "ERROR" else YELLOW


def print_report(report: ValidationReport) -> None:
    """Pretty-print the validation report to stdout."""
    deed = report.deed

    print(f"\n{BOLD}{'=' * 60}{RESET}")
    print(f"{BOLD}  DEED VALIDATION REPORT{RESET}")
    print(f"{BOLD}{'=' * 60}{RESET}\n")

    # ── Extracted fields ────────────────────────────────────────────────
    print(f"{CYAN}[Extracted Fields]{RESET}")
    print(f"  Doc ID:         {deed.doc_id}")
    print(f"  County (raw):   {deed.county_raw}")
    print(f"  State:          {deed.state}")
    print(f"  Date Signed:    {deed.date_signed}")
    print(f"  Date Recorded:  {deed.date_recorded}")
    print(f"  Grantor:        {deed.grantor}")
    print(f"  Grantee:        {deed.grantee}")
    print(f"  Amount (num):   ${deed.amount_numeric:,.2f}")
    print(f"  Amount (words): {deed.amount_words}")
    print(f"  APN:            {deed.apn}")
    print(f"  Status:         {deed.status}")

    # ── Enrichment ──────────────────────────────────────────────────────
    print(f"\n{CYAN}[Enrichment]{RESET}")
    if deed.county_canonical:
        print(f"  County resolved: {deed.county_raw} → {deed.county_canonical}")
        print(f"  Tax rate:        {deed.tax_rate}")
        if deed.estimated_tax is not None:
            print(f"  Estimated tax:   ${deed.estimated_tax:,.2f}/yr")
    else:
        print(f"  County resolved: {YELLOW}UNRESOLVED{RESET}")

    if deed.amount_from_words is not None:
        print(f"  Words → number:  ${deed.amount_from_words:,}")
    else:
        print(f"  Words → number:  {YELLOW}PARSE FAILED{RESET}")

    # ── Issues ──────────────────────────────────────────────────────────
    print(f"\n{CYAN}[Validation Issues]{RESET}")
    if not report.issues:
        print(f"  {GREEN}No issues found.{RESET}")
    else:
        for i, issue in enumerate(report.issues, 1):
            colour = _severity_colour(issue.severity)
            print(f"  {i}. {colour}[{issue.severity}]{RESET} ({issue.field}) {issue.message}")

    # ── Verdict ─────────────────────────────────────────────────────────
    print(f"\n{BOLD}{'─' * 60}{RESET}")
    if report.is_valid:
        print(f"  Verdict: {GREEN}{BOLD}PASS{RESET} — document is valid")
    else:
        error_count = sum(1 for i in report.issues if i.severity == "ERROR")
        warn_count = sum(1 for i in report.issues if i.severity == "WARNING")
        print(
            f"  Verdict: {RED}{BOLD}FAIL{RESET} — "
            f"{error_count} error(s), {warn_count} warning(s)"
        )
    print(f"{BOLD}{'=' * 60}{RESET}\n")


def save_report_json(report: ValidationReport, output_dir: Path | str = "output") -> Path:
    """Write the report as a timestamped JSON file. Returns the path written to."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    doc_id = report.deed.doc_id.replace("/", "-")
    path = output_dir / f"report_{doc_id}_{timestamp}.json"
    path.write_text(report.model_dump_json(indent=2))
    return path
