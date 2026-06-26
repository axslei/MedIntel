"""
MedIntel — Stats & Coverage API (A8 task)
GET /api/stats/coverage     — Coverage dashboard data
GET /api/clinics             — All clinics list
GET /api/clinics/{clinic_id} — Single clinic details
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, distinct

from ..database import get_db
from ..models import Service, Price, Clinic, IngestLog, UnmatchedQueue

router = APIRouter(prefix="/api", tags=["stats"])


@router.get("/stats/coverage")
async def coverage_stats(db: Session = Depends(get_db)):
    """
    Platform metrics for Coverage Dashboard.
    Shows total data volumes, match quality, source breakdown.
    """
    total_prices = db.query(func.count(Price.id)).scalar() or 0
    total_clinics = db.query(func.count(distinct(Price.clinic_id))).scalar() or 0
    total_services_matched = db.query(func.count(distinct(Price.service_id))).scalar() or 0
    total_services_catalog = db.query(func.count(Service.id)).scalar() or 0

    match_rate = round(total_services_matched / total_services_catalog * 100, 1) if total_services_catalog > 0 else 0

    unmatched_pending = db.query(func.count(UnmatchedQueue.id)).filter(
        UnmatchedQueue.status == "pending"
    ).scalar() or 0

    # City breakdown
    city_rows = (
        db.query(Clinic.city, func.count(distinct(Price.id)).label("price_count"))
        .join(Price, Clinic.clinic_id == Price.clinic_id)
        .group_by(Clinic.city)
        .all()
    )
    cities = {row[0] or "Не указан": row[1] for row in city_rows}

    # Source type breakdown
    doc_count = db.query(func.count(Price.id)).filter(Price.source_type == "document").scalar() or 0
    web_count = db.query(func.count(Price.id)).filter(Price.source_type == "web").scalar() or 0

    # Category breakdown (prices by category)
    category_rows = (
        db.query(Service.category, func.count(Price.id).label("cnt"))
        .join(Price, Service.id == Price.service_id)
        .group_by(Service.category)
        .all()
    )
    categories = {row[0] or "Прочее": row[1] for row in category_rows}

    # Recent ingest logs
    recent_logs = (
        db.query(IngestLog)
        .order_by(IngestLog.started_at.desc())
        .limit(5)
        .all()
    )
    ingest_history = [
        {
            "source": log.source,
            "status": log.status,
            "records_added": log.records_added,
            "duration_ms": log.duration_ms,
            "started_at": log.started_at.isoformat() if log.started_at else None,
        }
        for log in recent_logs
    ]

    # Average match score
    avg_score_row = db.query(func.avg(Price.match_score)).filter(Price.match_score.isnot(None)).scalar()
    avg_match_score = round(float(avg_score_row), 1) if avg_score_row else 0

    return {
        "total_prices": total_prices,
        "clinics": total_clinics,
        "cities": len(cities),
        "city_breakdown": cities,
        "services_in_catalog": total_services_catalog,
        "services_matched": total_services_matched,
        "match_rate_pct": match_rate,
        "avg_match_score": avg_match_score,
        "unmatched_pending": unmatched_pending,
        "sources": {
            "document": doc_count,
            "web": web_count,
        },
        "categories": categories,
        "recent_ingest": ingest_history,
    }


@router.get("/clinics")
async def list_clinics(
    city: str = Query(None),
    db: Session = Depends(get_db),
):
    """All clinics with their price counts."""
    query = db.query(Clinic)
    if city:
        query = query.filter(Clinic.city.ilike(f"%{city}%"))
    clinics = query.all()

    # Get price count per clinic
    price_counts = dict(
        db.query(Price.clinic_id, func.count(Price.id))
        .group_by(Price.clinic_id)
        .all()
    )

    return [
        {
            "clinic_id": c.clinic_id,
            "name": c.name,
            "city": c.city,
            "address": c.address,
            "phone": c.phone,
            "working_hours": c.working_hours,
            "lat": c.lat,
            "lon": c.lon,
            "website": c.website,
            "price_count": price_counts.get(c.clinic_id, 0),
        }
        for c in clinics
    ]


@router.get("/clinics/{clinic_id}")
async def get_clinic(clinic_id: str, db: Session = Depends(get_db)):
    """Single clinic with all its services and prices."""
    clinic = db.query(Clinic).filter(Clinic.clinic_id == clinic_id).first()
    if not clinic:
        return {"error": "Clinic not found"}

    prices = (
        db.query(Price, Service)
        .join(Service, Price.service_id == Service.id)
        .filter(Price.clinic_id == clinic_id)
        .order_by(Service.category, Service.name_ru)
        .all()
    )

    services_by_category: dict[str, list] = {}
    for price, svc in prices:
        cat = svc.category or "Прочее"
        if cat not in services_by_category:
            services_by_category[cat] = []
        services_by_category[cat].append({
            "service_id": svc.id,
            "name_ru": svc.name_ru,
            "price_kzt": price.price_kzt,
            "parsed_at": price.parsed_at.isoformat() if price.parsed_at else None,
            "source_type": price.source_type,
        })

    return {
        "clinic_id": clinic.clinic_id,
        "name": clinic.name,
        "city": clinic.city,
        "address": clinic.address,
        "phone": clinic.phone,
        "working_hours": clinic.working_hours,
        "lat": clinic.lat,
        "lon": clinic.lon,
        "website": clinic.website,
        "services_by_category": services_by_category,
        "total_services": len(prices),
    }
