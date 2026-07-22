"""
workers/tasks.py — Celery tasks implementing the 3-agent pipeline.

Pipeline per researcher:
    1. resolve_and_collect(row)     → Agent 1 (resolve) + Agent 2 (collect)
    2. [chord callback]             → Agent 3 (analyze entire batch together)
    3. generate_report_task(...)    → Generate PDF/Excel on demand

Batch job orchestration:
    process_batch_job(job_id, rows) → groups resolve_and_collect tasks,
                                       then calls analyze_batch_callback
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Optional

from celery import chord, group
from celery.exceptions import SoftTimeLimitExceeded

from researcher_eval.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


def run_async(coro):
    """Run an async coroutine from a sync Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


# ── Task 1: Resolve + Collect (per researcher) ────────────────────────────────
@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=10,
    queue="batch_processing",
    name="researcher_eval.workers.tasks.resolve_and_collect",
)
def resolve_and_collect(self, row: Dict[str, Any]) -> Dict[str, Any]:
    """
    Celery task: resolve one researcher name then collect their metrics.

    Args:
        row: {
            "name": str,
            "department": Optional[str],
            "job_id": int,
            "researcher_db_id": int  (pre-created DB row id)
        }

    Returns:
        dict with all collected metrics + researcher_id for aggregation
    """
    try:
        result = run_async(_resolve_and_collect_async(row))
        return result
    except SoftTimeLimitExceeded:
        logger.error(f"Soft time limit exceeded for {row.get('name')}")
        return _error_result(row, "Task timed out")
    except Exception as exc:
        logger.error(f"resolve_and_collect failed for {row.get('name')}: {exc}", exc_info=True)
        try:
            raise self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            return _error_result(row, str(exc))


async def _resolve_and_collect_async(row: Dict[str, Any]) -> Dict[str, Any]:
    from researcher_eval.agents.agent1_resolver import resolve_researcher
    from researcher_eval.agents.agent2_collector import collect_researcher_metrics
    from researcher_eval.db.database import get_db_context
    from researcher_eval.db.models import Researcher

    name = row["name"]
    department = row.get("department")
    job_id = row["job_id"]
    researcher_db_id = row.get("researcher_db_id")
    affil_id = row.get("affil_id")

    # Agent 1: Resolve
    resolved = await resolve_researcher(name, affil_id=affil_id)

    if not resolved.is_resolved:
        logger.warning(f"Could not resolve: {name} — {resolved.resolution_note}")
        await _update_researcher_in_db(
            researcher_db_id=researcher_db_id,
            job_id=job_id,
            updates={
                "is_resolved": False,
                "resolution_note": resolved.resolution_note,
                "canonical_name": resolved.canonical_name,
            },
            increment_processed=True,
        )
        return _error_result(row, resolved.resolution_note)

    # Agent 2: Collect
    metrics = await collect_researcher_metrics(resolved.scopus_id)

    if metrics.error:
        logger.warning(f"Metrics collection failed for {name}: {metrics.error}")
        await _update_researcher_in_db(
            researcher_db_id=researcher_db_id,
            job_id=job_id,
            updates={
                "is_resolved": True,
                "scopus_id": resolved.scopus_id,
                "canonical_name": resolved.canonical_name,
                "affiliation": resolved.affiliation,
                "resolution_note": f"Metrics error: {metrics.error}",
            },
            increment_processed=True,
        )
        return _error_result(row, metrics.error)

    # Save raw metrics to DB
    from researcher_eval.agents.agent2_collector import extract_publications_for_db
    pub_dicts = extract_publications_for_db(metrics)

    async with get_db_context() as db:
        from sqlalchemy import select
        from researcher_eval.db.models import Publication, BatchJob

        # Update Researcher row
        result = await db.execute(select(Researcher).where(Researcher.id == researcher_db_id))
        researcher = result.scalar_one_or_none()
        if researcher:
            researcher.is_resolved = True
            researcher.scopus_id = resolved.scopus_id
            researcher.canonical_name = resolved.canonical_name
            researcher.affiliation = resolved.affiliation
            researcher.subject_areas = resolved.subject_areas
            researcher.h_index = metrics.h_index
            researcher.total_citations = metrics.total_citations
            researcher.total_publications = metrics.total_publications
            researcher.q1_count = metrics.q1_count
            researcher.q2_count = metrics.q2_count
            researcher.q1q2_ratio = metrics.q1q2_ratio
            researcher.coauthor_count = metrics.coauthor_count
            researcher.yearly_publications = {
                str(k): v for k, v in metrics.yearly_publications.items()
            }
            researcher.resolution_note = resolved.resolution_note

        # Insert publications
        for p in pub_dicts:
            db.add(Publication(researcher_id=researcher_db_id, **p))

        # Increment job progress
        job_result = await db.execute(select(BatchJob).where(BatchJob.id == job_id))
        job = job_result.scalar_one_or_none()
        if job:
            job.processed_researchers += 1

    return {
        "researcher_id": researcher_db_id,
        "input_name": name,
        "scopus_id": resolved.scopus_id,
        "department": department,
        "subject_areas": resolved.subject_areas,
        "h_index": metrics.h_index,
        "total_citations": metrics.total_citations,
        "total_publications": metrics.total_publications,
        "q1_count": metrics.q1_count,
        "q2_count": metrics.q2_count,
        "q1q2_ratio": metrics.q1q2_ratio,
        "coauthor_count": metrics.coauthor_count,
        "yearly_publications": {str(k): v for k, v in metrics.yearly_publications.items()},
        "job_id": job_id,
        "error": None,
    }


