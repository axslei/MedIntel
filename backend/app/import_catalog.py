"""
MedIntel -- Import services catalog from Excel
Real structure: ID | Specialty | Code | Name_ru | TarificatrCode
Usage: python -m app.import_catalog --file "Справочник услуг.xlsx"
"""

import argparse
import json
import hashlib

from .database import init_db, db_session
from .models import Service


CATEGORY_MAP = {
    "лаборатор": "лаборатория",
    "биохими": "лаборатория",
    "гематол": "лаборатория",
    "диагностик": "диагностика",
    "узи": "диагностика",
    "рентген": "диагностика",
    "томограф": "диагностика",
    "эндоскоп": "диагностика",
    "функциональ": "диагностика",
    "кардиолог": "приём",
    "терапевт": "приём",
    "педиатр": "приём",
    "гинеколог": "приём",
    "хирург": "приём",
    "невролог": "приём",
    "офтальмол": "приём",
    "дерматол": "приём",
    "уролог": "приём",
    "эндокринол": "приём",
    "психиатр": "приём",
    "стоматол": "стоматология",
    "физиотерап": "процедуры",
    "реабилит": "процедуры",
    "массаж": "процедуры",
}


def map_specialty_to_category(specialty: str | None) -> str:
    if not specialty:
        return "прочее"
    s = specialty.lower().strip()
    for key, cat in CATEGORY_MAP.items():
        if key in s:
            return cat
    return "прочее"


def import_catalog(filepath: str, dry_run: bool = False) -> int:
    try:
        import openpyxl
    except ImportError:
        print("openpyxl not installed")
        return 0

    try:
        wb = openpyxl.load_workbook(filepath, data_only=True)
    except Exception as e:
        print(f"Cannot open file: {e}")
        return 0

    ws = wb.active

    # Peek at row 1 to detect column layout
    header_row = list(ws.iter_rows(min_row=1, max_row=1, values_only=True))[0]
    header_lower = [str(c).lower().strip() if c else "" for c in header_row]
    print(f"Columns found: {header_lower}")

    # Detect columns by name
    name_col = next(
        (i for i, h in enumerate(header_lower)
         if any(kw in h for kw in ["name_ru", "наименование", "название", "name"])),
        None
    )
    spec_col = next(
        (i for i, h in enumerate(header_lower)
         if any(kw in h for kw in ["специальн", "specialty"])),
        None
    )
    tarif_col = next(
        (i for i, h in enumerate(header_lower)
         if any(kw in h for kw in ["tarificatr", "тарификатор"])),
        None
    )

    # Fallback: known structure ID(0) | Specialty(1) | Code(2) | Name_ru(3) | TarificatrCode(4)
    if name_col is None:
        name_col = 3
    if spec_col is None:
        spec_col = 1
    if tarif_col is None:
        tarif_col = 4

    print(f"Using: name_col={name_col}, spec_col={spec_col}, tarif_col={tarif_col}")

    services = []
    seen_ids = set()

    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or len(row) <= name_col:
            continue

        raw_name = row[name_col]
        raw_spec = row[spec_col] if spec_col is not None and len(row) > spec_col else None
        raw_tarif = row[tarif_col] if tarif_col is not None and len(row) > tarif_col else None

        if not raw_name:
            continue

        name_ru = str(raw_name).strip()
        specialty = str(raw_spec).strip() if raw_spec else None
        tarificator_code = str(raw_tarif).strip() if raw_tarif else None

        if len(name_ru) < 3:
            continue

        # Build unique service ID from TarificatrCode
        if tarificator_code and tarificator_code not in ("None", ""):
            service_id = "svc_" + tarificator_code.replace(".", "_").replace("-", "_")
        else:
            service_id = "svc_" + hashlib.md5(name_ru.encode("utf-8")).hexdigest()[:10]

        # Skip duplicates within this file
        if service_id in seen_ids:
            continue
        seen_ids.add(service_id)

        category = map_specialty_to_category(specialty)

        services.append({
            "id": service_id,
            "name_ru": name_ru,
            "specialty": specialty,
            "category": category,
            "tarificator_code": tarificator_code,
        })

    print(f"Found {len(services)} unique services")

    if dry_run:
        for s in services[:10]:
            print(f"  {s['id']:40s} | {s['name_ru'][:50]:50s} | {s['category']}")
        print("  ... (dry-run, not saved)")
        return len(services)

    with db_session() as db:
        added = 0
        updated = 0
        for s in services:
            existing = db.query(Service).filter(Service.id == s["id"]).first()
            if existing:
                existing.name_ru = s["name_ru"]
                existing.specialty = s["specialty"]
                existing.category = s["category"]
                existing.tarificator_code = s["tarificator_code"]
                updated += 1
            else:
                db.add(Service(
                    id=s["id"],
                    name_ru=s["name_ru"],
                    specialty=s["specialty"],
                    category=s["category"],
                    tarificator_code=s["tarificator_code"],
                    synonyms=json.dumps([], ensure_ascii=False),
                ))
                added += 1

    print(f"Catalog import done: {added} new + {updated} updated services")
    return len(services)


def main():
    parser = argparse.ArgumentParser(description="Import services catalog from Excel")
    parser.add_argument("--file", required=True, help="Path to catalog Excel file")
    parser.add_argument("--dry-run", action="store_true", help="Preview without saving")
    args = parser.parse_args()

    init_db()
    import_catalog(args.file, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
