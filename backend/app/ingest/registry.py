"""
MedIntel — Ingest plugin registry
All parsers register here. One source fails → others continue.
"""

import os
import time
import json
import hashlib
from datetime import datetime
from pathlib import Path
from dataclasses import dataclass, field
from typing import Iterator

from sqlalchemy.orm import Session

from ..models import Price, PriceHistory, RawDocument, IngestLog, Clinic
from ..normalize import load_service_cache, normalize, add_to_unmatched_queue
from ..database import db_session


@dataclass
class RawRecord:
    service_name_raw: str
    price_kzt: float
    source_file: str
    clinic_id: str
    source_year: int = 2026
    source_type: str = "document"
    source_url: str | None = None
    raw_text: str | None = None


@dataclass
class IngestResult:
    source: str
    clinic_id: str
    records_added: int = 0
    records_skipped: int = 0
    unmatched_count: int = 0
    errors: list[str] = field(default_factory=list)
    duration_ms: int = 0
    status: str = "success"


# ─────────────────────────────────────────────
# Parser imports (lazy — only fails if lib missing)
# ─────────────────────────────────────────────
def _get_excel_parser():
    from .excel import parse_excel
    return parse_excel

def _get_pdf_parser():
    from .pdf import parse_pdf
    return parse_pdf

def _get_word_parser():
    from .word import parse_word
    return parse_word

def _get_invitro_scraper():
    from ..scrapers.invitro import scrape_invitro
    return scrape_invitro


PARSER_MAP = {
    ".xlsx": _get_excel_parser,
    ".xls":  _get_excel_parser,
    ".pdf":  _get_pdf_parser,
    ".docx": _get_word_parser,
    ".doc":  _get_word_parser,
}

WEB_SOURCES = {
    "invitro": _get_invitro_scraper,
}


# ─────────────────────────────────────────────
# Core ingest function
# ─────────────────────────────────────────────
def ingest_file(
    filepath: str,
    clinic_id: str,
    source_year: int = 2026,
    db: Session | None = None,
) -> IngestResult:
    """Ingest a single document file into the database."""

    start = time.time()
    result = IngestResult(source=filepath, clinic_id=clinic_id)
    ext = Path(filepath).suffix.lower()

    if ext not in PARSER_MAP:
        result.status = "error"
        result.errors.append(f"Unsupported file extension: {ext}")
        return result

    try:
        parser_factory = PARSER_MAP[ext]
        parser = parser_factory()
        records = list(parser(filepath, clinic_id, source_year))
    except Exception as e:
        result.status = "error"
        result.errors.append(f"Parser error: {e}")
        return result

    def _do_ingest(db: Session):
        load_service_cache(db)

        # Save raw document
        try:
            raw_text = _extract_raw_text(filepath)
            file_hash = hashlib.md5(Path(filepath).read_bytes()).hexdigest()
            raw_doc = RawDocument(
                filename=os.path.basename(filepath),
                clinic_id=clinic_id,
                extracted_text=raw_text[:50000] if raw_text else None,
                file_hash=file_hash,
                parser_version="1.0",
                records_extracted=len(records),
            )
            db.add(raw_doc)
        except Exception as e:
            result.errors.append(f"Raw doc save warning: {e}")

        for rec in records:
            try:
                match = normalize(rec.service_name_raw)

                if match.method == "unmatched":
                    add_to_unmatched_queue(
                        db, rec.service_name_raw, clinic_id,
                        rec.price_kzt, filepath
                    )
                    result.unmatched_count += 1
                    result.records_skipped += 1
                    continue

                # Check if this is a history record (older year)
                if source_year < 2026:
                    hist = PriceHistory(
                        service_id=match.service_id,
                        clinic_id=clinic_id,
                        price_kzt=rec.price_kzt,
                        effective_date=datetime(source_year, 1, 1),
                        source_year=source_year,
                        source_file=os.path.basename(filepath),
                        source_type=rec.source_type,
                    )
                    db.add(hist)
                else:
                    # Upsert current price (replace if exists)
                    existing = db.query(Price).filter_by(
                        service_id=match.service_id,
                        clinic_id=clinic_id,
                    ).first()

                    if existing:
                        existing.price_kzt = rec.price_kzt
                        existing.parsed_at = datetime.now()
                        existing.match_score = match.score
                        existing.match_method = match.method
                        existing.raw_name = rec.service_name_raw
                        existing.source_file = os.path.basename(filepath)
                        existing.source_year = source_year
                    else:
                        price = Price(
                            service_id=match.service_id,
                            clinic_id=clinic_id,
                            price_kzt=rec.price_kzt,
                            source_type=rec.source_type,
                            source_file=os.path.basename(filepath),
                            source_url=rec.source_url,
                            source_year=source_year,
                            match_score=match.score,
                            match_method=match.method,
                            raw_name=rec.service_name_raw,
                        )
                        db.add(price)

                result.records_added += 1

            except Exception as e:
                result.errors.append(f"Row error [{rec.service_name_raw[:40]}]: {e}")
                result.records_skipped += 1

    if db is not None:
        _do_ingest(db)
        db.commit()
    else:
        with db_session() as session:
            _do_ingest(session)

    result.duration_ms = int((time.time() - start) * 1000)
    if result.errors and result.records_added == 0:
        result.status = "error"
    elif result.errors:
        result.status = "partial"

    # Write ingest log
    _save_log(result)
    return result


