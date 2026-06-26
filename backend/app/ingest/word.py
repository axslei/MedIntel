"""
MedIntel — Word (.docx) parser (A6 task)
Reads price tables from Word documents (Клиника 1 2024, etc.)
"""

import re
from typing import Iterator

MIN_PRICE = 100
MAX_PRICE = 5_000_000


def _clean_price(val) -> float | None:
    if val is None:
        return None
    s = str(val).replace("\xa0", "").replace(" ", "").replace(",", ".")
    s = re.sub(r"[₸тенгTGkKg]", "", s, flags=re.IGNORECASE)
    s = re.sub(r"[^\d.]", "", s)
    if not s:
        return None
    try:
        v = float(s)
        return v if MIN_PRICE <= v <= MAX_PRICE else None
    except ValueError:
        return None


def _is_header(text: str) -> bool:
    t = text.strip()
    if not t or len(t) < 2:
        return True
    if not any(c.isalpha() for c in t):
        return True
    return False


def parse_word(filepath: str, clinic_id: str, source_year: int = 2026):
    """
    Parse a .docx file for price data.
    Strategy 1: look for tables in doc.tables
    Strategy 2: parse paragraphs with a price-pattern regex
    """
    try:
        from docx import Document
    except ImportError:
        return

    from .registry import RawRecord

    try:
        doc = Document(filepath)
    except Exception:
        return

    found_any = False

    # Strategy 1: Tables
    for table in doc.tables:
        rows = table.rows
        if len(rows) < 2:
            continue

        # Detect columns from header row
        header_cells = [cell.text.lower().strip() for cell in rows[0].cells]
        name_col = next(
            (i for i, h in enumerate(header_cells)
             if any(kw in h for kw in ["наименование", "услуг", "название", "анализ"])),
            0,
        )
        price_col = next(
            (i for i, h in enumerate(header_cells)
             if any(kw in h for kw in ["цена", "стоимость", "прайс", "тариф"])),
            1,
        )

        for row in rows[1:]:
            cells = row.cells
            if len(cells) <= max(name_col, price_col):
                continue

            raw_name = cells[name_col].text.strip()
            raw_price_text = cells[price_col].text.strip()

            if not raw_name or _is_header(raw_name):
                continue

            price = _clean_price(raw_price_text)
            if price is None:
                continue

            found_any = True
            yield RawRecord(
                service_name_raw=raw_name,
                price_kzt=price,
                source_file=filepath,
                clinic_id=clinic_id,
                source_year=source_year,
                source_type="document",
            )

    if found_any:
        return

    # Strategy 2: Paragraph text fallback (tab-separated or dotted lines)
    price_re = re.compile(r"^(.{5,150}?)\s{2,}([\d][\d\s,.]{1,9})\s*(?:₸|тенге|тг)?$")
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        m = price_re.match(text)
        if m:
            name_str = m.group(1).strip().rstrip(".")
            price = _clean_price(m.group(2))
            if price and not _is_header(name_str):
                yield RawRecord(
                    service_name_raw=name_str,
                    price_kzt=price,
                    source_file=filepath,
                    clinic_id=clinic_id,
                    source_year=source_year,
                    source_type="document",
                )