# ── Task 2: Analyze batch callback ────────────────────────────────────────────
@celery_app.task(
    queue="batch_processing",
    name="researcher_eval.workers.tasks.analyze_batch_callback",
)
def analyze_batch_callback(results: List[Dict[str, Any]], job_id: int) -> Dict[str, Any]:
    """
    Chord callback: receives all per-researcher results and runs Agent 3.
    """
    try:
        return run_async(_analyze_batch_async(results, job_id))
    except Exception as e:
        logger.error(f"analyze_batch_callback failed: {e}", exc_info=True)
        return {"status": "error", "error": str(e)}


async def _analyze_batch_async(
    results: List[Dict[str, Any]], job_id: int
) -> Dict[str, Any]:
    from researcher_eval.agents.agent3_analyzer import analyze_batch
    from researcher_eval.db.database import get_db_context
    from researcher_eval.db.models import BatchJob, Researcher, ResearcherCategory
    from sqlalchemy import select

    # Filter out error results
    valid = [r for r in results if r and not r.get("error")]
    logger.info(f"Analyzing {len(valid)}/{len(results)} successfully collected researchers.")

    scored_results = await analyze_batch(valid, generate_summaries=True)

    # Persist scores to DB
    async with get_db_context() as db:
        for scored in scored_results:
            rid = scored["researcher_id"]
            result = await db.execute(select(Researcher).where(Researcher.id == rid))
            researcher = result.scalar_one_or_none()
            if researcher:
                researcher.score = scored["score"]
                researcher.rank = scored["rank"]
                researcher.category = ResearcherCategory(scored["category"])
                researcher.score_breakdown = scored["score_breakdown"]
                researcher.productivity_trend = scored["productivity_trend"]
                researcher.ai_summary = scored.get("ai_summary", "")

        # Mark job as completed
        job_result = await db.execute(select(BatchJob).where(BatchJob.id == job_id))
        job = job_result.scalar_one_or_none()
        if job:
            from datetime import datetime, timezone
            from researcher_eval.db.models import JobStatus
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.now(timezone.utc)

    return {"status": "completed", "scored_count": len(scored_results), "job_id": job_id}


