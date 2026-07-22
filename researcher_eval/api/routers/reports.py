"""
api/routers/reports.py — Report generation and download endpoints.
"""
from __future__ import annotations

import logging
import os
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from researcher_eval.api.deps import DB
from researcher_eval.db.models import Report, ReportType

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/reports", tags=["Reports"])


@router.post("/pdf/{researcher_id}")
async def generate_individual_pdf(
    researcher_id: int,
    job_id: int,
    background_tasks: BackgroundTasks,
    db: AsyncSession = DB,
):
    """
    Trigger PDF generation for one researcher.
    Returns a task ID; check /reports/status/{task_id} for readiness.
    """
    from researcher_eval.workers.tasks import generate_report_task
    result = generate_report_task.delay("pdf_individual", job_id, researcher_id)
    return {"task_id": result.id, "status": "queued", "type": "pdf_individual"}


@router.post("/excel/{job_id}")
async def generate_full_excel(
    job_id: int,
    db: AsyncSession = DB,
):
    """Generate full Excel report for a batch job."""
    from researcher_eval.workers.tasks import generate_report_task
    result = generate_report_task.delay("excel_full", job_id)
    return {"task_id": result.id, "status": "queued", "type": "excel_full"}


@router.post("/department-summary/{job_id}")
async def generate_department_pdf(
    job_id: int,
    db: AsyncSession = DB,
):
    """Generate department summary PDF for a batch job."""
    from researcher_eval.workers.tasks import generate_report_task
    result = generate_report_task.delay("pdf_department", job_id)
    return {"task_id": result.id, "status": "queued", "type": "pdf_department"}


@router.get("/status/{task_id}")
async def get_report_status(task_id: str):
    """Check the status of a report generation task."""
    from researcher_eval.workers.celery_app import celery_app
    result = celery_app.AsyncResult(task_id)
    if result.ready():
        if result.successful():
            data = result.get()
            return {"status": "ready", "file_path": data.get("file_path"), "task_id": task_id}
        else:
            return {"status": "error", "error": str(result.result), "task_id": task_id}
    return {"status": "processing", "task_id": task_id}


@router.get("/download/{task_id}")
async def download_report(task_id: str):
    """Download a generated report file by task ID."""
    from researcher_eval.workers.celery_app import celery_app
    result = celery_app.AsyncResult(task_id)
    if not result.ready() or not result.successful():
        raise HTTPException(404, "Report not ready or generation failed.")

    data = result.get()
    file_path = data.get("file_path")
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(404, "Report file not found on server.")

    filename = os.path.basename(file_path)
    media_type = "application/pdf" if file_path.endswith(".pdf") else \
                 "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    return FileResponse(
        path=file_path,
        filename=filename,
        media_type=media_type,
    )


@router.get("/list/{job_id}")
async def list_reports(job_id: int, db: AsyncSession = DB):
    """List all generated reports for a batch job."""
    result = await db.execute(
        select(Report).where(Report.batch_job_id == job_id).order_by(Report.created_at.desc())
    )
    reports = result.scalars().all()
    return [
        {
            "id": r.id,
            "type": r.report_type.value,
            "file_path": r.file_path,
            "file_size_bytes": r.file_size_bytes,
            "created_at": r.created_at.isoformat(),
        }
        for r in reports
    ]
