"""
api/routers/researchers.py — Researcher profile and listing endpoints.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from researcher_eval.api.deps import DB
from researcher_eval.db.models import Researcher, Publication

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/researchers", tags=["Researchers"])


# ── Pydantic Schemas ──────────────────────────────────────────────────────────
class PublicationDetail(BaseModel):
    id: int
    eid: Optional[str]
    title: Optional[str]
    pub_year: Optional[int]
    journal_name: Optional[str]
    issn: Optional[str]
    sjr_quartile: Optional[str]
    citations: Optional[int]
    doc_type: Optional[str]


class ResearcherProfile(BaseModel):
    id: int
    input_name: str
    canonical_name: Optional[str]
    scopus_id: Optional[str]
    department: Optional[str]
    affiliation: Optional[str]
    subject_areas: Optional[List[str]]
    is_resolved: bool
    resolution_note: Optional[str]

    # Metrics
    h_index: Optional[int]
    total_citations: Optional[int]
    total_publications: Optional[int]
    q1_count: Optional[int]
    q2_count: Optional[int]
    q1q2_ratio: Optional[float]
    coauthor_count: Optional[int]
    yearly_publications: Optional[Dict[str, Any]]
    productivity_trend: Optional[float]

    # Score
    score: Optional[float]
    rank: Optional[int]
    category: Optional[str]
    score_breakdown: Optional[Dict[str, Any]]

    # Summary
    ai_summary: Optional[str]

    # Publications
    publications: List[PublicationDetail] = []


# ── Endpoints ─────────────────────────────────────────────────────────────────
@router.get("/{researcher_id}", response_model=ResearcherProfile)
async def get_researcher_profile(
    researcher_id: int,
    db: AsyncSession = DB,
):
    """Get the full profile for one researcher including all publications."""
    result = await db.execute(
        select(Researcher)
        .options(selectinload(Researcher.publications))
        .where(Researcher.id == researcher_id)
    )
    r = result.scalar_one_or_none()
    if not r:
        raise HTTPException(404, f"Researcher {researcher_id} not found")

    pubs = [
        PublicationDetail(
            id=p.id,
            eid=p.eid,
            title=p.title,
            pub_year=p.pub_year,
            journal_name=p.journal_name,
            issn=p.issn,
            sjr_quartile=p.sjr_quartile,
            citations=p.citations,
            doc_type=p.doc_type,
        )
        for p in sorted(r.publications, key=lambda x: x.pub_year or 0, reverse=True)
    ]

    return ResearcherProfile(
        id=r.id,
        input_name=r.input_name,
        canonical_name=r.canonical_name,
        scopus_id=r.scopus_id,
        department=r.department,
        affiliation=r.affiliation,
        subject_areas=r.subject_areas,
        is_resolved=r.is_resolved,
        resolution_note=r.resolution_note,
        h_index=r.h_index,
        total_citations=r.total_citations,
        total_publications=r.total_publications,
        q1_count=r.q1_count,
        q2_count=r.q2_count,
        q1q2_ratio=r.q1q2_ratio,
        coauthor_count=r.coauthor_count,
        yearly_publications=r.yearly_publications,
        productivity_trend=r.productivity_trend,
        score=r.score,
        rank=r.rank,
        category=r.category.value if r.category else None,
        score_breakdown=r.score_breakdown,
        ai_summary=r.ai_summary,
        publications=pubs,
    )


@router.get("/", response_model=List[Dict[str, Any]])
async def list_researchers(
    job_id: Optional[int] = None,
    department: Optional[str] = None,
    category: Optional[str] = None,
    min_score: float = 0.0,
    max_score: float = 100.0,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = DB,
):
    """List researchers with optional filters. Returns paginated results."""
    stmt = select(Researcher)

    if job_id:
        stmt = stmt.where(Researcher.batch_job_id == job_id)
    if department:
        stmt = stmt.where(Researcher.department.ilike(f"%{department}%"))
    if category:
        from researcher_eval.db.models import ResearcherCategory
        try:
            stmt = stmt.where(Researcher.category == ResearcherCategory(category))
        except ValueError:
            pass
    stmt = stmt.where(Researcher.score >= min_score, Researcher.score <= max_score)
    stmt = stmt.order_by(Researcher.rank.asc().nulls_last())
    stmt = stmt.limit(limit).offset(offset)

    researchers = (await db.execute(stmt)).scalars().all()

    return [
        {
            "id": r.id,
            "input_name": r.input_name,
            "canonical_name": r.canonical_name,
            "department": r.department,
            "h_index": r.h_index,
            "total_citations": r.total_citations,
            "total_publications": r.total_publications,
            "q1q2_ratio": r.q1q2_ratio,
            "score": r.score,
            "rank": r.rank,
            "category": r.category.value if r.category else None,
            "is_resolved": r.is_resolved,
        }
        for r in researchers
    ]


@router.get("/stats/departments")
async def get_department_stats(
    job_id: int,
    db: AsyncSession = DB,
):
    """Get aggregated statistics by department for a batch job."""
    result = await db.execute(
        select(Researcher).where(
            Researcher.batch_job_id == job_id,
            Researcher.is_resolved == True,
        )
    )
    researchers = result.scalars().all()

    from researcher_eval.agents.agent3_analyzer import get_department_summary
    dept_data = [
        {
            "researcher_id": r.id,
            "input_name": r.input_name,
            "department": r.department,
            "score": r.score,
            "category": r.category.value if r.category else "Unknown",
        }
        for r in researchers
    ]
    return get_department_summary(dept_data)
