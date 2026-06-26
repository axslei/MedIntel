"""
MedIntel — Normalize service names using RapidFuzz + synonyms
A4 task: normalize.py (RapidFuzz → service_id)
"""

import json
import re
from dataclasses import dataclass
from typing import Optional

from rapidfuzz import fuzz, process
from sqlalchemy.orm import Session

from .models import Service, UnmatchedQueue

FUZZY_THRESHOLD = 85  # score below this → unmatched_queue
TOP_SUGGESTIONS = 3


@dataclass
class MatchResult:
    service_id: Optional[str]
    name_ru: Optional[str]
    score: float  # 0-100
    method: str   # "exact" | "fuzzy" | "unmatched"


# ─────────────────────────────────────────────
# Cache of all services (loaded once per ingest run)
# ─────────────────────────────────────────────
_service_cache: list[dict] = []


def load_service_cache(db: Session) -> None:
    """Load all services + synonyms into memory for fast matching."""
    global _service_cache
    _service_cache.clear()
    for svc in db.query(Service).all():
        names = [svc.name_ru]
        if svc.synonyms:
            try:
                syns = json.loads(svc.synonyms)
                names.extend(syns)
            except Exception:
                pass
        for n in names:
            _service_cache.append({
                "service_id": svc.id,
                "name_ru": svc.name_ru,
                "match_name": _clean(n),
            })


def _clean(text: str) -> str:
    """Normalize text for matching: lowercase, strip punctuation."""
    text = text.lower().strip()
    text = re.sub(r"[«»\"'()\[\]]", "", text)
    text = re.sub(r"\s+", " ", text)
    # common abbreviation expansions
    text = text.replace("оак", "общий анализ крови")
    text = text.replace("бак", "биохимический анализ крови")
    return text


def normalize(raw_name: str) -> MatchResult:
    """
    Try to match raw_name against the service catalog.

    1. Exact match on cleaned name or synonym
    2. RapidFuzz token_set_ratio ≥ 85
    3. Below threshold → unmatched
    """
    if not _service_cache:
        return MatchResult(None, None, 0.0, "unmatched")

    cleaned = _clean(raw_name)

    # 1. Exact match
    for entry in _service_cache:
        if entry["match_name"] == cleaned:
            return MatchResult(entry["service_id"], entry["name_ru"], 100.0, "exact")

    # 2. Fuzzy match using token_set_ratio (handles word-order differences)
    choices = {i: e["match_name"] for i, e in enumerate(_service_cache)}
    results = process.extract(
        cleaned,
        choices,
        scorer=fuzz.token_set_ratio,
        limit=TOP_SUGGESTIONS,
        score_cutoff=50,
    )

    if results:
        # rapidfuzz 3.x returns (match_text, score, key)
        _match_text, best_score, best_idx = results[0]
        if best_score >= FUZZY_THRESHOLD:
            entry = _service_cache[best_idx]
            return MatchResult(entry["service_id"], entry["name_ru"], float(best_score), "fuzzy")

    return MatchResult(None, None, results[0][1] if results else 0.0, "unmatched")


def get_top_suggestions(raw_name: str, n: int = TOP_SUGGESTIONS) -> list[dict]:
    """Return top N matches for the unmatched_queue suggestions field."""
    if not _service_cache:
        return []
    cleaned = _clean(raw_name)
    choices = {i: e["match_name"] for i, e in enumerate(_service_cache)}
    results = process.extract(cleaned, choices, scorer=fuzz.token_set_ratio, limit=n)
    out = []
    # rapidfuzz 3.x returns (match_text, score, key)
    for _text, score, idx in results:
        e = _service_cache[idx]
        out.append({"service_id": e["service_id"], "name_ru": e["name_ru"], "score": round(score, 1)})
    return out


def add_to_unmatched_queue(
    db: Session,
    raw_name: str,
    clinic_id: str,
    price_kzt: float,
    source_file: str,
) -> UnmatchedQueue:
    """Save an unmatched entry with suggestions for manual review."""
    suggestions = get_top_suggestions(raw_name)
    item = UnmatchedQueue(
        service_name_raw=raw_name,
        clinic_id=clinic_id,
        price_kzt=price_kzt,
        source_file=source_file,
        suggested_matches=json.dumps(suggestions, ensure_ascii=False),
        status="pending",
    )
    db.add(item)
    return item
