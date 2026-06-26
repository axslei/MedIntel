"""
MedIntel — Admin router (A9 task)
POST /api/admin/ingest           — Upload + ingest a file
POST /api/admin/ingest/web       — Trigger web scraping
GET  /api/admin/unmatched        — List unmatched queue
POST /api/admin/unmatched/{id}/resolve — Manually assign service_id
GET  /api/admin/ingest-logs      — Ingest history
"""

import os
import json
import shutil
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import UnmatchedQueue, Price, IngestLog, Service
from ..ingest.registry import ingest_file, ingest_web_source

router = APIRouter(prefix="/api/admin", tags=["admin"])

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ─────────────────────────────────────────────
# A9: File ingest endpoint (drag-and-drop)
# ─────────────────────────────────────────────
@router.post("/ingest")
async def ingest_document(
    file: UploadFile = File(...),
    clinic_id: str = Form(...),
    source_year: int = Form(2026),
    db: Session = Depends(get_db),
):
    """
    Upload and ingest a document file (PDF/Excel/Word).
    Supports drag-and-drop from the admin UI.
    """
    allowed_extensions = {".pdf", ".xlsx", ".xls", ".docx", ".doc"}
    ext = os.path.splitext(file.filename or "")[1].lower()

    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {ext}. Allowed: {', '.join(allowed_extensions)}"
        )

    # Save file
    safe_name = f"{clinic_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"
    filepath = os.path.join(UPLOAD_DIR, safe_name)

    with open(filepath, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Run ingest
    result = ingest_file(filepath, clinic_id, source_year, db=db)

    return {
        "status": result.status,
        "filename": safe_name,
        "clinic_id": clinic_id,
        "source_year": source_year,
        "records_added": result.records_added,
        "records_skipped": result.records_skipped,
        "unmatched_count": result.unmatched_count,
        "errors": result.errors[:10],
        "duration_ms": result.duration_ms,
    }


# ─────────────────────────────────────────────
# Web scraper trigger
# ─────────────────────────────────────────────
@router.post("/ingest/web")
async def ingest_from_web(
    source: str = Form("invitro"),
    clinic_id: str = Form("invitro_kz"),
    db: Session = Depends(get_db),
):
    """
    Trigger a web scraper and ingest results.
    """
    result = ingest_web_source(source, clinic_id, db=db)
    return {
        "status": result.status,
        "source": source,
        "clinic_id": clinic_id,
        "records_added": result.records_added,
        "records_skipped": result.records_skipped,
        "unmatched_count": result.unmatched_count,
        "errors": result.errors[:10],
        "duration_ms": result.duration_ms,
    }


# ─────────────────────────────────────────────
# Unmatched queue management
# ─────────────────────────────────────────────
@router.get("/unmatched")
async def list_unmatched(
    status: str = Query("pending"),
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    """List unmatched queue items for manual review."""
    items = (
        db.query(UnmatchedQueue)
        .filter(UnmatchedQueue.status == status)
        .order_by(UnmatchedQueue.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": item.id,
            "service_name_raw": item.service_name_raw,
            "clinic_id": item.clinic_id,
            "price_kzt": item.price_kzt,
            "source_file": item.source_file,
            "suggested_matches": json.loads(item.suggested_matches) if item.suggested_matches else [],
            "status": item.status,
            "created_at": item.created_at.isoformat() if item.created_at else None,
        }
        for item in items
    ]


@router.post("/unmatched/{item_id}/resolve")
async def resolve_unmatched(
    item_id: int,
    service_id: str = Form(...),
    db: Session = Depends(get_db),
):
    """
    Manually assign a service_id to an unmatched queue item.
    Creates a price record and marks item as resolved.
    """
    item = db.query(UnmatchedQueue).filter(UnmatchedQueue.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Queue item not found")

    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    # Create price record
    price = Price(
        service_id=service_id,
        clinic_id=item.clinic_id,
        price_kzt=item.price_kzt or 0,
        source_type="document",
        source_file=item.source_file,
        match_score=100.0,
        match_method="manual",
        raw_name=item.service_name_raw,
    )
    db.add(price)

    # Update queue item
    item.status = "resolved"
    item.resolved_service_id = service_id
    item.resolved_at = datetime.now()
    db.commit()

    return {
        "status": "resolved",
        "item_id": item_id,
        "service_id": service_id,
        "service_name": service.name_ru,
    }


@router.post("/unmatched/{item_id}/ignore")
async def ignore_unmatched(item_id: int, db: Session = Depends(get_db)):
    """Mark an unmatched item as ignored (not a medical service)."""
    item = db.query(UnmatchedQueue).filter(UnmatchedQueue.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Queue item not found")
    item.status = "ignored"
    item.resolved_at = datetime.now()
    db.commit()
    return {"status": "ignored", "item_id": item_id}


# ─────────────────────────────────────────────
# Ingest logs
# ─────────────────────────────────────────────
@router.get("/ingest-logs")
async def get_ingest_logs(
    limit: int = Query(20, le=100),
    db: Session = Depends(get_db),
):
    """Return recent ingest log entries."""
    logs = (
        db.query(IngestLog)
        .order_by(IngestLog.started_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": log.id,
            "source": log.source,
            "clinic_id": log.clinic_id,
            "source_type": log.source_type,
            "status": log.status,
            "records_added": log.records_added,
            "records_skipped": log.records_skipped,
            "unmatched_count": log.unmatched_count,
            "errors": json.loads(log.errors) if log.errors else [],
            "duration_ms": log.duration_ms,
            "started_at": log.started_at.isoformat() if log.started_at else None,
            "finished_at": log.finished_at.isoformat() if log.finished_at else None,
        }
        for log in logs
    ]
