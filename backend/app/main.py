"""
MedIntel — FastAPI Application Entry Point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .database import init_db
from .routers import search, compare, stats, admin

app = FastAPI(
    title="MedIntel API",
    description="Price Intelligence Platform for Medical Services in Kazakhstan",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — allow React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "null",  # file:// origin
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(search.router)
app.include_router(compare.router)
app.include_router(stats.router)
app.include_router(admin.router)


from .database import init_db, db_session
from .normalize import load_service_cache

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    init_db()
    with db_session() as db:
        load_service_cache(db)
    print(" MedIntel API started. DB initialized and cache loaded.")
    print(" Docs: http://localhost:8000/docs")


@app.get("/")
async def root():
    return {
        "service": "MedIntel API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "endpoints": {
            "suggest": "/api/services/suggest?q=ОАК",
            "search": "/api/search?service_id=&city=",
            "compare_service": "/api/compare/service/{service_id}",
            "compare_matrix": "/api/compare/matrix?category=лаборатория",
            "history": "/api/compare/history/{service_id}",
            "coverage": "/api/stats/coverage",
            "clinics": "/api/clinics",
            "ingest": "POST /api/admin/ingest",
            "ingest_web": "POST /api/admin/ingest/web",
            "unmatched": "/api/admin/unmatched",
        },
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
