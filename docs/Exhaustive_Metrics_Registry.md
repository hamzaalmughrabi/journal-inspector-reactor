# Exhaustive Metrics Registry: Journal & Author Risk Detection

This document identifies every mathematical metric, statistical indicator, and risk signal currently implemented across the entire system codebase.

---

## 1. Volume Dynamics (Velocity & Acceleration)
*   **[M1] Publication Growth Rate ($G$):** First-order velocity of output scaling.
*   **[M2] Publication Acceleration ($A$):** Second-order derivative of growth (The "Speed-up" factor).
*   **[M3] Explosion Score ($ES$):** Current volume vs. 5-year historical median.
*   **[M4] Field-Normalized Explosion:** $ES$ scaled by discipline-specific publishing norms (e.g., Medicine vs. Math).
*   **[M5] Volatility ($\sigma_{norm}$):** Normalized standard deviation of output over 5 years.
*   **[M6] Volume Shock ($S$):** Max/Min ratio within a 3-year rolling window.
*   **[M7] Normalized Slope ($\beta_{norm}$):** OLS Linear Regression slope normalized by mean frequency.

---

## 2. Citation Intelligence & Quality Signals
*   **[M8] Citation Coverage Ratio:** Percentage of indexing years that have registered citations.
*   **[M9] Citation Lag (Divergence):** Algorithmic detection of "Greed Growth" (Volume up, Impact flat).
*   **[M10] Citation Trend (Impact Slope):** Directional OLS trend of academic influence.
*   **[M11] Citation per Paper (CPP):** Average impact per published document.
*   **[M12] Citation Ratio Drop:** Detects YoY crashes ($>50\%$) in impact-per-paper.
*   **[M13] Citation Integrity (Anomaly):** High volume paired with zero-impact top articles (Paper Mill signature).
*   **[M14] Temporal Pattern Score:** AI detection of cyclical or "burst" publishing behavior.

---

## 3. Structural & Risk History Metrics
*   **[M15] Indexing Lifetime (Age):** Total years since the first Scopus record.
*   **[M16] Newborn Volume Spike:** Evaluates if journals $<3$ years old are exceeding $1,000$ papers/year.
*   **[M17] Special Issue Density:** Frequency of Special Issues relative to regular volumes ($>50$/year flag).
*   **[M18] Publisher Risk Ratio:** Global risk based on the publisher's history of discontinued journals.
*   **[M19] Local Publisher Risk:** Count of other journals from the same publisher removed from indices.

---

## 4. Decision & Calculation Logic
*   **[M20] Math Risk Score:** Deterministic sum of 0-10 independent flags.
*   **[M21] Machine Learning Probability:** Probabilistic assessment from the ML classifier.
*   **[M22] Hybrid Risk Probability:** Weighted fusion ($0.4 \times Math + 0.6 \times ML$).
*   **[M23] Confidence Score:** Reliability weighting based on data density ($N/8$).
*   **[M24] Reputation Damping Factor:** $0.3\times$ severity reduction for elite/institutional publishers.

---

## 5. Author Intelligence Metrics
*   **[M25] First Author Ratio:** Percentage of an author's works where they are the primary contributor.
*   **[M26] Author Average CPP:** Overall academic impact per paper at the author level.
*   **[M27] Author Publication Velocity:** Trend of author output over time.

---

## 6. Institutional Health (ZU Dashboard)
*   **[M28] Monthly Institutional Feed:** Real-time pulse of university research output.
*   **[M29] Institutional Growth Slope:** Aggregated growth trends at the university level.
