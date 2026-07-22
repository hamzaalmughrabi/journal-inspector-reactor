"""
core/key_rotator.py — Thread-safe, async-safe Scopus API key rotation with
per-key rate-limit tracking and cool-down.
"""
from __future__ import annotations

import asyncio
import logging
import threading
import time
from dataclasses import dataclass, field
from typing import List, Optional

logger = logging.getLogger(__name__)


@dataclass
class KeyState:
    key: str
    use_count: int = 0
    error_count: int = 0
    cooldown_until: float = 0.0  # epoch time
    last_used: float = 0.0

    @property
    def is_available(self) -> bool:
        return time.monotonic() >= self.cooldown_until

    @property
    def cooldown_remaining(self) -> float:
        remaining = self.cooldown_until - time.monotonic()
        return max(0.0, remaining)


class ScopusKeyRotator:
    """
    Thread-safe round-robin key rotator with:
    - Rate-limit cool-down (429 → cooldown for N seconds)
    - Automatic rotation to next available key
    - Per-key usage tracking
    """

    DEFAULT_COOLDOWN_SECONDS = 60.0
    MIN_REQUEST_INTERVAL = 0.35  # seconds between uses of the same key

    def __init__(self, keys: List[str], cooldown_seconds: float = DEFAULT_COOLDOWN_SECONDS):
        if not keys:
            raise ValueError("At least one Scopus API key is required.")
        self._states: List[KeyState] = [KeyState(key=k) for k in keys]
        self._index: int = 0
        self._lock = threading.Lock()
        self._async_lock: Optional[asyncio.Lock] = None
        self._cooldown_seconds = cooldown_seconds
        logger.info(f"KeyRotator initialized with {len(keys)} key(s).")

    def _get_async_lock(self) -> asyncio.Lock:
        """Lazily create async lock in the running event loop."""
        if self._async_lock is None:
            self._async_lock = asyncio.Lock()
        return self._async_lock

    # ── Synchronous (thread) API ──────────────────────────────────────────────
    def get_key(self) -> str:
        """Round-robin: get the next available key (blocking)."""
        with self._lock:
            return self._get_next_key_locked()

    def mark_rate_limited(self, key: str) -> None:
        """Call when a 429 is received for this key."""
        with self._lock:
            for state in self._states:
                if state.key == key:
                    state.error_count += 1
                    state.cooldown_until = time.monotonic() + self._cooldown_seconds
                    logger.warning(
                        f"Key ...{key[-6:]} rate-limited. "
                        f"Cooldown for {self._cooldown_seconds}s."
                    )
                    break

    def mark_invalid(self, key: str) -> None:
        """Permanently disable a key (401 / 403 response)."""
        with self._lock:
            for state in self._states:
                if state.key == key:
                    state.cooldown_until = float("inf")
                    logger.error(f"Key ...{key[-6:]} marked invalid (auth error). Disabled.")
                    break

    # ── Async API ─────────────────────────────────────────────────────────────
    async def aget_key(self) -> str:
        """Async version of get_key()."""
        async with self._get_async_lock():
            # Run sync logic in thread-safe way
            loop = asyncio.get_running_loop()
            return await loop.run_in_executor(None, self.get_key)

    async def amark_rate_limited(self, key: str) -> None:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, self.mark_rate_limited, key)

    # ── Internal ──────────────────────────────────────────────────────────────
    def _get_next_key_locked(self) -> str:
        """Must be called with self._lock held."""
        n = len(self._states)
        tried = 0
        while tried < n:
            state = self._states[self._index]
            self._index = (self._index + 1) % n
            if state.is_available:
                now = time.monotonic()
                # Enforce minimum interval per key
                wait = self.MIN_REQUEST_INTERVAL - (now - state.last_used)
                if wait > 0:
                    time.sleep(wait)
                state.last_used = time.monotonic()
                state.use_count += 1
                return state.key
            tried += 1

        # All keys on cooldown — wait for the one with shortest cooldown
        min_state = min(self._states, key=lambda s: s.cooldown_until)
        wait = max(0.0, min_state.cooldown_until - time.monotonic())
        logger.warning(f"All keys on cooldown. Waiting {wait:.1f}s for key ...{min_state.key[-6:]}")
        time.sleep(wait + 0.1)
        min_state.last_used = time.monotonic()
        min_state.use_count += 1
        return min_state.key

    def stats(self) -> List[dict]:
        """Return per-key usage stats."""
        with self._lock:
            return [
                {
                    "key_suffix": f"...{s.key[-6:]}",
                    "use_count": s.use_count,
                    "error_count": s.error_count,
                    "available": s.is_available,
                    "cooldown_remaining_s": round(s.cooldown_remaining, 1),
                }
                for s in self._states
            ]


# ── Module-level singleton (initialized on first import) ──────────────────────
_rotator: Optional[ScopusKeyRotator] = None


def get_rotator() -> ScopusKeyRotator:
    """Return (or lazily create) the module-level key rotator."""
    global _rotator
    if _rotator is None:
        from researcher_eval.config import settings
        _rotator = ScopusKeyRotator(keys=settings.scopus_keys)
    return _rotator