def ingest_web_source(
    source_name: str,
    clinic_id: str,
    db: Session | None = None,
) -> IngestResult:
    """Ingest from a web scraper."""
    start = time.time()
    result = IngestResult(source=source_name, clinic_id=clinic_id)

    if source_name not in WEB_SOURCES:
        result.status = "error"
        result.errors.append(f"Unknown web source: {source_name}")
        return result

    try:
        scraper_factory = WEB_SOURCES[source_name]
        scraper = scraper_factory()
        records = list(scraper())
    except Exception as e:
        result.status = "error"
        result.errors.append(f"Scraper error: {e}")
        return result

    def _do_ingest(db: Session):
        load_service_cache(db)
        for rec in records:
            try:
                match = normalize(rec.service_name_raw)
                if match.method == "unmatched":
                    add_to_unmatched_queue(db, rec.service_name_raw, clinic_id, rec.price_kzt, source_name)
                    result.unmatched_count += 1
                    result.records_skipped += 1
                    continue

                existing = db.query(Price).filter_by(service_id=match.service_id, clinic_id=clinic_id).first()
                if existing:
                    existing.price_kzt = rec.price_kzt
                    existing.parsed_at = datetime.now()
                    existing.source_type = "web"
                    existing.source_url = rec.source_url
                else:
                    price = Price(
                        service_id=match.service_id,
                        clinic_id=clinic_id,
                        price_kzt=rec.price_kzt,
                        source_type="web",
                        source_url=rec.source_url,
                        match_score=match.score,
                        match_method=match.method,
                        raw_name=rec.service_name_raw,
                    )
                    db.add(price)
                result.records_added += 1
            except Exception as e:
                result.errors.append(str(e))
                result.records_skipped += 1

    if db is not None:
        _do_ingest(db)
        db.commit()
    else:
        with db_session() as session:
            _do_ingest(session)

    result.duration_ms = int((time.time() - start) * 1000)
    if result.errors and result.records_added == 0:
        result.status = "error"
    elif result.errors:
        result.status = "partial"
    _save_log(result)
    return result


def _extract_raw_text(filepath: str) -> str | None:
    """Best-effort raw text extraction for raw_documents table."""
    ext = Path(filepath).suffix.lower()
    try:
        if ext in (".xlsx", ".xls"):
            import openpyxl
            wb = openpyxl.load_workbook(filepath, data_only=True)
            lines = []
            for ws in wb.worksheets:
                for row in ws.iter_rows(values_only=True):
                    line = " | ".join(str(c) for c in row if c is not None)
                    if line.strip():
                        lines.append(line)
            return "\n".join(lines)
        elif ext == ".pdf":
            import pdfplumber
            with pdfplumber.open(filepath) as pdf:
                return "\n".join(p.extract_text() or "" for p in pdf.pages)
        elif ext in (".docx", ".doc"):
            from docx import Document
            doc = Document(filepath)
            return "\n".join(p.text for p in doc.paragraphs)
    except Exception:
        pass
    return None


def _save_log(result: IngestResult):
    """Persist ingest result to ingest_logs table."""
    try:
        with db_session() as db:
            log = IngestLog(
                source=result.source,
                clinic_id=result.clinic_id,
                source_type="web" if result.source in WEB_SOURCES else "document",
                status=result.status,
                records_added=result.records_added,
                records_skipped=result.records_skipped,
                unmatched_count=result.unmatched_count,
                errors=json.dumps(result.errors[:20], ensure_ascii=False),
                duration_ms=result.duration_ms,
                finished_at=datetime.now(),
            )
            db.add(log)
    except Exception:
        pass  # logging failure should not break the main flow
