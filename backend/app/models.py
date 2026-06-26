"""
MedIntel — SQLAlchemy ORM models (SQLite backend)
Schema соответствует ТЗ §2.2
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Text, Boolean,
    ForeignKey, JSON, create_engine, Index
)
from sqlalchemy.orm import DeclarativeBase, relationship, Mapped, mapped_column
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    pass


# ─────────────────────────────────────────────
# 1. Справочник услуг
# ─────────────────────────────────────────────
class Service(Base):
    __tablename__ = "services"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name_ru: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    specialty: Mapped[Optional[str]] = mapped_column(String(128))
    category: Mapped[Optional[str]] = mapped_column(String(128), index=True)
    tarificator_code: Mapped[Optional[str]] = mapped_column(String(64))
    # JSON array of synonym strings
    synonyms: Mapped[Optional[str]] = mapped_column(Text)  # stored as JSON

    prices: Mapped[List["Price"]] = relationship("Price", back_populates="service")
    history: Mapped[List["PriceHistory"]] = relationship("PriceHistory", back_populates="service")
    unmatched: Mapped[List["UnmatchedQueue"]] = relationship("UnmatchedQueue", back_populates="suggested_service")

    def __repr__(self) -> str:
        return f"<Service id={self.id} name={self.name_ru[:40]}>"


# ─────────────────────────────────────────────
# 2. Клиники
# ─────────────────────────────────────────────
class Clinic(Base):
    __tablename__ = "clinics"

    clinic_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String(128), index=True)
    address: Mapped[Optional[str]] = mapped_column(String(512))
    phone: Mapped[Optional[str]] = mapped_column(String(64))
    working_hours: Mapped[Optional[str]] = mapped_column(String(256))
    lat: Mapped[Optional[float]] = mapped_column(Float)
    lon: Mapped[Optional[float]] = mapped_column(Float)
    website: Mapped[Optional[str]] = mapped_column(String(256))

    prices: Mapped[List["Price"]] = relationship("Price", back_populates="clinic")
    history: Mapped[List["PriceHistory"]] = relationship("PriceHistory", back_populates="clinic")

    def __repr__(self) -> str:
        return f"<Clinic id={self.clinic_id} name={self.name}>"


# ─────────────────────────────────────────────
# 3. Текущие цены
# ─────────────────────────────────────────────
class Price(Base):
    __tablename__ = "prices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    service_id: Mapped[str] = mapped_column(String(64), ForeignKey("services.id"), nullable=False)
    clinic_id: Mapped[str] = mapped_column(String(64), ForeignKey("clinics.clinic_id"), nullable=False)
    price_kzt: Mapped[float] = mapped_column(Float, nullable=False)
    parsed_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    source_type: Mapped[str] = mapped_column(String(32), default="document")  # document | web
    source_file: Mapped[Optional[str]] = mapped_column(String(512))
    source_url: Mapped[Optional[str]] = mapped_column(String(512))
    source_year: Mapped[Optional[int]] = mapped_column(Integer)
    match_score: Mapped[Optional[float]] = mapped_column(Float)
    match_method: Mapped[Optional[str]] = mapped_column(String(32))  # exact|fuzzy|manual
    raw_name: Mapped[Optional[str]] = mapped_column(String(512))  # оригинальное название из источника

    service: Mapped["Service"] = relationship("Service", back_populates="prices")
    clinic: Mapped["Clinic"] = relationship("Clinic", back_populates="prices")

    __table_args__ = (
        Index("ix_prices_service_clinic", "service_id", "clinic_id"),
    )


# ─────────────────────────────────────────────
# 4. История цен (разные годы)
# ─────────────────────────────────────────────
class PriceHistory(Base):
    __tablename__ = "price_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    service_id: Mapped[str] = mapped_column(String(64), ForeignKey("services.id"), nullable=False)
    clinic_id: Mapped[str] = mapped_column(String(64), ForeignKey("clinics.clinic_id"), nullable=False)
    price_kzt: Mapped[float] = mapped_column(Float, nullable=False)
    effective_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    source_year: Mapped[Optional[int]] = mapped_column(Integer)
    source_file: Mapped[Optional[str]] = mapped_column(String(512))
    source_type: Mapped[str] = mapped_column(String(32), default="document")

    service: Mapped["Service"] = relationship("Service", back_populates="history")
    clinic: Mapped["Clinic"] = relationship("Clinic", back_populates="history")

    __table_args__ = (
        Index("ix_history_service_clinic_year", "service_id", "clinic_id", "source_year"),
    )


# ─────────────────────────────────────────────
# 5. Сырые документы (ТЗ §3.1 raw layer)
# ─────────────────────────────────────────────
class RawDocument(Base):
    __tablename__ = "raw_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    filename: Mapped[str] = mapped_column(String(512), nullable=False)
    clinic_id: Mapped[Optional[str]] = mapped_column(String(64))
    extracted_text: Mapped[Optional[str]] = mapped_column(Text)
    file_hash: Mapped[Optional[str]] = mapped_column(String(64))
    ingested_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    parser_version: Mapped[str] = mapped_column(String(32), default="1.0")
    records_extracted: Mapped[int] = mapped_column(Integer, default=0)


# ─────────────────────────────────────────────
# 6. Очередь ручной разметки
# ─────────────────────────────────────────────
class UnmatchedQueue(Base):
    __tablename__ = "unmatched_queue"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    service_name_raw: Mapped[str] = mapped_column(String(512), nullable=False)
    clinic_id: Mapped[str] = mapped_column(String(64), ForeignKey("clinics.clinic_id"), nullable=False)
    price_kzt: Mapped[Optional[float]] = mapped_column(Float)
    source_file: Mapped[Optional[str]] = mapped_column(String(512))
    # JSON: [{"service_id": "...", "name_ru": "...", "score": 84}, ...]
    suggested_matches: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="pending")  # pending|resolved|ignored
    resolved_service_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("services.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime)

    suggested_service: Mapped[Optional["Service"]] = relationship("Service", back_populates="unmatched")


# ─────────────────────────────────────────────
# 7. Журнал загрузок
# ─────────────────────────────────────────────
class IngestLog(Base):
    __tablename__ = "ingest_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(512), nullable=False)
    clinic_id: Mapped[Optional[str]] = mapped_column(String(64))
    source_type: Mapped[str] = mapped_column(String(32), default="document")
    status: Mapped[str] = mapped_column(String(32), default="success")  # success|error|partial
    records_added: Mapped[int] = mapped_column(Integer, default=0)
    records_skipped: Mapped[int] = mapped_column(Integer, default=0)
    unmatched_count: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[Optional[str]] = mapped_column(Text)  # JSON array
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
