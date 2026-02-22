# Bad Deed Validator

A Python pipeline that parses, enriches, and validates legal deed recordings from raw OCR text.

## How it works

```
OCR Text → [1. Extract] → [2. Enrich] → [3. Validate] → [4. Report]
             (Gemini)     (deterministic)  (deterministic)  (stdout + JSON)
```

**Stage 1 — Extract (`extractor.py`):** Gemini parses the raw OCR into structured fields via JSON-mode with a Pydantic `response_schema`. The LLM is explicitly told *not* to normalise anything — extract verbatim, nothing else.

**Stage 2 — Enrich (`enricher.py`):** Resolves the county abbreviation and converts the written-out dollar amount to an integer. Both are fully deterministic.

**Stage 3 — Validate (`validator.py`):** Runs the two sanity checks — date ordering and amount mismatch. Pure Python. No LLM.

**Stage 4 — Report (`report.py`):** Colour-coded terminal output + optional timestamped JSON (`output/report_<id>_<timestamp>.json`).

---

## Answering the review questions

### How did you catch the date error?

With `datetime.date` comparison, not the LLM:

```python
d_signed   = date.fromisoformat(deed.date_signed)    # 2024-01-15
d_recorded = date.fromisoformat(deed.date_recorded)  # 2024-01-10

if d_recorded < d_signed:
    raise ValidationIssue(severity="ERROR", message="recorded before signed")
```

The LLM sees the dates but is never asked to reason about them. It just extracts the strings. Python does the comparison. This means the check is deterministic, testable, and always correct — not dependent on whether the model "notices" the problem.

### How did you handle `"S. Clara"`?

Two-step deterministic lookup in `enricher.py` — no LLM:

1. **Abbreviation map** — a hand-curated `dict` of known patterns (`"s. clara" → "Santa Clara"`, `"sta. clara"`, `"s.mateo"`, etc.). Covers the common cases instantly.
2. **`rapidfuzz` fallback** — if the map misses, `token_sort_ratio` fuzzy-matches against canonical county names with a score threshold of 75. Catches typos like `"Santa Claara"`.

```python
ABBREVIATION_MAP = {
    "s. clara": "Santa Clara",
    "sta. clara": "Santa Clara",
    ...
}

mapped = ABBREVIATION_MAP.get(raw.lower())           # step 1
if not mapped:
    mapped = rapidfuzz.process.extractOne(raw, ...)   # step 2
```

The LLM is never consulted for county resolution. This keeps the lookup fast, free, and testable.

### Is the code structured well?

Each stage is a separate module with a single responsibility:

```
main.py        — orchestrator, CLI (--input, --mock, --json)
config.py      — env vars, raw OCR constant, county loader
models.py      — Pydantic schemas for every pipeline stage
extractor.py   — ALL Gemini code lives here and only here
enricher.py    — county resolution + word-to-number parsing
validator.py   — date check + amount mismatch check
report.py      — terminal output + timestamped JSON
counties.json  — reference data
samples/       — test OCR files (valid, bad dates, bad amount)
tests/         — 32 unit tests, zero API calls needed
```

The LLM boundary is clean: swap Gemini for OpenAI by editing `extractor.py` alone. All validation logic is unit-tested without any API key.

---

## Setup

```bash
git clone https://github.com/<you>/bad-deed-validator.git
cd bad-deed-validator
pip install -r requirements.txt
cp .env.example .env          # add GEMINI_API_KEY
```

## Usage

```bash
# Run on the built-in sample (calls Gemini)
python main.py --json

# Run on a custom OCR file
python main.py --input samples/bad_dates.txt --json
python main.py --input samples/bad_amount.txt --json

# Skip the LLM (uses hardcoded fixture)
python main.py --mock --json

# Run tests (no API key needed)
pytest tests/ -v
```

## Sample files

| File | What it exercises |
|------|------------------|
| `samples/valid_deed.txt` | Clean document — PASS |
| `samples/bad_dates.txt` | Recorded 10 days before signed |
| `samples/bad_amount.txt` | $2M numeric vs $1.8M in words |
