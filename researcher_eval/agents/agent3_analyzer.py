"""
agents/agent3_analyzer.py — Analysis Agent.

Takes collected metrics for all researchers in a batch and:
1. Feeds them into the ScoringEngine (weighted 0-100 score)
2. Persists scored results to the database
3. Optionally generates an LLM-based or rule-based text summary per researcher
4. Builds a structured result dict ready for API responses
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from researcher_eval.core.scoring import (
    ResearcherMetrics,
    ScoredResearcher,
    ScoringEngine,
)

logger = logging.getLogger(__name__)


async def analyze_batch(
    metrics_list: List[Dict[str, Any]],
    generate_summaries: bool = True,
) -> List[Dict[str, Any]]:
    """
    Analyze a batch of collected metrics and return scored results.

    Args:
        metrics_list: List of dicts, each containing:
            - researcher_id: int (DB id)
            - scopus_id: str
            - input_name: str
            - department: Optional[str]
            - subject_areas: List[str]
            - h_index, total_citations, total_publications (ints)
            - q1_count, q2_count (ints)
            - coauthor_count (int)
            - yearly_publications: Dict[str, int]
        generate_summaries: Whether to generate LLM/rule-based summaries

    Returns:
        List of result dicts with score, rank, category, breakdown, summary
    """
    if not metrics_list:
        return []

    # Build ResearcherMetrics objects for scoring engine
    rm_list: List[ResearcherMetrics] = []
    for m in metrics_list:
        # Convert string keys to int for yearly_publications
        yearly = {}
        for k, v in (m.get("yearly_publications") or {}).items():
            try:
                yearly[int(k)] = int(v)
            except (ValueError, TypeError):
                pass

        rm_list.append(ResearcherMetrics(
            researcher_id=m["researcher_id"],
            input_name=m.get("input_name", ""),
            department=m.get("department"),
            subject_areas=m.get("subject_areas") or [],
            h_index=m.get("h_index"),
            total_citations=m.get("total_citations"),
            total_publications=m.get("total_publications"),
            q1_count=m.get("q1_count"),
            q2_count=m.get("q2_count"),
            coauthor_count=m.get("coauthor_count"),
            yearly_publications=yearly,
            productivity_trend=None,  # computed by engine
        ))

    # Compute scores
    engine = ScoringEngine(rm_list)
    scored: List[ScoredResearcher] = engine.compute()

    # Build result dicts
    scored_by_id = {s.researcher_id: s for s in scored}
    results = []

    for m in metrics_list:
        rid = m["researcher_id"]
        s = scored_by_id.get(rid)
        if not s:
            continue

        # Generate summary
        summary = ""
        if generate_summaries:
            summary = await _generate_summary(m, s)

        results.append({
            "researcher_id": rid,
            "score": s.score,
            "rank": s.rank,
            "category": s.category,
            "score_breakdown": s.score_breakdown,
            "productivity_trend": s.productivity_trend,
            "ai_summary": summary,
        })

    return results


async def _generate_summary(
    metrics: Dict[str, Any], scored: ScoredResearcher
) -> str:
    """
    Generate a researcher profile summary.
    Tries LLM first (if enabled), falls back to rule-based.
    """
    try:
        from researcher_eval.llm.summarizer import generate_researcher_summary
        return await generate_researcher_summary(metrics, scored)
    except Exception as e:
        logger.warning(f"LLM summary failed ({e}), using rule-based fallback.")
        return _rule_based_summary(metrics, scored)


def _rule_based_summary(
    metrics: Dict[str, Any], scored: ScoredResearcher
) -> str:
    """Generate a deterministic text summary from metrics."""
    name = metrics.get("input_name", "This researcher")
    h = metrics.get("h_index", 0) or 0
    cit = metrics.get("total_citations", 0) or 0
    pubs = metrics.get("total_publications", 0) or 0
    q1 = metrics.get("q1_count", 0) or 0
    q2 = metrics.get("q2_count", 0) or 0
    collab = metrics.get("coauthor_count", 0) or 0
    trend = scored.productivity_trend

    q1q2_ratio = (q1 + q2) / max(pubs, 1) * 100

    trend_phrase = (
        "showing an increasing publication trend" if trend > 0.5
        else "showing a stable publication output" if abs(trend) <= 0.5
        else "showing a declining publication trend"
    )

    dept = f" in {metrics['department']}" if metrics.get("department") else ""

    summary = (
        f"{name}{dept} has achieved a scientific score of {scored.score:.1f}/100, "
        f"classified as '{scored.category}' (Rank #{scored.rank}). "
        f"Their research profile includes {pubs:,} publications with an h-index of {h} "
        f"and {cit:,} total citations. "
        f"Approximately {q1q2_ratio:.0f}% of their publications appear in Q1/Q2 journals ({q1} Q1, {q2} Q2). "
        f"They have collaborated with {collab:,} unique co-authors, {trend_phrase}."
    )
    return summary


def get_department_summary(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compute per-department aggregated statistics from scored results.
    Returns dict: {department: {avg_score, count, categories, top_researcher}}
    """
    dept_groups: Dict[str, List[Dict]] = {}
    for r in results:
        dept = r.get("department") or "Unknown"
        dept_groups.setdefault(dept, []).append(r)

    summary = {}
    for dept, members in dept_groups.items():
        scores = [m["score"] for m in members if m.get("score") is not None]
        categories = [m["category"] for m in members if m.get("category")]
        top = max(members, key=lambda x: x.get("score", 0), default=None)

        summary[dept] = {
            "count": len(members),
            "avg_score": round(sum(scores) / len(scores), 2) if scores else 0.0,
            "max_score": max(scores) if scores else 0.0,
            "min_score": min(scores) if scores else 0.0,
            "category_distribution": {
                cat: categories.count(cat) for cat in set(categories)
            },
            "top_researcher": top.get("input_name") if top else None,
        }

    return summary