# ── Task 3: Full batch orchestrator ──────────────────────────────────────────
@celery_app.task(
    queue="batch_processing",
    name="researcher_eval.workers.tasks.process_batch_job",
)
def process_batch_job(job_id: int, rows: List[Dict[str, Any]]) -> str:
    """
    Orchestrate a full batch evaluation job.
    Creates individual resolve_and_collect tasks, then a chord callback for analysis.
    """
    from researcher_eval.agents.agent1_resolver import reset_seen_ids
    reset_seen_ids()

    # Build chord: N workers → 1 callback
    individual_tasks = group(
        resolve_and_collect.s(row) for row in rows
    )
    callback = analyze_batch_callback.s(job_id)
    job_chord = chord(individual_tasks, callback)
    job_chord.delay()

    return f"Batch job {job_id} dispatched with {len(rows)} researchers."


# ── Task 4: Report generation ─────────────────────────────────────────────────
@celery_app.task(
    queue="reports",
    name="researcher_eval.workers.tasks.generate_report_task",
)
def generate_report_task(
    report_type: str,
    job_id: int,
    researcher_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Generate a PDF or Excel report on demand.

    Args:
        report_type: "pdf_individual" | "pdf_department" | "excel_full"
        job_id: BatchJob ID
        researcher_id: Required for "pdf_individual"
    """
    try:
        return run_async(_generate_report_async(report_type, job_id, researcher_id))
    except Exception as e:
        logger.error(f"Report generation failed: {e}", exc_info=True)
        return {"status": "error", "error": str(e)}


async def _generate_report_async(
    report_type: str, job_id: int, researcher_id: Optional[int]
) -> Dict[str, Any]:
    from researcher_eval.db.database import get_db_context
    from researcher_eval.db.models import Researcher, Report, ReportType, BatchJob
    from sqlalchemy import select

    async with get_db_context() as db:
        if report_type == "pdf_individual" and researcher_id:
            r = (await db.execute(
                select(Researcher).where(Researcher.id == researcher_id)
            )).scalar_one_or_none()
            if not r:
                return {"status": "error", "error": "Researcher not found"}

            from researcher_eval.reports.pdf_generator import generate_individual_pdf
            path = await generate_individual_pdf(r)

        elif report_type == "pdf_department":
            researchers = (await db.execute(
                select(Researcher).where(Researcher.batch_job_id == job_id)
            )).scalars().all()
            from researcher_eval.reports.pdf_generator import generate_department_pdf
            path = await generate_department_pdf(list(researchers), job_id)

        elif report_type == "excel_full":
            researchers = (await db.execute(
                select(Researcher).where(Researcher.batch_job_id == job_id)
            )).scalars().all()
            from researcher_eval.reports.excel_generator import generate_full_excel
            path = await generate_full_excel(list(researchers), job_id)

        else:
            return {"status": "error", "error": f"Unknown report type: {report_type}"}

        # Save report record
        rtype_map = {
            "pdf_individual": ReportType.PDF_INDIVIDUAL,
            "pdf_department": ReportType.PDF_DEPARTMENT,
            "excel_full": ReportType.EXCEL_FULL,
        }
        import os
        report = Report(
            batch_job_id=job_id,
            researcher_id=researcher_id,
            report_type=rtype_map[report_type],
            file_path=str(path),
            file_size_bytes=os.path.getsize(path) if os.path.exists(path) else 0,
        )
        db.add(report)

    return {"status": "ready", "file_path": str(path)}


# ── Helpers ───────────────────────────────────────────────────────────────────
def _error_result(row: Dict[str, Any], error: str) -> Dict[str, Any]:
    return {
        "researcher_id": row.get("researcher_db_id"),
        "input_name": row.get("name"),
        "error": error,
    }


async def _update_researcher_in_db(
    researcher_db_id: int,
    job_id: int,
    updates: Dict[str, Any],
    increment_processed: bool = False,
) -> None:
    from researcher_eval.db.database import get_db_context
    from researcher_eval.db.models import Researcher, BatchJob
    from sqlalchemy import select

    async with get_db_context() as db:
        r = (await db.execute(
            select(Researcher).where(Researcher.id == researcher_db_id)
        )).scalar_one_or_none()
        if r:
            for k, v in updates.items():
                setattr(r, k, v)

        if increment_processed:
            j = (await db.execute(
                select(BatchJob).where(BatchJob.id == job_id)
            )).scalar_one_or_none()
            if j:
                j.processed_researchers += 1
