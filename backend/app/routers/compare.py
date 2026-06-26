"""
MedIntel — Compare API router (A8 task)
GET /api/compare/service/{service_id}   — Price Diff Matrix mode A
GET /api/compare/matrix?category=...    — Price Diff Matrix mode B
GET /api/compare/history/{service_id}   — Price history chart data
"""

import statistics
from typing import Optional

from fastapi import APIRouter, Depends, Query, Path
from sqlalchemy.orm import Session
from sqlalchemy import func

from ..database import get_db
from ..models import Service, Price, PriceHistory, Clinic

router = APIRouter(prefix="/api/compare", tags=["compare"])


# ─────────────────────────────────────────────
# Mode A: single service vs all clinics
# ─────────────────────────────────────────────
@router.get("/service/{service_id}")
async def compare_service(
    service_id: str = Path(...),
    clinic_ids: Optional[str] = Query(None, description="Comma-separated clinic IDs to filter"),
    db: Session = Depends(get_db),
):
    """
    Compare one service across all clinics.
    Returns Price Diff Matrix data: delta vs min, delta%, savings vs median.
    """
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        return {"error": "Service not found"}

    query = (
        db.query(Price, Clinic)
        .join(Clinic, Price.clinic_id == Clinic.clinic_id)
        .filter(Price.service_id == service_id)
        .order_by(Price.price_kzt.asc())
    )

    if clinic_ids:
        ids_list = [c.strip() for c in clinic_ids.split(",")]
        query = query.filter(Clinic.clinic_id.in_(ids_list))

    raw_rows = query.all()
    if not raw_rows:
        return {"service": {"id": service.id, "name_ru": service.name_ru}, "clinics": [], "stats": {}}

    # Deduplicate: keep only the lowest price for each clinic
    seen_clinics = set()
    rows = []
    for row in raw_rows:
        c_id = row[1].clinic_id
        if c_id not in seen_clinics:
            seen_clinics.add(c_id)
            rows.append(row)

    prices = [r[0].price_kzt for r in rows]
    min_price = min(prices)
    max_price = max(prices)
    med_price = statistics.median(prices)

    clinics_data = []
    for price, clinic in rows:
        delta_vs_min = price.price_kzt - min_price
        delta_pct = round(delta_vs_min / min_price * 100, 1) if min_price > 0 else 0
        clinics_data.append({
            "clinic_id": clinic.clinic_id,
            "clinic_name": clinic.name,
            "city": clinic.city,
            "address": clinic.address,
            "price_kzt": price.price_kzt,
            "delta_vs_min": round(delta_vs_min, 0),
            "delta_pct_vs_min": delta_pct,
            "delta_vs_median": round(price.price_kzt - med_price, 0),
            "is_cheapest": price.price_kzt == min_price,
            "is_most_expensive": price.price_kzt == max_price,
            "match_score": round(price.match_score or 0, 1),
            "source_type": price.source_type,
            "source_year": price.source_year,
            "parsed_at": price.parsed_at.isoformat() if price.parsed_at else None,
        })

    spread_kzt = max_price - min_price
    spread_pct = round(spread_kzt / min_price * 100, 1) if min_price > 0 else 0
    savings_vs_median = round(med_price - min_price, 0)
    savings_pct = round(savings_vs_median / med_price * 100, 1) if med_price > 0 else 0

    return {
        "service": {
            "id": service.id,
            "name_ru": service.name_ru,
            "category": service.category,
            "specialty": service.specialty,
        },
        "clinics": clinics_data,
        "stats": {
            "min": min_price,
            "max": max_price,
            "median": med_price,
            "spread_kzt": spread_kzt,
            "spread_pct": spread_pct,
            "savings_vs_median": savings_vs_median,
            "savings_pct": savings_pct,
            "clinic_count": len(clinics_data),
        },
    }


