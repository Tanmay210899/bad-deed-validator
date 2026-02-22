"""
Stage 1 — LLM Extraction.

All LLM (Gemini) interaction is isolated in this module.
To swap providers, only this file needs to change.
"""

from __future__ import annotations

from google import genai
from google.genai import types

from config import GEMINI_API_KEY, GEMINI_MODEL
from models import RawDeedData

# ── System prompt ────────────────────────────────────────────────────────────

SYSTEM_INSTRUCTION = """You are a precise document-field extractor for legal deed recordings.

RULES:
1. Extract every field EXACTLY as it appears in the source text.
2. Do NOT correct, normalise, or "fix" any value — abbreviations, spacing
   quirks, and apparent errors must be preserved verbatim.
3. For county_raw: return only the county portion (e.g. "S. Clara"), not the state.
4. For dates: convert to ISO YYYY-MM-DD format, but do NOT reorder or adjust dates.
5. For amount_numeric: strip the dollar sign and commas, return a float.
6. For amount_words: return the full written-out phrase including "Dollars" if present.
7. If a field is missing or unreadable, return an empty string (for strings) or 0 (for numbers).
"""


def extract_deed_data(ocr_text: str) -> RawDeedData:
    """
    Send raw OCR text to Gemini and get back a structured RawDeedData object.

    Uses JSON-mode with a Pydantic response schema so the model is forced
    to return exactly the fields we expect.
    """
    if not GEMINI_API_KEY:
        raise EnvironmentError(
            "GEMINI_API_KEY is not set. "
            "Copy .env.example to .env and add your key."
        )

    client = genai.Client(api_key=GEMINI_API_KEY)

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=f"Extract the fields from this OCR text:\n\n{ocr_text}",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            response_mime_type="application/json",
            response_schema=RawDeedData,
            temperature=0,
        ),
    )

    # Parse the JSON response into our Pydantic model
    return RawDeedData.model_validate_json(response.text)
