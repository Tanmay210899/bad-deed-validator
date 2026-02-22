"""
Configuration: environment variables, constants, and reference data.
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# ── Paths ────────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent
COUNTIES_PATH = PROJECT_ROOT / "counties.json"

# ── API Key ──────────────────────────────────────────────────────────────────
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# ── Raw OCR text ──────────────────────────
RAW_OCR_TEXT: str = """*** RECORDING REQ ***
Doc: DEED-TRUST-0042
County: S. Clara  |  State: CA
Date Signed: 2024-01-15
Date Recorded: 2024-01-10
Grantor:  T.E.S.L.A. Holdings LLC
Grantee:  John  &  Sarah  Connor
Amount: $1,250,000.00 (One Million Two Hundred Thousand Dollars)
APN: 992-001-XA
Status: PRELIMINARY
*** END ***"""

# ── Reference data ───────────────────────────────────────────────────────────

def load_counties(path: Path = COUNTIES_PATH) -> list[dict]:
    """Load county reference data from JSON file."""
    with open(path, "r") as f:
        return json.load(f)
