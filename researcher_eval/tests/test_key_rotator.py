"""
tests/test_key_rotator.py — Unit tests for the Scopus key rotator.
"""
import time
import pytest
from researcher_eval.core.key_rotator import ScopusKeyRotator


class TestKeyRotatorInit:
    def test_requires_at_least_one_key(self):
        with pytest.raises(ValueError):
            ScopusKeyRotator([])

    def test_single_key(self):
        r = ScopusKeyRotator(["key1"])
        assert r.get_key() == "key1"

    def test_multiple_keys(self):
        r = ScopusKeyRotator(["key1", "key2", "key3"])
        assert r is not None


class TestRoundRobin:
    def test_cycles_through_keys(self):
        r = ScopusKeyRotator(["a", "b", "c"])
        # Override MIN_REQUEST_INTERVAL to avoid sleep in tests
        r.MIN_REQUEST_INTERVAL = 0.0
        keys_seen = [r.get_key() for _ in range(6)]
        # Each key should appear exactly twice
        assert keys_seen.count("a") == 2
        assert keys_seen.count("b") == 2
        assert keys_seen.count("c") == 2

    def test_single_key_always_returns_same(self):
        r = ScopusKeyRotator(["only_key"])
        r.MIN_REQUEST_INTERVAL = 0.0
        for _ in range(5):
            assert r.get_key() == "only_key"


class TestRateLimiting:
    def test_mark_rate_limited_sets_cooldown(self):
        r = ScopusKeyRotator(["key1", "key2"], cooldown_seconds=60.0)
        r.mark_rate_limited("key1")
        # Find key1 state
        state = next(s for s in r._states if s.key == "key1")
        assert not state.is_available
        assert state.cooldown_remaining > 50  # close to 60s

    def test_rate_limited_key_is_skipped(self):
        r = ScopusKeyRotator(["key1", "key2"], cooldown_seconds=60.0)
        r.MIN_REQUEST_INTERVAL = 0.0
        r.mark_rate_limited("key1")
        # Should always return key2 since key1 is on cooldown
        for _ in range(3):
            key = r.get_key()
            assert key == "key2"

    def test_mark_invalid_permanently_disables(self):
        r = ScopusKeyRotator(["bad_key", "good_key"])
        r.MIN_REQUEST_INTERVAL = 0.0
        r.mark_invalid("bad_key")
        state = next(s for s in r._states if s.key == "bad_key")
        assert state.cooldown_until == float("inf")
        # Should always use good_key
        for _ in range(3):
            assert r.get_key() == "good_key"


class TestStats:
    def test_stats_returns_list(self):
        r = ScopusKeyRotator(["k1", "k2"])
        r.MIN_REQUEST_INTERVAL = 0.0
        r.get_key()
        r.get_key()
        stats = r.stats()
        assert len(stats) == 2
        for s in stats:
            assert "key_suffix" in s
            assert "use_count" in s
            assert "error_count" in s
            assert "available" in s

    def test_use_count_increments(self):
        r = ScopusKeyRotator(["key1"])
        r.MIN_REQUEST_INTERVAL = 0.0
        for _ in range(5):
            r.get_key()
        stats = r.stats()
        assert stats[0]["use_count"] == 5


class TestKeyStateSuffix:
    def test_key_suffix_last_6_chars(self):
        r = ScopusKeyRotator(["abcdefghij"])
        r.MIN_REQUEST_INTERVAL = 0.0
        stats = r.stats()
        assert stats[0]["key_suffix"] == "...efghij"
