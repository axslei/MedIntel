"""
MedIntel — Search API router (A5 task)
GET /api/services/suggest?q=...
GET /api/search?service_id=...&city=...
"""

import json
import statistics
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from ..database import get_db
from ..models import Service, Price, Clinic
from ..normalize import _clean, _service_cache, load_service_cache

from rapidfuzz import fuzz, process

router = APIRouter(prefix="/api", tags=["search"])

FRESHNESS_FRESH_DAYS = 7
FRESHNESS_OK_DAYS = 30


def _freshness_label(parsed_at: datetime | None) -> str:
    if parsed_at is None:
        return "unknown"
    age = (datetime.now() - parsed_at).days
    if age <= FRESHNESS_FRESH_DAYS:
        return "fresh"
    elif age <= FRESHNESS_OK_DAYS:
        return "recent"
    else:
        return "stale"


# ─────────────────────────────────────────────
# A5: Suggest endpoint (autocomplete)
# ─────────────────────────────────────────────
@router.get("/services/suggest")
async def suggest_services(
    q: str = Query(..., min_length=1),
    limit: int = Query(10, le=30),
    db: Session = Depends(get_db),
):
    """
    Fast autocomplete for service names.
    Returns top matching services from catalog.
    """
    if not _service_cache:
        load_service_cache(db)

    cleaned = _clean(q)
    choices = {i: e["match_name"] for i, e in enumerate(_service_cache)}

    results = process.extract(
        cleaned,
        choices,
        scorer=fuzz.token_set_ratio,
        limit=limit * 3,  # over-fetch to deduplicate
        score_cutoff=40,
    )

    # Deduplicate by service_id, take highest score
    seen: dict[str, float] = {}
    for _text, score, idx in results:
        entry = _service_cache[idx]
        sid = entry["service_id"]
        if sid not in seen or seen[sid] < score:
            seen[sid] = score

    # Load full service details for top results
    top_ids = sorted(seen, key=lambda k: seen[k], reverse=True)[:limit]
    services = db.query(Service).filter(Service.id.in_(top_ids)).all()

    # Order by match score
    svc_map = {s.id: s for s in services}
    ordered = [svc_map[sid] for sid in top_ids if sid in svc_map]

    return [
        {
            "id": svc.id,
            "name_ru": svc.name_ru,
            "category": svc.category,
            "specialty": svc.specialty,
            "score": round(seen[svc.id], 1),
        }
        for svc in ordered
    ]


# ─────────────────────────────────────────────
# A5: Search endpoint
# ─────────────────────────────────────────────
@router.get("/search")
async def search_prices(
    service_id: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    city: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    sort_by: str = Query("price", regex="^(price|date|score)$"),
    freshness: str = Query("all", regex="^(all|fresh|recent)$"),
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    """
    Search prices for a given service.
    Returns list of clinics with prices, match scores, freshness.
    """
    # Resolve service_id from q if not provided
    if not service_id and q:
        if not _service_cache:
            load_service_cache(db)
        suggestions = await suggest_services(q=q, limit=1, db=db)
        if suggestions:
            service_id = suggestions[0]["id"]

    if not service_id:
        return {"service": None, "results": [], "stats": {}}

    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        return {"service": None, "results": [], "stats": {}}

    query = (
        db.query(Price, Clinic)
        .join(Clinic, Price.clinic_id == Clinic.clinic_id)
        .filter(Price.service_id == service_id)
    )

    if city:
        query = query.filter(Clinic.city.ilike(f"%{city}%"))
    if min_price:
        query = query.filter(Price.price_kzt >= min_price)
    if max_price:
        query = query.filter(Price.price_kzt <= max_price)

    # Freshness filter
    if freshness == "fresh":
        cutoff = datetime.now() - timedelta(days=FRESHNESS_FRESH_DAYS)
        query = query.filter(Price.parsed_at >= cutoff)
    elif freshness == "recent":
        cutoff = datetime.now() - timedelta(days=FRESHNESS_OK_DAYS)
        query = query.filter(Price.parsed_at >= cutoff)

    raw_rows = query.all()

    # Deduplicate by clinic_id (keep lowest price)
    best_prices = {}
    for price, clinic in raw_rows:
        cid = clinic.clinic_id
        if cid not in best_prices or price.price_kzt < best_prices[cid][0].price_kzt:
            best_prices[cid] = (price, clinic)

    deduped_rows = list(best_prices.values())

    # Apply sorting in python since we aggregated
    if sort_by == "price":
        deduped_rows.sort(key=lambda x: x[0].price_kzt)
    elif sort_by == "date":
        deduped_rows.sort(key=lambda x: x[0].parsed_at or datetime.min, reverse=True)
    elif sort_by == "score":
        deduped_rows.sort(key=lambda x: x[0].match_score or 0, reverse=True)

    rows = deduped_rows[:limit]

    prices_list = [row[0].price_kzt for row in rows]

    results = []
    for price, clinic in rows:
        results.append({
            "clinic_id": clinic.clinic_id,
            "clinic_name": clinic.name,
            "city": clinic.city,
            "address": clinic.address,
            "phone": clinic.phone,
            "lat": clinic.lat,
            "lon": clinic.lon,
            "price_kzt": price.price_kzt,
            "raw_name": price.raw_name,
            "match_score": round(price.match_score or 0, 1),
            "match_method": price.match_method,
            "source_type": price.source_type,
            "source_file": price.source_file,
            "source_year": price.source_year,
            "parsed_at": price.parsed_at.isoformat() if price.parsed_at else None,
            "freshness": _freshness_label(price.parsed_at),
        })

    # Compute stats
    stats = {}
    if prices_list:
        stats = {
            "count": len(prices_list),
            "min": min(prices_list),
            "max": max(prices_list),
            "median": statistics.median(prices_list),
            "spread_kzt": max(prices_list) - min(prices_list),
            "spread_pct": round((max(prices_list) - min(prices_list)) / min(prices_list) * 100, 1) if min(prices_list) > 0 else 0,
        }
        median_val = stats["median"]
        for r in results:
            r["savings_vs_median"] = round(median_val - r["price_kzt"], 0)
            r["is_cheapest"] = (r["price_kzt"] == stats["min"])

    return {
        "service": {
            "id": service.id,
            "name_ru": service.name_ru,
            "category": service.category,
            "specialty": service.specialty,
        },
        "results": results,
        "stats": stats,
    }
