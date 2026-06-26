import sys
from rapidfuzz import fuzz, process
from app.database import init_db, db_session
from app.normalize import load_service_cache, _service_cache, _clean
from app.models import Service

def test_suggest(q):
    init_db()
    with db_session() as db:
        load_service_cache(db)
        
        print(f"Cache size: {len(_service_cache)}")
        if not _service_cache:
            print("Cache is empty!")
            return
            
        cleaned = _clean(q)
        print(f"Cleaned query: '{cleaned}'")
        
        choices = {i: e["match_name"] for i, e in enumerate(_service_cache)}
        
        results = process.extract(
            cleaned,
            choices,
            scorer=fuzz.token_set_ratio,
            limit=30,
            score_cutoff=40,
        )
        
        print(f"Raw rapidfuzz results (len {len(results)}):")
        for res in results[:5]:
            print(f"  {res}")
            
        seen = {}
        for _text, score, idx in results:
            entry = _service_cache[idx]
            sid = entry["service_id"]
            if sid not in seen or seen[sid] < score:
                seen[sid] = score
                
        print(f"Seen ids: {seen}")
        top_ids = sorted(seen, key=lambda k: seen[k], reverse=True)[:10]
        
        services = db.query(Service).filter(Service.id.in_(top_ids)).all()
        svc_map = {s.id: s for s in services}
        ordered = [svc_map[sid] for sid in top_ids if sid in svc_map]
        
        print(f"Final Output: {len(ordered)} items")
        for s in ordered:
            print(f"  {s.id}: {s.name_ru} (score {seen[s.id]})")

if __name__ == "__main__":
    test_suggest("УЗИ")
