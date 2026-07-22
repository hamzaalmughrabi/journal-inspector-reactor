"""
db/models.py — SQLAlchemy ORM models for the Scopus Researcher Evaluation System.
"""
from __future__ import annotations

import enum
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


# ── Base ─────────────────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    pass


# ── Enums ─────────────────────────────────────────────────────────────────────
class JobStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"


class ResearcherCategory(str, enum.Enum):
    EXCELLENT = "Excellent"
    VERY_GOOD = "Very Good"
    GOOD = "Good"
    AVERAGE = "Average"
    WEAK = "Weak"
    UNRESOLVED = "Unresolved"


class ReportType(str, enum.Enum):
    PDF_INDIVIDUAL = "pdf_individual"
    PDF_DEPARTMENT = "pdf_department"
    EXCEL_FULL = "excel_full"


# ── BatchJob ──────────────────────────────────────────────────────────────────
class BatchJob(Base):
    """Represents one batch evaluation run (one CSV/Excel upload)."""

    __tablename__ = "batch_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    celery_task_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus), default=JobStatus.PENDING, nullable=False
    )
    original_filename: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    total_researchers: Mapped[int] = mapped_column(Integer, default=0)
    processed_researchers: Mapped[int] = mapped_column(Integer, default=0)
    failed_researchers: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    researchers: Mapped[List["Researcher"]] = relationship(
        "Researcher", back_populates="batch_job", cascade="all, delete-orphan"
    )
    reports: Mapped[List["Report"]] = relationship(
        "Report", back_populates="batch_job", cascade="all, delete-orphan"
    )

    @property
    def progress_pct(self) -> float:
        if self.total_researchers == 0:
            return 0.0
        return round(self.processed_researchers / self.total_researchers * 100, 1)


# ── Researcher ────────────────────────────────────────────────────────────────
class Researcher(Base):
    """Stores one researcher's resolved identity + computed metrics + score."""

    __tablename__ = "researchers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("batch_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Identity
    input_name: Mapped[str] = mapped_column(String(512), nullable=False)
    scopus_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    canonical_name: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    department: Mapped[Optional[str]] = mapped_column(String(256), nullable=True, index=True)
    affiliation: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    subject_areas: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)

    # Resolution status
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    resolution_note: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    # Raw Metrics
    h_index: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    total_citations: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    total_publications: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    q1_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    q2_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    q1q2_ratio: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    coauthor_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    yearly_publications: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    productivity_trend: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Computed Score
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    rank: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    category: Mapped[Optional[ResearcherCategory]] = mapped_column(
        Enum(ResearcherCategory), nullable=True
    )

    # Score breakdown (component scores before weighting)
    score_breakdown: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    # LLM Summary
    ai_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    batch_job: Mapped["BatchJob"] = relationship("BatchJob", back_populates="researchers")
    publications: Mapped[List["Publication"]] = relationship(
        "Publication", back_populates="researcher", cascade="all, delete-orphan"
    )
    reports: Mapped[List["Report"]] = relationship("Report", back_populates="researcher")


# ── Publication ───────────────────────────────────────────────────────────────
class Publication(Base):
    """Stores individual publications for a researcher."""

    __tablename__ = "publications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    researcher_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("researchers.id", ondelete="CASCADE"), nullable=False, index=True
    )

    eid: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, index=True)
    title: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    pub_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    journal_name: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    issn: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    sjr_quartile: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)  # Q1, Q2, Q3, Q4
    citations: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    doc_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    coauthor_ids: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)

    # Relationships
    researcher: Mapped["Researcher"] = relationship("Researcher", back_populates="publications")


# ── Report ────────────────────────────────────────────────────────────────────
class Report(Base):
    """Tracks generated report files."""

    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_job_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("batch_jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    researcher_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("researchers.id", ondelete="SET NULL"), nullable=True
    )
    report_type: Mapped[ReportType] = mapped_column(Enum(ReportType), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_size_bytes: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    batch_job: Mapped["BatchJob"] = relationship("BatchJob", back_populates="reports")
    researcher: Mapped[Optional["Researcher"]] = relationship("Researcher", back_populates="reports")


# ── ScopusCache ───────────────────────────────────────────────────────────────
class ScopusCache(Base):
    """Persistent cache for Scopus API responses."""

    __tablename__ = "scopus_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cache_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True, index=True)
    response_data: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    endpoint: Mapped[Optional[str]] = mapped_column(String(256), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
