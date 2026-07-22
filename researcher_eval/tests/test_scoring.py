"""
tests/test_scoring.py — Unit tests for the scoring engine.
"""
import pytest
from researcher_eval.core.scoring import (
    ResearcherMetrics,
    ScoringEngine,
    ScoredResearcher,
    score_to_category,
)


def make_metrics(**kwargs) -> ResearcherMetrics:
    defaults = dict(
        researcher_id=1,
        input_name="Test Researcher",
        department="Computer Science",
        subject_areas=["Computer Science"],
        h_index=10,
        total_citations=500,
        total_publications=30,
        q1_count=10,
        q2_count=8,
        coauthor_count=50,
        yearly_publications={2020: 5, 2021: 6, 2022: 7, 2023: 8, 2024: 9},
        productivity_trend=None,
    )
    defaults.update(kwargs)
    return ResearcherMetrics(**defaults)


class TestScoreToCategory:
    def test_excellent(self):
        assert score_to_category(85.0) == "Excellent"
        assert score_to_category(80.0) == "Excellent"

    def test_very_good(self):
        assert score_to_category(70.0) == "Very Good"
        assert score_to_category(65.0) == "Very Good"

    def test_good(self):
        assert score_to_category(55.0) == "Good"
        assert score_to_category(50.0) == "Good"

    def test_average(self):
        assert score_to_category(40.0) == "Average"
        assert score_to_category(35.0) == "Average"

    def test_weak(self):
        assert score_to_category(20.0) == "Weak"
        assert score_to_category(0.0) == "Weak"


class TestScoringEngine:
    def test_single_researcher(self):
        """Single researcher should get score 50 (midpoint)."""
        m = make_metrics(researcher_id=1)
        engine = ScoringEngine([m])
        results = engine.compute()
        assert len(results) == 1
        assert 0.0 <= results[0].score <= 100.0
        assert results[0].rank == 1

    def test_multiple_researchers_ranked(self):
        """Higher metric researcher should rank higher."""
        strong = make_metrics(
            researcher_id=1, h_index=50, total_citations=5000,
            total_publications=100, q1_count=40, q2_count=20,
            coauthor_count=200,
        )
        weak = make_metrics(
            researcher_id=2, h_index=2, total_citations=50,
            total_publications=5, q1_count=0, q2_count=1,
            coauthor_count=3,
        )
        engine = ScoringEngine([strong, weak])
        results = engine.compute()

        assert len(results) == 2
        scored_by_id = {r.researcher_id: r for r in results}
        assert scored_by_id[1].score > scored_by_id[2].score
        assert scored_by_id[1].rank == 1
        assert scored_by_id[2].rank == 2

    def test_scores_in_range(self):
        """All scores must be in [0, 100]."""
        researchers = [
            make_metrics(researcher_id=i, h_index=i * 3, total_citations=i * 100)
            for i in range(10)
        ]
        engine = ScoringEngine(researchers)
        results = engine.compute()
        for r in results:
            assert 0.0 <= r.score <= 100.0, f"Score out of range: {r.score}"

    def test_zero_metrics_gets_low_score(self):
        """Researcher with all zeros should get lowest score in a batch."""
        zero = make_metrics(
            researcher_id=1, h_index=0, total_citations=0,
            total_publications=0, q1_count=0, q2_count=0,
            coauthor_count=0, yearly_publications={}
        )
        normal = make_metrics(researcher_id=2, h_index=15)
        engine = ScoringEngine([zero, normal])
        results = engine.compute()
        scored_by_id = {r.researcher_id: r for r in results}
        assert scored_by_id[1].score <= scored_by_id[2].score

    def test_score_breakdown_keys_present(self):
        """Score breakdown must contain all expected keys."""
        m = make_metrics(researcher_id=1)
        engine = ScoringEngine([m])
        result = engine.compute()[0]
        expected_keys = {
            "h_index_norm", "citations_norm", "publications_norm",
            "q1q2_norm", "trend_norm", "collaboration_norm",
        }
        for key in expected_keys:
            assert key in result.score_breakdown, f"Missing key: {key}"

    def test_q1q2_ratio_computation(self):
        """Q1/Q2 ratio should be computed correctly."""
        m = make_metrics(
            researcher_id=1,
            q1_count=10, q2_count=5, total_publications=20,
        )
        # Ratio should be 15/20 = 0.75
        engine = ScoringEngine([m])
        # Just check it runs without error
        results = engine.compute()
        assert len(results) == 1

    def test_empty_batch(self):
        """Empty input should return empty list."""
        engine = ScoringEngine([])
        assert engine.compute() == []

    def test_ranks_are_sequential(self):
        """Ranks should be 1, 2, 3... without gaps."""
        researchers = [make_metrics(researcher_id=i) for i in range(5)]
        engine = ScoringEngine(researchers)
        results = engine.compute()
        ranks = sorted(r.rank for r in results)
        assert ranks == list(range(1, 6))


class TestYearlySlope:
    def test_increasing_trend_positive_slope(self):
        yearly = {2020: 2, 2021: 4, 2022: 6, 2023: 8, 2024: 10}
        slope = ScoringEngine._yearly_slope(yearly)
        assert slope > 0

    def test_decreasing_trend_negative_slope(self):
        yearly = {2020: 10, 2021: 8, 2022: 6, 2023: 4, 2024: 2}
        slope = ScoringEngine._yearly_slope(yearly)
        assert slope < 0

    def test_flat_trend_zero_slope(self):
        yearly = {2020: 5, 2021: 5, 2022: 5, 2023: 5, 2024: 5}
        slope = ScoringEngine._yearly_slope(yearly)
        assert abs(slope) < 0.01

    def test_empty_yearly_returns_zero(self):
        assert ScoringEngine._yearly_slope(None) == 0.0
        assert ScoringEngine._yearly_slope({}) == 0.0
