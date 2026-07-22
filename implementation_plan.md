# Expansion to the Universal 40-Metric Framework

This plan outlines the massive expansion of the Intellectual Repository Guard technical manual. We will move from 22 metrics to a comprehensive **40-Metric "Super Suite"**, providing the mathematical equations, decision thresholds, and scientific justifications for every single one.

## User Review Required

> [!IMPORTANT]
> The expansion will introduce categories that were previously qualitative (like Editorial Board and APC transparency) and convert them into **Quantitative Proxies** extractable from Scopus/OpenAlex/Crossref metadata.

## Proposed New Metric Categories (M1–M40)

### 1. Volume & Velocity (M1–M7 + New)
*   **M25: Issue-Level Consistency ($ILC$):** Variance in the number of papers per issue.
*   **M26: Page-Limit Violation Score ($PLV$):** Detecting papers with suspiciously short lengths (e.g., <2 pages).

### 2. Citation & Impact (M8–M14 + New)
*   **M27: Self-Citation Cartel Index ($SCCI$):** Percentage of citations coming from a small group of "partner" journals.
*   **M28: Citation Burst Intensity ($CBI$):** Detecting artificial citation spikes in the first 6 months.

### 3. Authorship & Network Inbreeding (M18–M20 + New)
*   **M29: Corresponding Author Domicile Skew ($CADS$):** Geographic concentration of lead authors vs. the journal's claimed headquarters.
*   **M30: Senior Editor/Author Overlap ($SEAO$):** Percentage of papers authored by the editorial board members themselves.

### 4. Metadata Integrity (M21–M22 + New)
*   **M31: ORCID Adoption Rate ($OAR$):** Percentage of authors with verified ORCIDs (Low OAR = Paper mill risk).
*   **M32: Reference List Entropy ($RLE$):** Statistical randomness of the bibliography (Detecting AI-generated refs).

### 5. Financial & Publishing Governance (New)
*   **M33: APC Volatility Index ($AVI$):** Frequency and scale of publication fee changes.
*   **M34: Peer-Review Velocity ($PRV$):** Median days from submission to acceptance.

## Proposed Changes

### [Component Name] Technical Documentation
I will rewrite the core manual to accommodate this larger framework.

#### [MODIFY] [Journal_Risk_Metrics.tex](file:///C:/Users/hamza/PycharmProjects/PythonProject4/docs/Journal_Risk_Metrics.tex)
- Restructure the document into 6 clear categories.
- Add 18+ new metrics with full LaTeX math blocks and tcolorboxes.
- Update the Empirical Validation Table to support a larger metric set (using sub-tables or a "Key Metric" subset).

#### [MODIFY] [Metric_Analytic_Review.md](file:///C:/Users/hamza/PycharmProjects/PythonProject4/docs/Metric_Analytic_Review.md)
- Update the comparative review to reflect the now-comprehensive 40-metric suite.
- Highlight the new "Metadata Entropy" and "Geographic Skew" as state-of-the-art indicators.

## Verification Plan

### Manual Verification
-   I will verify that all 40+ metrics have a unique ID and no overlaps.
-   I will ensure the LaTeX math is syntactically perfect for compilation.
-   I will cross-reference every new metric with established bibliometric research (providing citations).
