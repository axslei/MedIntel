# MedIntel

> Price Intelligence Platform для медицинских услуг Казахстана

---

## Быстрый старт (Backend — Человек A)

### 1. Установить зависимости

```bash
cd backend
pip install -r requirements.txt
```

### 2. Инициализировать БД + загрузить демо-данные

```bash
# Из папки backend/
python -m app.seed
```

Это создаст `medintel.db` с:
- 9 клиниками (8 документных + invitro.kz)
- 60 услугами из справочника
- ~80 ценами 2026 года
- ~10 историческими ценами 2024 года

### 3. Запустить API сервер

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Документация API:** http://localhost:8000/docs

---

## Загрузка реальных прайсов клиник

### Один файл

```bash
python -m app.ingest_cli --file "Клиника 6 прайс 2026.xlsx" --clinic clinic_06 --year 2026
python -m app.ingest_cli --file "Клиника 1 прайс 2024.docx" --clinic clinic_01 --year 2024
python -m app.ingest_cli --file "Клиника 3 прайс 2026.pdf"  --clinic clinic_03 --year 2026
```

### Вся папка (авто-определение клиники и года из имени файла)

```bash
python -m app.ingest_cli --dir ./data/
```

### Invitro.kz live scraping

```bash
python -m app.ingest_cli --web invitro --clinic invitro_kz
```

Или через API:
```bash
curl -X POST http://localhost:8000/api/admin/ingest/web \
     -F "source=invitro" \
     -F "clinic_id=invitro_kz"
```

---

## API Contract (для Человека B)

### Автодополнение

```
GET /api/services/suggest?q=ОАК
```
```json
[
  {"id": "svc_001", "name_ru": "Общий анализ крови (ОАК)", "category": "лаборатория", "score": 100}
]
```

### Поиск цен

```
GET /api/search?service_id=svc_001&city=Алматы
```
```json
{
  "service": {"id": "svc_001", "name_ru": "Общий анализ крови (ОАК)"},
  "results": [
    {
      "clinic_name": "Клиника 6", "price_kzt": 2800,
      "match_score": 100, "freshness": "fresh",
      "is_cheapest": true, "savings_vs_median": 300
    }
  ],
  "stats": {"min": 2800, "max": 3500, "median": 3100, "spread_kzt": 700, "spread_pct": 25.0}
}
```

### Price Diff Matrix — Mode A (одна услуга)

```
GET /api/compare/service/svc_001
```

### Price Diff Matrix — Mode B (категория)

```
GET /api/compare/matrix?category=лаборатория&limit=20
```

### История цен (для графика)

```
GET /api/compare/history/svc_001
```

### Coverage Dashboard

```
GET /api/stats/coverage
```
```json
{
  "total_prices": 847,
  "clinics": 8,
  "match_rate_pct": 73.2,
  "unmatched_pending": 47
}
```

### Клиники

```
GET /api/clinics
GET /api/clinics/{clinic_id}
```

### Admin

```
POST /api/admin/ingest          # multipart: file + clinic_id + source_year
POST /api/admin/ingest/web      # form: source + clinic_id
GET  /api/admin/unmatched       # очередь ручной разметки
POST /api/admin/unmatched/{id}/resolve  # form: service_id
GET  /api/admin/ingest-logs
```

---

## Структура проекта

```
backend/
├── app/
│   ├── main.py          # FastAPI app
│   ├── models.py        # SQLAlchemy ORM
│   ├── database.py      # Session management
│   ├── normalize.py     # RapidFuzz matching
│   ├── seed.py          # Demo data
│   ├── ingest_cli.py    # CLI ingestion tool
│   ├── ingest/
│   │   ├── registry.py  # Plugin registry (core orchestrator)
│   │   ├── excel.py     # Excel parser (.xlsx/.xls)
│   │   ├── pdf.py       # PDF parser (pdfplumber)
│   │   └── word.py      # Word parser (.docx)
│   ├── scrapers/
│   │   └── invitro.py   # invitro.kz scraper
│   └── routers/
│       ├── search.py    # /api/search + /api/services/suggest
│       ├── compare.py   # /api/compare/*
│       ├── stats.py     # /api/stats/* + /api/clinics
│       └── admin.py     # /api/admin/*
├── requirements.txt
└── uploads/             # Uploaded files (auto-created)
```

---

## Таблицы БД

| Таблица | Назначение |
|---------|-----------|
| `services` | Справочник услуг (id, name_ru, category, synonyms) |
| `clinics` | Клиники (9 штук, включая invitro) |
| `prices` | Текущие цены 2026 (service × clinic) |
| `price_history` | История цен 2024→2026 |
| `raw_documents` | Сырой текст из файлов (ТЗ §3.1) |
| `unmatched_queue` | Непривязанные записи для ручной разметки |
| `ingest_logs` | Журнал всех загрузок |

---

## Конфиг Excel-парсера для конкретной клиники

В `app/ingest/excel.py` → словарь `CLINIC_CONFIGS`:

```python
CLINIC_CONFIGS = {
    "clinic_06": {"header_row": 1, "name_col": 0, "price_col": 1},
    "clinic_07": {"header_row": 3, "name_col": 0, "price_col": 2},  # пример
}
```

Если клиника не в словаре — парсер автоматически ищет заголовки.

---

## Стек

- **FastAPI** + **SQLAlchemy** + **SQLite**
- **RapidFuzz** (fuzzy matching)
- **pdfplumber** + **openpyxl** + **python-docx** (парсеры)
- **httpx** + **BeautifulSoup4** (invitro scraper)
