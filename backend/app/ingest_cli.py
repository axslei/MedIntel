"""
MedIntel — CLI ingest script
Usage:
  python -m app.ingest_cli --file "path/to/clinic6.xlsx" --clinic clinic_06 --year 2026
  python -m app.ingest_cli --web invitro
  python -m app.ingest_cli --dir ./data/  --year 2024   # batch all files in dir
"""

import argparse
import os
import sys
from pathlib import Path

from .database import init_db
from .ingest.registry import ingest_file, ingest_web_source


def main():
    parser = argparse.ArgumentParser(description="MedIntel CLI ingestion tool")
    parser.add_argument("--file", help="Path to a single file to ingest")
    parser.add_argument("--dir", help="Path to directory — ingest all supported files")
    parser.add_argument("--web", help="Web source name (e.g. 'invitro')")
    parser.add_argument("--clinic", help="Clinic ID", default="clinic_01")
    parser.add_argument("--year", type=int, help="Source year", default=2026)
    args = parser.parse_args()

    init_db()

    SUPPORTED = {".pdf", ".xlsx", ".xls", ".docx", ".doc"}

    if args.file:
        print(f"\n Ingesting file: {args.file} → {args.clinic} ({args.year})")
        result = ingest_file(args.file, args.clinic, args.year)
        _print_result(result)

    elif args.dir:
        dir_path = Path(args.dir)
        files = [f for f in dir_path.iterdir() if f.suffix.lower() in SUPPORTED]
        print(f"\n Ingesting {len(files)} files from {args.dir}")
        for f in files:
            # Try to auto-detect clinic from filename
            clinic_id = _guess_clinic(f.name) or args.clinic
            year = _guess_year(f.name) or args.year
            print(f"\n  -> {f.name} (clinic={clinic_id}, year={year})")
            result = ingest_file(str(f), clinic_id, year)
            _print_result(result)

    elif args.web:
        print(f"\n Scraping {args.web}...")
        result = ingest_web_source(args.web, args.clinic)
        _print_result(result)

    else:
        parser.print_help()


def _print_result(result):
    status_icon = "" if result.status == "success" else ("️" if result.status == "partial" else "")
    print(f"  {status_icon} {result.status}: +{result.records_added} prices, "
          f"{result.records_skipped} skipped, {result.unmatched_count} unmatched "
          f"({result.duration_ms}ms)")
    if result.errors:
        for e in result.errors[:3]:
            print(f"      {e}")


def _guess_clinic(filename: str) -> str | None:
    """Try to detect clinic_id from filename like 'Клиника 6 прайс 2026.xlsx'."""
    import re
    m = re.search(r"[Кк]линика\s*(\d+)", filename)
    if m:
        return f"clinic_{int(m.group(1)):02d}"
    # Invitro
    if "invitro" in filename.lower():
        return "invitro_kz"
    return None


def _guess_year(filename: str) -> int | None:
    """Try to detect year from filename."""
    import re
    m = re.search(r"20(2[0-9])", filename)
    if m:
        return int(m.group(0))
    return None


if __name__ == "__main__":
    main()