# ─────────────────────────────────────────────
# Mode B: category matrix (services × clinics)
# ─────────────────────────────────────────────
@router.get("/matrix")
async def compare_matrix(
    category: Optional[str] = Query(None),
    service_ids: Optional[str] = Query(None, description="Comma-separated service IDs"),
    clinic_ids: Optional[str] = Query(None, description="Comma-separated clinic IDs"),
    city: Optional[str] = Query(None),
    limit: int = Query(20, le=50),
    db: Session = Depends(get_db),
):
    """
    Price matrix: services × clinics pivot table.
    Each cell = price_kzt or null if clinic doesn't offer the service.
    """
    # Get all relevant clinics
    clinic_query = db.query(Clinic)
    if city:
        clinic_query = clinic_query.filter(Clinic.city.ilike(f"%{city}%"))
    if clinic_ids:
        ids_list = [c.strip() for c in clinic_ids.split(",")]
        clinic_query = clinic_query.filter(Clinic.clinic_id.in_(ids_list))
    all_clinics = clinic_query.all()
    clinic_id_set = {c.clinic_id for c in all_clinics}

    # Get services to show
    svc_query = db.query(Service.id)
    if category:
        svc_query = svc_query.filter(Service.category.ilike(f"%{category}%"))
    if service_ids:
        ids_list = [s.strip() for s in service_ids.split(",")]
        svc_query = svc_query.filter(Service.id.in_(ids_list))

    # Get services that have at least 2 clinic prices (interesting for matrix)
    services_with_prices = (
        db.query(Price.service_id, func.count(Price.clinic_id).label("cnt"))
        .filter(Price.clinic_id.in_(clinic_id_set))
        .filter(Price.service_id.in_(svc_query))
        .group_by(Price.service_id)
        .having(func.count(Price.clinic_id) >= 2)
        .order_by(func.count(Price.clinic_id).desc())
        .limit(limit)
        .all()
    )
    top_service_ids = [row[0] for row in services_with_prices]

    if service_ids:
        # If explicit service_ids given, use those
        top_service_ids = [s.strip() for s in service_ids.split(",")][:limit]

    services = db.query(Service).filter(Service.id.in_(top_service_ids)).all()
    svc_map = {s.id: s for s in services}
    services_ordered = [svc_map[sid] for sid in top_service_ids if sid in svc_map]

    # Fetch all prices for these services
    all_prices = (
        db.query(Price)
        .filter(
            Price.service_id.in_(top_service_ids),
            Price.clinic_id.in_(clinic_id_set),
        )
        .all()
    )

    # Build price lookup: (service_id, clinic_id) → price_kzt
    price_lookup: dict[tuple, float] = {}
    for p in all_prices:
        price_lookup[(p.service_id, p.clinic_id)] = p.price_kzt

    # Build matrix rows
    rows = []
    for svc in services_ordered:
        cells = {}
        row_prices = []
        for clinic in all_clinics:
            key = (svc.id, clinic.clinic_id)
            price = price_lookup.get(key)
            cells[clinic.clinic_id] = price
            if price:
                row_prices.append(price)

        if not row_prices:
            continue

        min_p = min(row_prices)
        max_p = max(row_prices)
        spread = max_p - min_p

        rows.append({
            "service_id": svc.id,
            "service_name": svc.name_ru,
            "category": svc.category,
            "cells": cells,  # {clinic_id: price_kzt | null}
            "row_stats": {
                "min": min_p,
                "max": max_p,
                "spread_kzt": spread,
                "spread_pct": round(spread / min_p * 100, 1) if min_p > 0 else 0,
                "clinic_count": len(row_prices),
            },
        })

    # Sort by spread descending (most interesting rows first)
    rows.sort(key=lambda r: r["row_stats"]["spread_kzt"], reverse=True)

    return {
        "clinics": [
            {"clinic_id": c.clinic_id, "name": c.name, "city": c.city}
            for c in all_clinics
        ],
        "rows": rows,
        "meta": {
            "category": category,
            "service_count": len(rows),
            "clinic_count": len(all_clinics),
        },
    }


# ─────────────────────────────────────────────
# Price history chart data (A7)
# ─────────────────────────────────────────────
@router.get("/history/{service_id}")
async def price_history(
    service_id: str = Path(...),
    clinic_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """
    Return price history for charting (2024 → 2026 trend line).
    """
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        return {"error": "Service not found"}

    # Get historical prices
    hist_query = db.query(PriceHistory, Clinic).join(
        Clinic, PriceHistory.clinic_id == Clinic.clinic_id
    ).filter(PriceHistory.service_id == service_id)

    if clinic_id:
        hist_query = hist_query.filter(PriceHistory.clinic_id == clinic_id)

    hist_rows = hist_query.order_by(PriceHistory.source_year.asc()).all()

    # Get current prices (2026)
    curr_query = db.query(Price, Clinic).join(
        Clinic, Price.clinic_id == Clinic.clinic_id
    ).filter(Price.service_id == service_id)

    if clinic_id:
        curr_query = curr_query.filter(Price.clinic_id == clinic_id)

    curr_rows = curr_query.all()

    # Build per-clinic timeline
    timeline: dict[str, dict] = {}

    for hist, clinic in hist_rows:
        cid = clinic.clinic_id
        if cid not in timeline:
            timeline[cid] = {"clinic_name": clinic.name, "city": clinic.city, "points": []}
        timeline[cid]["points"].append({
            "year": hist.source_year,
            "price_kzt": hist.price_kzt,
            "source_type": hist.source_type,
        })

    for price, clinic in curr_rows:
        cid = clinic.clinic_id
        if cid not in timeline:
            timeline[cid] = {"clinic_name": clinic.name, "city": clinic.city, "points": []}
        # Add current year point (2026)
        year = price.source_year or 2026
        if not any(p["year"] == year for p in timeline[cid]["points"]):
            timeline[cid]["points"].append({
                "year": year,
                "price_kzt": price.price_kzt,
                "source_type": price.source_type,
            })

    # Sort points within each clinic
    for cid in timeline:
        timeline[cid]["points"].sort(key=lambda p: p["year"])
        pts = timeline[cid]["points"]
        if len(pts) >= 2:
            delta = pts[-1]["price_kzt"] - pts[0]["price_kzt"]
            delta_pct = round(delta / pts[0]["price_kzt"] * 100, 1) if pts[0]["price_kzt"] > 0 else 0
            timeline[cid]["change_kzt"] = round(delta, 0)
            timeline[cid]["change_pct"] = delta_pct
            timeline[cid]["trend"] = "up" if delta > 0 else ("down" if delta < 0 else "flat")

    return {
        "service": {"id": service.id, "name_ru": service.name_ru},
        "clinics": list(timeline.values()),
        "years_available": sorted(set(
            p["year"]
            for c in timeline.values()
            for p in c["points"]
        )),
    }
