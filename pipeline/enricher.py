"""
Stage 2 — Data Enrichment.

Resolves abbreviated county names to canonical forms using a deterministic
abbreviation map with a rapidfuzz fallback.  Also converts the written-out
dollar amount to an integer.
"""

from __future__ import annotations

import re

from rapidfuzz import fuzz, process

from models import EnrichedDeedData, RawDeedData

# ── Known abbreviation map ────────────────────
# Keys are lowercase.  Add entries as new abbreviations are seen.

ABBREVIATION_MAP: dict[str, str] = {
    # Santa Clara variants
    "s. clara": "Santa Clara",
    "s clara": "Santa Clara",
    "sta. clara": "Santa Clara",
    "sta clara": "Santa Clara",
    "s.clara": "Santa Clara",
    # San Mateo variants
    "s. mateo": "San Mateo",
    "s mateo": "San Mateo",
    "s.mateo": "San Mateo",
    # Santa Cruz variants
    "s. cruz": "Santa Cruz",
    "s cruz": "Santa Cruz",
    "sta. cruz": "Santa Cruz",
    "sta cruz": "Santa Cruz",
    "s.cruz": "Santa Cruz",
}

FUZZY_SCORE_THRESHOLD = 75  # minimum rapidfuzz score to accept a match


def resolve_county(
    raw_county: str,
    counties: list[dict],
) -> tuple[str | None, float | None]:
    """
    Resolve an abbreviated or messy county string to a canonical name + tax rate.

    Strategy (in order):
      1. Exact lookup in the hand-curated ABBREVIATION_MAP.
      2. Fuzzy-match (token_sort_ratio) against canonical county names.
      3. Give up → return (None, None).

    Returns:
        (canonical_name, tax_rate) or (None, None) if unresolved.
    """
    normalised = raw_county.strip().lower()
    canonical_names = [c["name"] for c in counties]
    county_lookup = {c["name"].lower(): c for c in counties}

    # ── Step 1: Abbreviation map ────────────────────────────────────────
    mapped_name = ABBREVIATION_MAP.get(normalised)
    if mapped_name:
        entry = county_lookup.get(mapped_name.lower())
        if entry:
            return entry["name"], entry["tax_rate"]

    # ── Step 2: Direct match against canonical names ────────────────────
    if normalised in county_lookup:
        entry = county_lookup[normalised]
        return entry["name"], entry["tax_rate"]

    # ── Step 3: Fuzzy match ─────────────────────────────────────────────
    result = process.extractOne(
        normalised,
        canonical_names,
        scorer=fuzz.token_sort_ratio,
        score_cutoff=FUZZY_SCORE_THRESHOLD,
    )
    if result:
        matched_name, score, _idx = result
        entry = county_lookup[matched_name.lower()]
        return entry["name"], entry["tax_rate"]

    # ── Step 4: No match ────────────────────────────────────────────────
    return None, None


# ── Word-to-number conversion ────────────────────────────────────────────────
_ONES = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19,
}
_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
_SCALES = {
    "hundred": 100,
    "thousand": 1_000,
    "million": 1_000_000,
    "billion": 1_000_000_000,
    "trillion": 1_000_000_000_000,
}


def _words_to_number(text: str) -> int:
    """
    Convert an English number phrase to an integer.

    Algorithm:
      current = accumulator within the current scale group
      result  = total accumulated from completed scale groups

      - base numbers (one … nineteen, twenty … ninety) → add to current
      - "hundred" → multiply current by 100
      - scale word (thousand / million / …) → multiply current by scale,
        add to result, reset current

    Examples:
        "one million two hundred thousand" → 1_200_000
        "five hundred fifty thousand"       → 550_000
        "one million two hundred fifty thousand" → 1_250_000
    """
    tokens = text.lower().replace("-", " ").split()
    current = 0
    result = 0

    for token in tokens:
        if token == "and":
            continue
        elif token in _ONES:
            current += _ONES[token]
        elif token in _TENS:
            current += _TENS[token]
        elif token == "hundred":
            current *= 100
        elif token in _SCALES:
            scale = _SCALES[token]
            current *= scale
            result += current
            current = 0
        else:
            raise ValueError(f"Unrecognised number word: '{token}'")

    return result + current


def parse_amount_words(amount_words: str) -> int | None:
    """
    Convert a written-out dollar amount to an integer.

    Strips trailing "Dollars", commas, and other noise before parsing.
    Returns None if parsing fails.

    Examples:
        "One Million Two Hundred Thousand Dollars" → 1_200_000
        "Five Hundred Fifty Thousand"               → 550_000
    """
    cleaned = amount_words.strip()
    cleaned = re.sub(r"\bdollars?\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"[(),]", "", cleaned)
    cleaned = cleaned.strip()

    if not cleaned:
        return None

    try:
        return _words_to_number(cleaned)
    except (ValueError, IndexError):
        return None


def enrich(raw: RawDeedData, counties: list[dict]) -> EnrichedDeedData:
    """
    Enrich extracted deed data:
      - Resolve county abbreviation → canonical name + tax rate
      - Parse written-out dollar amount → integer
      - Compute estimated annual property tax
    """
    county_canonical, tax_rate = resolve_county(raw.county_raw, counties)
    amount_from_words = parse_amount_words(raw.amount_words)

    # Compute estimated annual tax if we have both amount and rate
    estimated_tax = None
    if tax_rate is not None:
        estimated_tax = round(raw.amount_numeric * tax_rate, 2)

    return EnrichedDeedData.from_raw(
        raw,
        county_canonical=county_canonical,
        tax_rate=tax_rate,
        estimated_tax=estimated_tax,
        amount_from_words=amount_from_words,
    )
