# Technical System Architecture: Journal Risk Detection System

## 1. System Overview
The Journal Risk Detection System is a multi-layered analytical engine designed to protect institutional research integrity. It scans journal metadata (primarily from the Scopus API) to identify "predatory" or suspicious publishing behaviors through a combination of deterministic mathematical models, machine learning, and AI-driven interpretation.

---

## 2. Core Algorithms & Mathematical Equations

The engine evaluates each journal using 11+ metrics. Below are the exact formulas as implemented in the system's backend (`app.py` and `ml_utils.py`).

### A. Volume Metrics (Advanced Dynamics)
*   **Publication Growth Rate ($G$):**
    $$G_t = \frac{P_t - P_{t-1}}{P_{t-1}}$$
    *Logic:* Identifies first-order velocity. Threshold: **$G > 1.0$**.
*   **Publication Acceleration ($A$):**
    $$A_t = G_t - G_{t-1}$$
    *Logic:* The second derivative of publication volume. High acceleration indicates an aggressive "scaling up" phase, often seen in newly converted predatory outlets.
*   **Linear Regression Trend (Ordinary Least Squares):**
    The system fits a line $y = \beta x + \alpha$ to the volume data. Specifically, it calculates the **Normalized Slope** ($\beta_{norm}$):
    $$\hat{\beta} = \frac{\sum (x_i - \bar{x})(y_i - \bar{y})}{\sum (x_i - \bar{x})^2}, \quad \beta_{norm} = \frac{\hat{\beta}}{\mu_y}$$
    *Logic:* Indicates the long-term stable growth or decline.
*   **Explosion Score ($ES$):**
    $$ES = \frac{P_{current}}{\text{Median}(P_{history})}$$
*   **Volatility ($\sigma_{norm}$):**
    $$\sigma_{norm} = \frac{\sqrt{\frac{1}{N}\sum (x_i - \mu)^2}}{\mu}$$
    *Logic:* Standard deviation normalized by the mean. Threshold: **$> 0.6$**.

### B. Quality & Impact Metrics
*   **Citation Lag Detection ($CL$):**
    $$\text{Flag IF } (G_{pub} > 1.0) \text{ AND } (G_{cite} < 0.1)$$
    *Logic:* Detects volume growth that is unsupported by academic impact.
*   **Citation per Paper (CPP):**
    $$CPP = \frac{\sum Citations}{\sum Publications}$$
    *Logic:* Measures average article influence.

### C. Author & Institutional Analytics
*   **First Author Ratio ($FAR$):**
    $$FAR = \frac{count(FirstAuthorPublications)}{count(TotalPublications)}$$
    *Logic:* Identifies the contribution profile of an author within the context of journal output.

---

## 3. Step-by-Step Decision Logic & Flow

### Phase 1: Data Ingestion
1.  **Input**: ISSN or Author ID.
2.  **Normalization**: ISSN extraction and validation.
3.  **Batching**: Parallel processing of 20 journals/authors.

### Phase 2: The "Mathematical Brain"
1.  **Metric Calculation**: Deterministic calculation of velocity and acceleration.
2.  **Confidence Score Model ($C$):**
    $$C = \min\left(1.0, \frac{N_{datapoints}}{8}\right)$$
    *Logic:* Mathematical reliability score. A decision based on only 2 years of data is weighted significantly lower than one based on 8+ years.

### Phase 3: Hybrid Scoring & AI Interpretation
1.  **Hybrid Calibration ($H$):**
    $$H = (0.4 \times MathRisk_{norm}) + (0.6 \times MLProb)$$
2.  **Reputation Damping ($D$):**
    If $Publisher \in \text{Elite List}$, then $FinalRisk = H \times 0.3$.
    *Logic:* A "reputation filter" to reduce false positives for established institutions.
3.  **AI Reasoning**: GPT-4o-mini adds professional context for university leadership.

---

## 4. Error Handling & Fallback Mechanisms
*   **Exponential Backoff with Jitter:**
    $$Wait = 2^{attempt} + random(0, 2)$$
    *Logic:* Ensures API reliability during network congestion.

---

## 5. Real-World Case Studies
(Refer to the Journal Risk Metrics report for the full trace of Ecohumanism and Academic Radiology).
