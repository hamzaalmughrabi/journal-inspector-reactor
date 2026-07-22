"""
core/scopus_client.py — Async Scopus API client with key rotation, retries, and caching.
Covers: Author Search, Author Profile, Author Publications endpoints.
"""
from __future__ import annotations

import hashlib
import json
import logging
from typing import Any, Dict, List, Optional, Tuple

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    before_sleep_log,
)

from researcher_eval.config import settings
from researcher_eval.core.key_rotator import get_rotator

logger = logging.getLogger(__name__)

# ── Endpoint constants ────────────────────────────────────────────────────────
AUTHOR_SEARCH_URL = f"{settings.scopus_base_url}/content/search/author"
SCOPUS_SEARCH_URL = f"{settings.scopus_base_url}/content/search/scopus"
AUTHOR_RETRIEVAL_URL = f"{settings.scopus_base_url}/content/author/author_id"


def _cache_key(endpoint: str, params: Dict) -> str:
    """Deterministic cache key from endpoint + sorted params."""
    raw = f"{endpoint}:{json.dumps(params, sort_keys=True)}"
    return hashlib.sha256(raw.encode()).hexdigest()


class ScopusAPIError(Exception):
    """Raised on unrecoverable Scopus API errors."""
    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class ScopusRateLimitError(Exception):
    """Raised on 429 — caller should retry with rotated key."""


