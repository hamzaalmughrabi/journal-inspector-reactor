# Journal Risk Detection System: Technical Architecture & Metric Validation

## 1. Introduction
The Journal Risk Detection System is a multi-layered analytical engine designed to protect institutional research integrity. It scans journal metadata (Scopus API) to identify "predatory" or suspicious publishing behaviors through deterministic mathematical models, machine learning, and AI-driven interpretation.

---

## 2. Core Risk Metrics (Exhaustive Analysis)
The system employs 11+ core metrics with specific mathematical thresholds extracted directly from the production backend (`app.py` and `ml_utils.py`).

### A. Volume Metrics (Advanced Dynamics)
*   **Publication Growth Rate ($G$):** $G > 1.0$ (100% Growth/Velocity).
*   **Publication Acceleration ($A$):** $A_t = G_t - G_{t-1}$. Detecting the second derivative of expansion.
*   **Linear Regression (Ordinary Least Squares):**
    The system calculates the optimal slope $\hat{\beta}$ to identify long-term trajectories:
    $$\hat{\beta} = \frac{\sum (x_i - \bar{x})(y_i - \bar{y})}{\sum (x_i - \bar{x})^2}$$
*   **Explosion Score ($ES$):** $ES > 3.0$ (Current vs. 5Y Median).
*   **Volume Shock ($S$):** $S > 5.0$ (Max/Min in 3Y Window).

### B. Quality & Impact Metrics
*   **Citation Lag Detection ($CL$):** Flag if Publication Growth > 100% AND Citation Growth < 10%.
*   **Citation per Paper (CPP):** Flag if CPP < 1.0 for High-Volume outlets.
*   **Author Contribution Ratio (FAR):** Normalizing first-author impact.

---

## 3. Advanced Decision Models

### Confidence & Reliability
*   **Data Density Model ($C$):**
    $$C = \min\left(1.0, \frac{N_{datapoints}}{8}\right)$$
    *Logic:* Weights the findings based on historical evidence.

### Scoring Logic
*   **Hybrid Risk Calibration ($H$):**
    $$H = (0.4 \times MathRisk_{norm}) + (0.6 \times MLProb)$$
*   **Reputation Damping ($D$):**
    If $Publisher = Elite$, then $FinalRisk = H \times 0.3$.

---

## 4. Real-World Case Studies (Exhaustive Trace)

### 🚩 Case 1: High Risk (The "Ecohumanism" Pattern)
*   **Journal**: *Journal of Ecohumanism* (**ISSN: 2752-6798**)
*   **Evidence**: Volume jumped from **14** to **1,616** papers.
*   **Explosion Score**: **115.4**.
*   **Acceleration**: High positive value (indicating rapid scaling).

### 🚩 Case 2: Structural Anomaly (Growth without Quality)
*   **Journal**: *Academic Radiology* (**ISSN: 1076-6332**)
*   **Evidence**: Sudden spike from **226** to **897** papers.
*   **Volume Shock**: **3.9**.
