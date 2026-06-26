"""
MedIntel — Excel parser (A3 task)
Handles .xlsx and .xls with per-clinic config.
"""

import re
from typing import Iterator

# Per-clinic header config: header_row (1-indexed), name_col (0-indexed), price_col (0-indexed)
# Structure for Clinic 6: Row 13 = col headers, data from row 14
# Columns: 0=№, 1=KOD, 2=Название, 3=Специальность, 4=Тариф(цена), 5..=prices per category
CLINIC_CONFIGS: dict[str, dict] = {
    # Clinic 6: 12 cols, header at row 13, name=col2, price=col4
    "clinic_06": {"header_row": 13, "name_col": 2, "price_col": 5},
    # Clinic 7: similar structure (XLS), will be auto-detected
    "clinic_07": {"header_row": 13, "name_col": 2, "price_col": 4},
    # Clinic 8: similar structure
    "clinic_08": {"header_row": 13, "name_col": 2, "price_col": 4},
    # Default fallback
    "_default":  {"header_row": 1, "name_col": 0, "price_col": 1},
}


def _clean_price(val) -> float | None:
    """Convert raw price value to float. Handles '1 200', '1200₸', '1 200 тг'."""
    if val is None:
        return None
    s = str(val).replace("\xa0", " ").replace(" ", "")
    s = re.sub(r"[₸тенгтгKk].*$", "", s, flags=re.IGNORECASE)
    s = re.sub(r"[^\d.]", "", s)
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _detect_header_row(ws, max_scan: int = 10) -> dict:
    """
    Auto-detect header row and column positions.
    Looks for row containing both 'наименование'/'услуг' and 'цена'/'стоимость'.
    """
    for row_idx, row in enumerate(ws.iter_rows(min_row=1, max_row=max_scan, values_only=True), start=1):
        row_lower = [str(c).lower() if c else "" for c in row]
        name_col = next(
            (i for i, c in enumerate(row_lower) if any(kw in c for kw in ["наименование", "услуг", "название"])),
            None
        )
        price_col = next(
            (i for i, c in enumerate(row_lower) if any(kw in c for kw in ["цена", "стоимость", "прайс", "тарифы"])),
            None
        )
        if name_col is not None and price_col is not None:
            return {"header_row": row_idx, "name_col": name_col, "price_col": price_col}
    return {"header_row": 1, "name_col": 0, "price_col": 1}


def parse_excel(filepath: str, clinic_id: str, source_year: int = 2026):
    """
    Parse an Excel file and yield RawRecord-compatible dicts.
    Tries per-clinic config first, falls back to auto-detect.
    """
    try:
        import openpyxl
        wb = openpyxl.load_workbook(filepath, data_only=True)
    except Exception:
        # Fallback to xlrd for old .xls
        yield from _parse_xls(filepath, clinic_id, source_year)
        return

    # Use the first non-empty sheet, or the one most likely to be a price list
    target_ws = None
    for ws in wb.worksheets:
        if ws.max_row > 5:
            target_ws = ws
            break
    if target_ws is None:
        target_ws = wb.active

    cfg = CLINIC_CONFIGS.get(clinic_id, None)
    if cfg is None:
        cfg = _detect_header_row(target_ws)

    header_row = cfg["header_row"]
    name_col = cfg["name_col"]
    price_col = cfg["price_col"]

    from .registry import RawRecord

    for row in target_ws.iter_rows(min_row=header_row + 1, values_only=True):
        if not row or len(row) <= max(name_col, price_col):
            continue

        raw_name = row[name_col]
        raw_price = row[price_col]

        if not raw_name:
            continue

        name_str = str(raw_name).strip()
        # Skip section headers (all caps, no price)
        if len(name_str) < 3 or name_str.isupper() and not raw_price:
            continue

        price = _clean_price(raw_price)
        if price is None or price <= 0:
            continue

        yield RawRecord(
            service_name_raw=name_str,
            price_kzt=price,
            source_file=filepath,
            clinic_id=clinic_id,
            source_year=source_year,
            source_type="document",
        )


def _parse_xls(filepath: str, clinic_id: str, source_year: int):
    """Fallback parser for legacy .xls files using xlrd."""
    try:
        import xlrd
    except ImportError:
        return

    try:
        wb = xlrd.open_workbook(filepath)
        ws = wb.sheet_by_index(0)
    except Exception:
        return

    from .registry import RawRecord

    cfg = CLINIC_CONFIGS.get(clinic_id, {"header_row": 1, "name_col": 0, "price_col": 1})
    header_row = cfg["header_row"]
    name_col = cfg["name_col"]
    price_col = cfg["price_col"]

    for row_idx in range(header_row, ws.nrows):
        row = ws.row_values(row_idx)
        if not row or len(row) <= max(name_col, price_col):
            continue

        raw_name = row[name_col]
        raw_price = row[price_col]

        if not raw_name:
            continue

        name_str = str(raw_name).strip()
        price = _clean_price(raw_price)
        if not name_str or price is None or price <= 0:
            continue

        yield RawRecord(
            service_name_raw=name_str,
            price_kzt=price,
            source_file=filepath,
            clinic_id=clinic_id,
            source_year=source_year,
            source_type="document",
        )
