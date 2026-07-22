"""
api/routers/jobs.py — Batch job management endpoints.

POST /jobs/upload     → Parse CSV/Excel, create DB job, dispatch Celery tasks
GET  /jobs/{id}/status → Progress %
GET  /jobs/{id}/results → Full ranked results list
GET  /jobs/           → List all jobs
"""
from __future__ import annotations

import io
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import pandas as pd
from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from researcher_eval.api.deps import DB
from researcher_eval.db.models import BatchJob, JobStatus, Researcher, ResearcherCategory

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/jobs", tags=["Jobs"])


# ── Pydantic Schemas ──────────────────────────────────────────────────────────
class JobStatusResponse(BaseModel):
    job_id: int
    status: str
    progress_pct: float
    total_researchers: int
    processed_researchers: int
    failed_researchers: int
    created_at: str
    completed_at: Optional[str] = None
    error_message: Optional[str] = None


class ResearcherSummary(BaseModel):
    id: int
    input_name: str
    canonical_name: Optional[str]
    department: Optional[str]
    scopus_id: Optional[str]
    h_index: Optional[int]
    total_citations: Optional[int]
    total_publications: Optional[int]
    q1q2_ratio: Optional[float]
    score: Optional[float]
    rank: Optional[int]
    category: Optional[str]
    is_resolved: bool
    resolution_note: Optional[str]


# ── Endpoints ─────────────────────────────────────────────────────────────────
@router.post("/upload", summary="Upload CSV/Excel and start batch evaluation")
async def upload_batch(
    file: UploadFile = File(...),
    name_column: str = "Name",
    department_column: Optional[str] = "Department",
    db: AsyncSession = DB,
):
    """
    Upload a CSV or Excel file containing researcher names.
    Returns a job_id to track progress.

    Expected columns:
    - Name (required): Full researcher name
    - Department (optional): Faculty/department name
    """
    # ── Parse file ────────────────────────────────────────────────────────────
    content = await file.read()
    filename = file.filename or "upload"

    try:
        if filename.endswith((".xlsx", ".xls")):
            df = pd.read_excel(io.BytesIO(content))
        elif filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(content))
        else:
            raise HTTPException(400, "Unsupported file type. Use CSV or Excel.")
    except Exception as e:
        raise HTTPException(400, f"Could not parse file: {e}")

    # Validate name column
    if name_column not in df.columns:
        available = list(df.columns)
        raise HTTPException(
            400,
            f"Column '{name_column}' not found. Available columns: {available}"
        )

    # Clean up
    df = df.dropna(subset=[name_column])
    df[name_column] = df[name_column].astype(str).str.strip()
    df = df[df[name_column].str.len() > 1]

    if len(df) == 0:
        raise HTTPException(400, "No valid researcher names found in file.")

    dept_col_exists = department_column and department_column in df.columns

    # ── Create BatchJob in DB ─────────────────────────────────────────────────
    from researcher_eval.config import settings
    job = BatchJob(
        status=JobStatus.PENDING,
        original_filename=filename,
        total_researchers=len(df),
    )
    db.add(job)
    await db.flush()  # Get job.id without committing

    # ── Create Researcher rows (pre-create for progress tracking) ─────────────
    rows_for_celery: List[Dict[str, Any]] = []
    for _, row in df.iterrows():
        name = str(row[name_column]).strip()
        dept = str(row[department_column]).strip() if dept_col_exists else None

        researcher = Researcher(
            batch_job_id=job.id,
            input_name=name,
            department=dept,
            is_resolved=False,
        )
        db.add(researcher)
        await db.flush()

        rows_for_celery.append({
            "name": name,
            "department": dept,
            "job_id": job.id,
            "researcher_db_id": researcher.id,
            "affil_id": settings.scopus_affiliation_id,
        })

    # Update job status
    job.status = JobStatus.RUNNING

    # ── Dispatch Celery batch ─────────────────────────────────────────────────
    from researcher_eval.workers.tasks import process_batch_job
    celery_result = process_batch_job.delay(job.id, rows_for_celery)
    job.celery_task_id = celery_result.id

    await db.commit()

    logger.info(f"Batch job {job.id} created with {len(df)} researchers. Celery task: {celery_result.id}")

    return {
        "job_id": job.id,
        "celery_task_id": celery_result.id,
        "total_researchers": len(df),
        "status": "running",
        "message": f"Processing {len(df)} researchers. Poll /jobs/{job.id}/status for progress.",
    }


@router.get("/{job_id}/status", response_model=JobStatusResponse)
async def get_job_status(job_id: int, db: AsyncSession = DB):
    """Get the current progress of a batch evaluation job."""
    result = await db.execute(select(BatchJob).where(BatchJob.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(404, f"Job {job_id} not found")

    return JobStatusResponse(
        job_id=job.id,
        status=job.status.value,
        progress_pct=job.progress_pct,
        total_researchers=job.total_researchers,
        processed_researchers=job.processed_researchers,
        failed_researchers=job.failed_researchers,
        created_at=job.created_at.isoformat(),
        completed_at=job.completed_at.isoformat() if job.completed_at else None,
        error_message=job.error_message,
    )


@router.get("/{job_id}/results", response_model=List[ResearcherSummary])
async def get_job_results(
    job_id: int,
    department: Optional[str] = None,
    category: Optional[str] = None,
    min_score: Optional[float] = None,
    max_score: Optional[float] = None,
    db: AsyncSession = DB,
):
    """
    Get ranked results for a completed batch job.
    Supports filtering by department, category, and score range.
    """
    # Verify job exists
    job_result = await db.execute(select(BatchJob).where(BatchJob.id == job_id))
    job = job_result.scalar_one_or_none()
    if not job:
        raise HTTPException(404, f"Job {job_id} not found")

    # Query researchers
    stmt = select(Researcher).where(Researcher.batch_job_id == job_id)

    if department:
        stmt = stmt.where(Researcher.department.ilike(f"%{department}%"))
    if category:
        try:
            cat_enum = ResearcherCategory(category)
            stmt = stmt.where(Researcher.category == cat_enum)
        except ValueError:
            pass
    if min_score is not None:
        stmt = stmt.where(Researcher.score >= min_score)
    if max_score is not None:
        stmt = stmt.where(Researcher.score <= max_score)

    stmt = stmt.order_by(Researcher.rank.asc().nulls_last(), Researcher.score.desc().nulls_last())
    researchers = (await db.execute(stmt)).scalars().all()

    return [
        ResearcherSummary(
            id=r.id,
            input_name=r.input_name,
            canonical_name=r.canonical_name,
            department=r.department,
            scopus_id=r.scopus_id,
            h_index=r.h_index,
            total_citations=r.total_citations,
            total_publications=r.total_publications,
            q1q2_ratio=r.q1q2_ratio,
            score=r.score,
            rank=r.rank,
            category=r.category.value if r.category else None,
            is_resolved=r.is_resolved,
            resolution_note=r.resolution_note,
        )
        for r in researchers
    ]


@router.get("/", summary="List all batch jobs")
async def list_jobs(db: AsyncSession = DB):
    """List all batch jobs with basic metadata."""
    result = await db.execute(
        select(BatchJob).order_by(BatchJob.created_at.desc()).limit(50)
    )
    jobs = result.scalars().all()
    return [
        {
            "job_id": j.id,
            "filename": j.original_filename,
            "status": j.status.value,
            "progress_pct": j.progress_pct,
            "total": j.total_researchers,
            "created_at": j.created_at.isoformat(),
        }
        for j in jobs
    ]
