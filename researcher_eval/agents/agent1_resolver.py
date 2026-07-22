"""
agents/agent1_resolver.py — Search Agent: resolves researcher name → Scopus Author ID.

Strategy:
1. Search Scopus by full name (+ optional affiliation filter)
2. If multiple results: pick best match via Levenshtein similarity + doc count
3. If zero results: try last-name-only search
4. If still no match: mark as UNRESOLVED
5. Deduplicate: detect if same Scopus ID appears for multiple input rows
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set

from Levenshtein import ratio as levenshtein_ratio

from researcher_eval.config import settings
from researcher_eval.core.cache import cache, make_cache_key
from researcher_eval.core.scopus_client import ScopusClient

logger = logging.getLogger(__name__)

# Track resolved IDs within a batch to flag duplicates
_seen_scopus_ids: Set[str] = set()


@dataclass
class ResolvedAuthor:
    input_name: str
    scopus_id: Optional[str]
    canonical_name: Optional[str]
    affiliation: Optional[str]
    document_count: int
    subject_areas: List[str]
    is_resolved: bool
    is_duplicate: bool
    resolution_note: str


async def resolve_researcher(
    name: str,
    affil_id: Optional[str] = None,
) -> ResolvedAuthor:
    """
    Main entry point: resolve a researcher name to a Scopus Author ID.
    
    Args:
        name: Full name of the researcher (e.g., "Mohammed Al-Rashidi")
        affil_id: Optional Scopus affiliation ID to restrict search
    
    Returns:
        ResolvedAuthor dataclass
    """
    cache_key = make_cache_key("resolve", name=name, affil_id=affil_id or "")

    # Check cache first
    cached = await cache.get(cache_key)
    if cached:
        logger.debug(f"Cache hit for resolver: {name}")
        return ResolvedAuthor(**cached)

    result = await _resolve_internal(name, affil_id)

    # Cache successful resolutions
    if result.is_resolved:
        await cache.set(cache_key, result.__dict__, endpoint="author_search")

    return result


async def _resolve_internal(
    name: str, affil_id: Optional[str]
) -> ResolvedAuthor:
    """Internal resolution logic without caching."""
    async with ScopusClient() as client:
        # Step 1: Search with affiliation filter (if provided)
        candidates: List[Dict[str, Any]] = []

        if affil_id:
            candidates = await client.search_authors(name, affil_id=affil_id, max_results=10)
            logger.debug(f"Found {len(candidates)} candidates for '{name}' (affil-filtered)")

        # Step 2: Fallback — global search
        if not candidates:
            candidates = await client.search_author_by_name_global(name, max_results=10)
            logger.debug(f"Found {len(candidates)} candidates for '{name}' (global)")

        if not candidates:
            return ResolvedAuthor(
                input_name=name,
                scopus_id=None,
                canonical_name=None,
                affiliation=None,
                document_count=0,
                subject_areas=[],
                is_resolved=False,
                is_duplicate=False,
                resolution_note="No Scopus record found.",
            )

        # Step 3: Disambiguate — pick best candidate
        best = _pick_best_candidate(name, candidates)

        # Extract fields
        scopus_id = _extract_scopus_id(best)
        canonical_name = _extract_name(best)
        affiliation_name = _extract_affiliation(best)
        doc_count = int(best.get("document-count", 0) or 0)
        subject_areas = _extract_subject_areas(best)

        if not scopus_id:
            return ResolvedAuthor(
                input_name=name,
                scopus_id=None,
                canonical_name=canonical_name,
                affiliation=affiliation_name,
                document_count=doc_count,
                subject_areas=subject_areas,
                is_resolved=False,
                is_duplicate=False,
                resolution_note="Could not extract Scopus ID from best candidate.",
            )

        # Step 4: Duplicate detection
        is_dup = scopus_id in _seen_scopus_ids
        if not is_dup:
            _seen_scopus_ids.add(scopus_id)

        return ResolvedAuthor(
            input_name=name,
            scopus_id=scopus_id,
            canonical_name=canonical_name,
            affiliation=affiliation_name,
            document_count=doc_count,
            subject_areas=subject_areas,
            is_resolved=True,
            is_duplicate=is_dup,
            resolution_note="Duplicate: same Scopus ID found in batch." if is_dup else "OK",
        )


def _pick_best_candidate(name: str, candidates: List[Dict]) -> Dict:
    """
    Score each candidate by:
    - Name similarity (Levenshtein) × 0.6
    - Normalized document count × 0.4
    Returns the highest-scoring candidate.
    """
    if len(candidates) == 1:
        return candidates[0]

    max_docs = max(
        (int(c.get("document-count", 0) or 0) for c in candidates), default=1
    ) or 1

    scored = []
    for c in candidates:
        canonical = _extract_name(c)
        name_sim = levenshtein_ratio(name.lower(), (canonical or "").lower())
        doc_norm = int(c.get("document-count", 0) or 0) / max_docs
        combined = name_sim * 0.6 + doc_norm * 0.4
        scored.append((combined, c))

    scored.sort(key=lambda x: x[0], reverse=True)
    best_score, best_candidate = scored[0]
    logger.debug(f"Best candidate for '{name}': {_extract_name(best_candidate)} "
                 f"(score={best_score:.3f})")
    return best_candidate


def _extract_scopus_id(entry: Dict) -> Optional[str]:
    raw = entry.get("dc:identifier", "")
    if raw and ":" in raw:
        return raw.split(":")[-1].strip()
    return None


def _extract_name(entry: Dict) -> Optional[str]:
    pref = entry.get("preferred-name", {})
    if isinstance(pref, dict):
        surname = pref.get("surname", "")
        given = pref.get("given-name", "")
        return f"{given} {surname}".strip() or None
    return None


def _extract_affiliation(entry: Dict) -> Optional[str]:
    affil = entry.get("affiliation-current", {})
    if isinstance(affil, dict):
        return affil.get("affiliation-name")
    return None


def _extract_subject_areas(entry: Dict) -> List[str]:
    areas = entry.get("subject-area", [])
    if isinstance(areas, list):
        return [a.get("$", "") for a in areas if isinstance(a, dict) and a.get("$")]
    if isinstance(areas, dict):
        return [areas.get("$", "")]
    return []


def reset_seen_ids() -> None:
    """Reset deduplication tracker between batch jobs."""
    global _seen_scopus_ids
    _seen_scopus_ids = set()
