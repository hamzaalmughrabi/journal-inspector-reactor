"""
core/scoring.py — Weighted scientific score computation (0-100).

Weights:
    h-index         → 25%
    citations       → 20%
    publications    → 15%
    Q1/Q2 ratio     → 20%
    productivity    → 10%
    collaboration   → 10%

Normalization: percentile rank within the batch.
For numeric metrics, log1p transform is applied before percentile to handle
heavy-tailed distributions common in citation counts.
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy import stats

from researcher_eval.config import settings

logger = logging.getLogger(__name__)


# ── Data Transfer Objects ─────────────────────────────────────────────────────
@dataclass
class ResearcherMetrics:
    researcher_id: int
    input_name: str
    department: Optional[str]
    subject_areas: Optional[List[str]]

    h_index: Optional[int]
    total_citations: Optional[int]
    total_publications: Optional[int]
    q1_count: Optional[int]
    q2_count: Optional[int]
    coauthor_count: Optional[int]
    yearly_publications: Optional[Dict[int, int]]  # {year: count}
    productivity_trend: Optional[float]  # pre-computed slope, or None


@dataclass
class ScoredResearcher:
    researcher_id: int
    score: float              # 0–100
    rank: int
    category: str             # Excellent / Very Good / Good / Average / Weak
    score_breakdown: Dict[str, float]   # component raw + weighted scores
    productivity_trend: float


# ── Category thresholds ───────────────────────────────────────────────────────
CATEGORY_THRESHOLDS = [
    (80.0, "Excellent"),
    (65.0, "Very Good"),
    (50.0, "Good"),
    (35.0, "Average"),
    (0.0,  "Weak"),
]


def score_to_category(score: float) -> str:
    for threshold, label in CATEGORY_THRESHOLDS:
        if score >= threshold:
            return label
    return "Weak"


# ── Scoring Engine ────────────────────────────────────────────────────────────
class ScoringEngine:
    """
    Computes normalized, weighted scores for a batch of researchers.

    Usage:
        engine = ScoringEngine(researchers_metrics)
        results = engine.compute()
    """

    def __init__(self, metrics_list: List[ResearcherMetrics]):
        self.metrics = metrics_list
        self.weights = {
            "h_index":       settings.weight_h_index,
            "citations":     settings.weight_citations,
            "publications":  settings.weight_publications,
            "q1q2_ratio":    settings.weight_q1q2_ratio,
            "trend":         settings.weight_trend,
            "collaboration": settings.weight_collaboration,
        }
        # Validate weights sum to ~1.0
        total = sum(self.weights.values())
        if abs(total - 1.0) > 0.01:
            logger.warning(f"Score weights sum to {total:.3f} (expected 1.0)")

    def compute(self) -> List[ScoredResearcher]:
        """Main entry: score, rank, and classify all researchers."""
        if not self.metrics:
            return []

        # Build raw arrays
        h_vals        = self._extract(lambda r: r.h_index)
        cit_vals      = self._extract(lambda r: r.total_citations)
        pub_vals      = self._extract(lambda r: r.total_publications)
        collab_vals   = self._extract(lambda r: r.coauthor_count)
        q1q2_vals     = self._compute_q1q2_ratios()
        trend_vals    = self._compute_trends()

        # Normalize to [0, 1]
        h_norm        = self._percentile_norm(h_vals, log=False)
        cit_norm      = self._percentile_norm(cit_vals, log=True)
        pub_norm      = self._percentile_norm(pub_vals, log=True)
        collab_norm   = self._percentile_norm(collab_vals, log=True)
        q1q2_norm     = self._clamp_array(q1q2_vals)
        trend_norm    = self._normalize_trend(trend_vals)

        scored: List[ScoredResearcher] = []
        for i, m in enumerate(self.metrics):
            breakdown = {
                "h_index_raw":        h_vals[i],
                "citations_raw":      cit_vals[i],
                "publications_raw":   pub_vals[i],
                "q1q2_ratio_raw":     q1q2_vals[i],
                "trend_raw":          trend_vals[i],
                "collaboration_raw":  collab_vals[i],
                "h_index_norm":       round(h_norm[i], 4),
                "citations_norm":     round(cit_norm[i], 4),
                "publications_norm":  round(pub_norm[i], 4),
                "q1q2_norm":          round(q1q2_norm[i], 4),
                "trend_norm":         round(trend_norm[i], 4),
                "collaboration_norm": round(collab_norm[i], 4),
            }

            raw_score = (
                h_norm[i]       * self.weights["h_index"] +
                cit_norm[i]     * self.weights["citations"] +
                pub_norm[i]     * self.weights["publications"] +
                q1q2_norm[i]    * self.weights["q1q2_ratio"] +
                trend_norm[i]   * self.weights["trend"] +
                collab_norm[i]  * self.weights["collaboration"]
            )
            score = round(raw_score * 100.0, 2)
            score = max(0.0, min(100.0, score))

            scored.append(ScoredResearcher(
                researcher_id=m.researcher_id,
                score=score,
                rank=0,  # set after sorting
                category=score_to_category(score),
                score_breakdown=breakdown,
                productivity_trend=round(trend_vals[i], 4),
            ))

        # Assign ranks (highest score = rank 1)
        scored.sort(key=lambda x: x.score, reverse=True)
        for rank, s in enumerate(scored, start=1):
            s.rank = rank

        return scored

    # ── Extraction helpers ─────────────────────────────────────────────────────
    def _extract(self, fn) -> np.ndarray:
        """Extract a numeric feature, replacing None/NaN with 0."""
        vals = []
        for m in self.metrics:
            try:
                v = fn(m)
                vals.append(float(v) if v is not None else 0.0)
            except Exception:
                vals.append(0.0)
        return np.array(vals, dtype=float)

    def _compute_q1q2_ratios(self) -> np.ndarray:
        ratios = []
        for m in self.metrics:
            q1 = m.q1_count or 0
            q2 = m.q2_count or 0
            total = m.total_publications or 0
            if total > 0:
                ratios.append((q1 + q2) / total)
            else:
                ratios.append(0.0)
        return np.array(ratios, dtype=float)

    def _compute_trends(self) -> np.ndarray:
        """
        Compute productivity trend as linear regression slope over yearly counts.
        Positive slope → growing output → higher score.
        """
        slopes = []
        for m in self.metrics:
            slope = self._yearly_slope(m.yearly_publications)
            slopes.append(slope)
        return np.array(slopes, dtype=float)

    @staticmethod
    def _yearly_slope(yearly: Optional[Dict[int, int]]) -> float:
        if not yearly or len(yearly) < 2:
            return 0.0
        years = sorted(yearly.keys())
        counts = [yearly[y] for y in years]
        # Normalize years to avoid large number issues
        x = np.array(years) - years[0]
        y = np.array(counts, dtype=float)
        if np.std(x) == 0:
            return 0.0
        slope, _, _, _, _ = stats.linregress(x, y)
        return float(slope)

    # ── Normalization helpers ──────────────────────────────────────────────────
    @staticmethod
    def _percentile_norm(arr: np.ndarray, log: bool = False) -> np.ndarray:
        """Map values to [0,1] via percentile rank."""
        n = len(arr)
        if n == 0:
            return arr
        if n == 1:
            return np.array([0.5])  # single researcher → midpoint

        transformed = np.log1p(arr) if log else arr.copy()

        # Percentile rank: each value's rank in [0, 1]
        ranks = np.zeros(n)
        for i, v in enumerate(transformed):
            # Fraction of values strictly less than v
            ranks[i] = np.sum(transformed < v) / (n - 1) if n > 1 else 0.5
        return np.clip(ranks, 0.0, 1.0)

    @staticmethod
    def _clamp_array(arr: np.ndarray) -> np.ndarray:
        """Clamp values to [0, 1]."""
        return np.clip(arr, 0.0, 1.0)

    @staticmethod
    def _normalize_trend(arr: np.ndarray) -> np.ndarray:
        """
        Map trend slopes to [0, 1].
        Negative slope → toward 0, positive → toward 1.
        Uses sigmoid-like mapping centered at 0.
        """
        if len(arr) == 0:
            return arr
        std = np.std(arr)
        if std == 0:
            return np.full_like(arr, 0.5)
        # Standardize then apply sigmoid
        z = (arr - np.mean(arr)) / (std + 1e-9)
        sigmoid = 1.0 / (1.0 + np.exp(-z))
        return np.clip(sigmoid, 0.0, 1.0)
