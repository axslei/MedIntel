"""
MedIntel — PDF parser (A6 task)
Strategy: pdfplumber table extraction first, regex on text fallback.
"""

import re
from typing import Iterator


# Price regex: match "Service name ... 1 200" or "Service name 1200₸"
PRICE_LINE_RE = re.compile(
    r"^(.{5,150?}?)\s+([\d][\d\s]{1,9})\s*(?:₸|тенге|тг|KZT)?",
    re.MULTILINE | re.IGNORECASE,
)

MIN_PRICE = 100
MAX_PRICE = 5_000_000


def _clean_price(s: str) -> float | None:
    s = s.replace("\xa0", "").replace(" ", "").replace(",", ".")
    s = re.sub(r"[^\d.]", "", s)
    try:
        v = float(s)
        return v if MIN_PRICE <= v <= MAX_PRICE else None
    except ValueError:
        return None


def _is_section_header(text: str) -> bool:
    """Detect rows that are section headings, not service names."""
    text = text.strip()
    if len(text) < 3:
        return True
    # All uppercase or ends with colon → header
    if text.isupper() and len(text) > 4:
        return True
    if text.endswith(":"):
        return True
    # Contains no letters
    if not any(c.isalpha() for c in text):
        return True
    return False


def parse_pdf(filepath: str, clinic_id: str, source_year: int = 2026):
    """
    Parse a PDF price list.
    First tries table extraction per page, then falls back to regex on text.
    """
    try:
        import pdfplumber
    except ImportError:
        return

    from .registry import RawRecord

    try:
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                # Strategy 1: table extraction
                tables = page.extract_tables()
                if tables:
                    for table in tables:
                        yield from _parse_table(table, clinic_id, source_year, filepath)
                else:
                    # Strategy 2: regex on raw text
                    text = page.extract_text() or ""
                    yield from _parse_text(text, clinic_id, source_year, filepath)
    except Exception as e:
        # Graceful degradation — caller logs the error
        return


def _parse_table(table: list[list], clinic_id: str, source_year: int, filepath: str):
    """
    Parse a pdfplumber table (list of rows, each row is list of cell strings).
    Auto-detect name/price columns.
    """
    from .registry import RawRecord

    if not table or len(table) < 2:
        return

    # Find header row (first row) to identify columns
    header = [str(c).lower() if c else "" for c in table[0]]

    name_col = next(
        (i for i, h in enumerate(header)
         if any(kw in h for kw in ["наименование", "услуг", "название", "анализ", "service"])),
        0,
    )
    price_col = next(
        (i for i, h in enumerate(header)
         if any(kw in h for kw in ["цена", "стоимость", "прайс", "тариф", "price"])),
        1,
    )

    for row in table[1:]:
        if not row or len(row) <= max(name_col, price_col):
            continue

        raw_name = row[name_col]
        raw_price = row[price_col]

        if not raw_name:
            continue

        name_str = str(raw_name).strip()
        if _is_section_header(name_str):
            continue

        price = _clean_price(str(raw_price) if raw_price else "")
        if price is None:
            continue

        yield RawRecord(
            service_name_raw=name_str,
            price_kzt=price,
            source_file=filepath,
            clinic_id=clinic_id,
            source_year=source_year,
            source_type="document",
        )


def _parse_text(text: str, clinic_id: str, source_year: int, filepath: str):
    """
    Regex-based fallback for PDF pages without clear table structure.
    Looks for lines matching: 'service name  1 200' pattern.
    """
    from .registry import RawRecord

    lines = text.splitlines()
    for line in lines:
        line = line.strip()
        if len(line) < 5:
            continue

        # Try splitting last token as price
        parts = line.rsplit(None, 1)
        if len(parts) == 2:
            candidate_price = _clean_price(parts[1])
            if candidate_price is not None:
                name_str = parts[0].strip().rstrip(".")
                if not _is_section_header(name_str) and len(name_str) > 3:
                    yield RawRecord(
                        service_name_raw=name_str,
                        price_kzt=candidate_price,
                        source_file=filepath,
                        clinic_id=clinic_id,
                        source_year=source_year,
                        source_type="document",
                    )
