"""
agents/agent2_collector.py — Data Collection Agent.

For each resolved Scopus Author ID:
- Fetches author profile (h-index, total citations, total publications)
- Fetches all publications with journal ISSN
- Maps ISSNs to SJR quartiles (Q1/Q2) using the pre-loaded SJR database
- Computes yearly publication counts (last 5 years)
- Extracts unique co-author IDs

The SJR journal database (scimagojr 2024.csv) is loaded once into memory
at module import time for fast ISSN → quartile lookups.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

import pandas as pd

from researcher_eval.config import settings
from researcher_eval.core.cache import cache, make_cache_key
from researcher_eval.core.scopus_client import ScopusClient

logger = logging.getLogger(__name__)


# ── SJR Journal Database ──────────────────────────────────────────────────────
class SJRDatabase:
    """In-memory ISSN → quartile lookup table from SJR CSV."""

    def __init__(self):
        self._issn_map: Dict[str, str] = {}  # normalized_issn → "Q1"|"Q2"|"Q3"|"Q4"
        self._loaded = False

    def load(self, csv_path: Path) -> None:
        if self._loaded:
            return
        try:
            df = pd.read_csv(csv_path, sep=";", usecols=["ISSN", "SJR Best Quartile"],
                             low_memory=False, encoding="utf-8", on_bad_lines="skip")
            df = df.dropna(subset=["ISSN", "SJR Best Quartile"])
            df["ISSN"] = df["ISSN"].astype(str).str.replace("-", "").str.strip().str.upper()
            df["SJR Best Quartile"] = df["SJR Best Quartile"].astype(str).str.strip().str.upper()
            # Keep only Q1–Q4
            df = df[df["SJR Best Quartile"].isin(["Q1", "Q2", "Q3", "Q4"])]
            self._issn_map = dict(zip(df["ISSN"], df["SJR Best Quartile"]))
            self._loaded = True
            logger.info(f"SJR DB loaded: {len(self._issn_map):,} journals from {csv_path.name}")
        except Exception as e:
            logger.error(f"Failed to load SJR CSV: {e}")

    def get_quartile(self, issn: Optional[str]) -> Optional[str]:
        if not issn or not self._loaded:
            return None
        normalized = issn.replace("-", "").strip().upper()
        return self._issn_map.get(normalized)

    def get_quartiles_bulk(self, issns: List[Optional[str]]) -> List[Optional[str]]:
        return [self.get_quartile(i) for i in issns]


# Module-level SJR singleton
_sjr_db = SJRDatabase()


def get_sjr_db() -> SJRDatabase:
    if not _sjr_db._loaded:
        _sjr_db.load(settings.sjr_csv_path)
    return _sjr_db


# ── Data Transfer Object ──────────────────────────────────────────────────────
@dataclass
class CollectedMetrics:
    scopus_id: str
    h_index: int = 0
    total_citations: int = 0
    total_publications: int = 0
    q1_count: int = 0
    q2_count: int = 0
    q3_count: int = 0
    q4_count: int = 0
    unclassified_count: int = 0
    q1q2_ratio: float = 0.0
    coauthor_count: int = 0
    yearly_publications: Dict[int, int] = field(default_factory=dict)
    productivity_trend: float = 0.0
    publications_raw: List[Dict[str, Any]] = field(default_factory=list)
    error: Optional[str] = None


# ── Main collection function ──────────────────────────────────────────────────
async def collect_researcher_metrics(
    scopus_id: str,
    years_back: int = 5,
) -> CollectedMetrics:
    """
    Collect all metrics for one researcher by Scopus Author ID.
    
    Args:
        scopus_id: Verified Scopus Author ID
        years_back: Years to include in productivity trend analysis
    
    Returns:
        CollectedMetrics dataclass
    """
    cache_key = make_cache_key("metrics", scopus_id=scopus_id, years_back=years_back)
    cached = await cache.get(cache_key)
    if cached:
        logger.debug(f"Cache hit for metrics: {scopus_id}")
        m = CollectedMetrics(**{k: v for k, v in cached.items()
                                if k in CollectedMetrics.__dataclass_fields__})
        return m

    try:
        result = await _collect_internal(scopus_id, years_back)
        if not result.error:
            # Convert to serializable dict for caching
            cache_data = {
                "scopus_id": result.scopus_id,
                "h_index": result.h_index,
                "total_citations": result.total_citations,
                "total_publications": result.total_publications,
                "q1_count": result.q1_count,
                "q2_count": result.q2_count,
                "q3_count": result.q3_count,
                "q4_count": result.q4_count,
                "unclassified_count": result.unclassified_count,
                "q1q2_ratio": result.q1q2_ratio,
                "coauthor_count": result.coauthor_count,
                "yearly_publications": {str(k): v for k, v in result.yearly_publications.items()},
                "productivity_trend": result.productivity_trend,
                "publications_raw": [],  # don't cache full pub list
            }
            await cache.set(cache_key, cache_data, endpoint="author_metrics")
        return result
    except Exception as e:
        logger.error(f"Collection failed for {scopus_id}: {e}", exc_info=True)
        return CollectedMetrics(scopus_id=scopus_id, error=str(e))


async def _collect_internal(scopus_id: str, years_back: int) -> CollectedMetrics:
    sjr = get_sjr_db()
    metrics = CollectedMetrics(scopus_id=scopus_id)

    async with ScopusClient() as client:
        # ── 1. Author Profile (h-index, citations, doc count) ────────────────
        profile = await client.get_author_profile(scopus_id)
        if profile:
            coredata = profile.get("coredata", {})
            metrics.h_index = int(profile.get("h-index", 0) or 0)
            metrics.total_citations = int(coredata.get("citation-count", 0) or 0)
            metrics.total_publications = int(coredata.get("document-count", 0) or 0)

        # ── 2. Publications list ──────────────────────────────────────────────
        publications = await client.get_author_publications(
            scopus_id, max_results=500
        )
        metrics.publications_raw = publications

        # ── 3. Quartile classification + co-authorship ────────────────────────
        coauthor_ids: Set[str] = set()
        for pub in publications:
            # ISSNs (prefer print, fallback to electronic)
            issn = pub.get("prism:issn") or pub.get("prism:eIssn")
            quartile = sjr.get_quartile(issn) if issn else None

            if quartile == "Q1":
                metrics.q1_count += 1
            elif quartile == "Q2":
                metrics.q2_count += 1
            elif quartile == "Q3":
                metrics.q3_count += 1
            elif quartile == "Q4":
                metrics.q4_count += 1
            else:
                metrics.unclassified_count += 1

            # Co-authors
            authors_field = pub.get("author", [])
            if isinstance(authors_field, list):
                for auth in authors_field:
                    if isinstance(auth, dict):
                        aid = auth.get("authid")
                        if aid and str(aid) != str(scopus_id):
                            coauthor_ids.add(str(aid))
            elif isinstance(authors_field, dict):
                aid = authors_field.get("authid")
                if aid and str(aid) != str(scopus_id):
                    coauthor_ids.add(str(aid))

        metrics.coauthor_count = len(coauthor_ids)

        # ── 4. Q1/Q2 ratio ────────────────────────────────────────────────────
        classified = metrics.q1_count + metrics.q2_count + metrics.q3_count + metrics.q4_count
        if classified > 0:
            metrics.q1q2_ratio = (metrics.q1_count + metrics.q2_count) / classified
        else:
            metrics.q1q2_ratio = 0.0

        # ── 5. Yearly publication counts ──────────────────────────────────────
        yearly = await client.get_yearly_publication_counts(scopus_id, years=years_back)
        metrics.yearly_publications = yearly

    return metrics


def extract_publications_for_db(
    metrics: CollectedMetrics, sjr_db: Optional[SJRDatabase] = None
) -> List[Dict[str, Any]]:
    """
    Convert raw Scopus publication entries to DB-ready dicts.
    Called by the Celery task when saving to PostgreSQL.
    """
    sjr = sjr_db or get_sjr_db()
    pubs = []
    for pub in metrics.publications_raw:
        issn = pub.get("prism:issn") or pub.get("prism:eIssn")
        quartile = sjr.get_quartile(issn) if issn else None

        # Extract co-author IDs
        coauthor_ids = []
        authors_field = pub.get("author", [])
        if isinstance(authors_field, list):
            coauthor_ids = [
                str(a.get("authid")) for a in authors_field
                if isinstance(a, dict) and a.get("authid")
            ]

        # Extract year from coverDate
        cover_date = pub.get("prism:coverDate", "")
        try:
            pub_year = int(str(cover_date)[:4]) if cover_date else None
        except (ValueError, TypeError):
            pub_year = None

        pubs.append({
            "eid": pub.get("eid"),
            "title": pub.get("dc:title", "")[:1000],
            "pub_year": pub_year,
            "journal_name": pub.get("prism:publicationName", "")[:500],
            "issn": issn,
            "sjr_quartile": quartile,
            "citations": int(pub.get("citedby-count", 0) or 0),
            "doc_type": pub.get("subtypeDescription", pub.get("dc:type", "")),
            "coauthor_ids": coauthor_ids,
        })
    return pubs