class ScopusClient:
    """
    Async Scopus API client.
    - Uses httpx.AsyncClient for all HTTP calls
    - Integrates ScopusKeyRotator for key selection
    - Implements tenacity-based retry with backoff
    - All public methods return typed Python dicts/lists
    """

    def __init__(self):
        self._rotator = get_rotator()
        self._http: Optional[httpx.AsyncClient] = None

    async def __aenter__(self) -> "ScopusClient":
        self._http = httpx.AsyncClient(
            timeout=httpx.Timeout(settings.scopus_timeout),
            follow_redirects=True,
        )
        return self

    async def __aexit__(self, *args) -> None:
        if self._http:
            await self._http.aclose()

    # ── Low-level request ─────────────────────────────────────────────────────
    async def _request(
        self,
        url: str,
        params: Dict[str, Any],
        use_inst_token: bool = False,
    ) -> Dict[str, Any]:
        """
        Execute a single GET request with automatic key rotation.
        Raises ScopusRateLimitError on 429, ScopusAPIError on other failures.
        """
        api_key = await self._rotator.aget_key()
        headers = {
            "X-ELS-APIKey": api_key,
            "Accept": "application/json",
        }
        try:
            assert self._http is not None, "Client not initialized. Use async with."
            resp = await self._http.get(url, headers=headers, params=params)
        except httpx.RequestError as exc:
            raise ScopusAPIError(f"Network error: {exc}") from exc

        if resp.status_code == 200:
            return resp.json()
        elif resp.status_code == 429:
            await self._rotator.amark_rate_limited(api_key)
            raise ScopusRateLimitError(f"Rate limited on key ...{api_key[-6:]}")
        elif resp.status_code in (401, 403):
            self._rotator.mark_invalid(api_key)
            raise ScopusAPIError(f"Auth error ({resp.status_code}) for key ...{api_key[-6:]}", resp.status_code)
        elif resp.status_code == 404:
            return {}  # Not found — return empty, let caller decide
        else:
            raise ScopusAPIError(
                f"Scopus returned {resp.status_code}: {resp.text[:200]}", resp.status_code
            )

    async def _request_with_retry(self, url: str, params: Dict) -> Dict[str, Any]:
        """Wrapper with tenacity retry for rate-limit and transient errors."""
        attempts = settings.scopus_retry_attempts
        backoff = settings.scopus_retry_backoff

        for attempt in range(1, attempts + 1):
            try:
                return await self._request(url, params)
            except ScopusRateLimitError:
                if attempt < attempts:
                    wait = backoff ** attempt
                    logger.warning(f"Rate limited. Retrying in {wait:.1f}s (attempt {attempt}/{attempts})")
                    import asyncio
                    await asyncio.sleep(wait)
                else:
                    raise
            except ScopusAPIError as e:
                if attempt < attempts and e.status_code in (401, 403):
                    logger.warning(f"Key invalid (401/403). Retrying with next key (attempt {attempt}/{attempts})")
                    continue
                raise
            except ScopusAPIError:
                raise

        return {}

    # ── Public API ────────────────────────────────────────────────────────────

    async def search_authors(
        self,
        name: str,
        affil_id: Optional[str] = None,
        max_results: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Search for authors by name, optionally filtered by affiliation.
        Returns list of author candidates sorted by document count (desc).
        """
        query = f'AUTHLAST("{name.split()[-1]}") AND AUTHFIRST("{name.split()[0]}")'
        if affil_id:
            query += f" AND AF-ID({affil_id})"

        params = {
            "query": query,
            "count": max_results,
            "sort": "-document-count",
            "field": "dc:identifier,preferred-name,document-count,affiliation-current,subject-area",
        }

        data = await self._request_with_retry(AUTHOR_SEARCH_URL, params)
        entries = (
            data.get("search-results", {}).get("entry", [])
        )
        if isinstance(entries, list):
            return entries
        return []

    async def get_author_profile(self, scopus_id: str) -> Dict[str, Any]:
        """
        Retrieve full author profile by Scopus Author ID.
        Returns: h-index, citation count, document count, subject areas, etc.
        """
        url = f"{AUTHOR_RETRIEVAL_URL}/{scopus_id}"
        params = {
            "field": (
                "h-index,citation-count,document-count,"
                "affiliation-current,subject-area,preferred-name"
            ),
            "view": "ENHANCED",
        }
        data = await self._request_with_retry(url, params)
        return data.get("author-retrieval-response", [{}])[0] if data else {}

    async def get_author_publications(
        self,
        scopus_id: str,
        start_year: Optional[int] = None,
        max_results: int = 200,
    ) -> List[Dict[str, Any]]:
        """
        Fetch all publications for a Scopus author.
        Returns list of publication dicts with: eid, title, pub_year,
        citedby-count, prism:issn, prism:publicationName, dc:type, author list.
        """
        query = f"AU-ID({scopus_id})"
        if start_year:
            query += f" AND PUBYEAR > {start_year - 1}"

        all_pubs: List[Dict] = []
        start = 0
        page_size = 25

        # First call to get total count
        params = {
            "query": query,
            "count": 1,
            "field": "eid",
        }
        first = await self._request_with_retry(SCOPUS_SEARCH_URL, params)
        total = int(
            first.get("search-results", {}).get("opensearch:totalResults", 0)
        )
        total = min(total, 5000)  # Scopus API hard cap

        params_full = {
            "query": query,
            "count": page_size,
            "sort": "-pubyear",
            "field": (
                "eid,dc:title,prism:coverDate,citedby-count,"
                "prism:issn,prism:eIssn,prism:publicationName,"
                "dc:type,subtype,subtypeDescription,author"
            ),
        }

        import asyncio
        while start < min(total, max_results):
            params_full["start"] = start
            data = await self._request_with_retry(SCOPUS_SEARCH_URL, params_full)
            entries = data.get("search-results", {}).get("entry", [])
            if not entries:
                break
            all_pubs.extend(entries)
            start += page_size
            await asyncio.sleep(0.1)  # gentle pacing

        return all_pubs

    async def get_yearly_publication_counts(
        self,
        scopus_id: str,
        years: int = 5,
    ) -> Dict[int, int]:
        """
        Fetch per-year publication counts for the last N years.
        Uses individual count queries (one per year).
        """
        from datetime import datetime
        import asyncio

        current_year = datetime.now().year
        counts: Dict[int, int] = {}

        for year in range(current_year, current_year - years - 1, -1):
            params = {
                "query": f"AU-ID({scopus_id}) AND PUBYEAR IS {year}",
                "count": 0,
            }
            try:
                data = await self._request_with_retry(SCOPUS_SEARCH_URL, params)
                total = int(data.get("search-results", {}).get("opensearch:totalResults", 0))
                counts[year] = total
            except Exception as e:
                logger.warning(f"Failed to get count for year {year}: {e}")
                counts[year] = 0
            await asyncio.sleep(0.2)

        return counts

    async def search_author_by_name_global(
        self, name: str, max_results: int = 5
    ) -> List[Dict[str, Any]]:
        """Broader name search without affiliation constraint."""
        parts = name.strip().split()
        if len(parts) >= 2:
            last = parts[-1]
            first = parts[0]
            query = f'AUTHLAST("{last}") AND AUTHFIRST("{first}")'
        else:
            query = f'AUTHLASTNAME("{parts[0]}")'

        params = {
            "query": query,
            "count": max_results,
            "sort": "-document-count",
            "field": "dc:identifier,preferred-name,document-count,affiliation-current",
        }
        data = await self._request_with_retry(AUTHOR_SEARCH_URL, params)
        return data.get("search-results", {}).get("entry", []) or []
