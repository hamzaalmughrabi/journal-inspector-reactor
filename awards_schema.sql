-- ============================================================
-- Research Awards Module - Supabase Schema Migration
-- Continuous Flow Model (no award cycles, uses payment_runs)
-- Run this in Supabase SQL Editor (Dashboard > SQL Editor)
-- ============================================================

-- ============================================================
-- 1. SCOPUS SETTINGS
-- ============================================================
CREATE TABLE IF NOT EXISTS scopus_settings (
    id                    BIGSERIAL PRIMARY KEY,
    af_id                 TEXT NOT NULL,
    api_key               TEXT NOT NULL,
    inst_token            TEXT,
    base_url              TEXT DEFAULT 'https://api.elsevier.com/content/search/scopus',
    max_results           INTEGER DEFAULT 200,
    retry_attempts        INTEGER DEFAULT 3,
    retry_delay_sec       INTEGER DEFAULT 5,
    global_load_date_from DATE DEFAULT '2026-01-01',  -- scan start date
    is_active             BOOLEAN DEFAULT TRUE,
    created_at            TIMESTAMPTZ DEFAULT NOW(),
    updated_at            TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- 2. RESEARCH PAPERS
-- ============================================================
CREATE TABLE IF NOT EXISTS research_papers (
    id              BIGSERIAL PRIMARY KEY,
    scopus_id       TEXT UNIQUE NOT NULL,
    eid             TEXT,
    doi             TEXT,
    title           TEXT NOT NULL,
    abstract        TEXT,
    journal_name    TEXT,
    issn            TEXT,
    eissn           TEXT,
    publisher       TEXT,
    document_type   TEXT,
    subject_area    JSONB,
    citation_count  INTEGER DEFAULT 0,
    cover_date      DATE,
    pub_year        INTEGER,
    load_date       DATE,          -- KEY: LOAD-DATE from Scopus
    source_id       TEXT,
    quartile        TEXT DEFAULT 'N/A'
                    CHECK (quartile IN ('Q1','Q2','Q3','Q4','N/A')),
    percentile      NUMERIC(5,2),
    is_open_access  BOOLEAN DEFAULT FALSE,
    scopus_link     TEXT,
    funding_info    JSONB,
    language        TEXT,
    keywords        JSONB,
    first_import_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_papers_scopus_id     ON research_papers(scopus_id);
CREATE INDEX IF NOT EXISTS idx_papers_load_date     ON research_papers(load_date);
CREATE INDEX IF NOT EXISTS idx_papers_pub_year      ON research_papers(pub_year);
CREATE INDEX IF NOT EXISTS idx_papers_quartile      ON research_papers(quartile);
CREATE INDEX IF NOT EXISTS idx_papers_doc_type      ON research_papers(document_type);

-- ============================================================
-- 3. PAPER AUTHORS
-- ============================================================
CREATE TABLE IF NOT EXISTS paper_authors (
    id                  BIGSERIAL PRIMARY KEY,
    paper_id            BIGINT NOT NULL REFERENCES research_papers(id) ON DELETE CASCADE,
    scopus_author_id    TEXT,
    orcid               TEXT,
    full_name           TEXT,
    first_name          TEXT,
    last_name           TEXT,
    email               TEXT,
    affiliation         TEXT,
    country             TEXT,
    author_order        INTEGER,
    is_corresponding    BOOLEAN DEFAULT FALSE,
    is_first_author     BOOLEAN DEFAULT FALSE,
    faculty_member_id   TEXT,
    link_status         TEXT DEFAULT 'unmatched'
                        CHECK (link_status IN ('auto','manual','unmatched')),
    linked_at           TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_authors_paper_id         ON paper_authors(paper_id);
CREATE INDEX IF NOT EXISTS idx_authors_scopus_author_id ON paper_authors(scopus_author_id);
CREATE INDEX IF NOT EXISTS idx_authors_link_status      ON paper_authors(link_status);

-- ============================================================
-- 4. PAYMENT RUNS  (replaces award_cycles)
-- ============================================================
CREATE TABLE IF NOT EXISTS payment_runs (
    id              BIGSERIAL PRIMARY KEY,
    run_label       TEXT NOT NULL,          -- e.g. "July 2026 Payment"
    run_date        TIMESTAMPTZ DEFAULT NOW(),
    total_papers    INTEGER DEFAULT 0,
    total_authors   INTEGER DEFAULT 0,
    total_amount    NUMERIC(14,2) DEFAULT 0,
    status          TEXT DEFAULT 'finalized'
                    CHECK (status IN ('draft','finalized')),
    notes           TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_payment_runs_date ON payment_runs(run_date DESC);

-- ============================================================
-- 5. AWARD PAPERS  (one row per paper, no cycle)
-- ============================================================
CREATE TABLE IF NOT EXISTS award_papers (
    id                   BIGSERIAL PRIMARY KEY,
    paper_id             BIGINT NOT NULL REFERENCES research_papers(id) ON DELETE CASCADE,
    import_batch_id      TEXT,
    eligibility_status   TEXT DEFAULT 'pending'
                         CHECK (eligibility_status IN ('eligible','ineligible','pending','manual_review')),
    ineligibility_reason TEXT,
    review_status        TEXT DEFAULT 'pending'
                         CHECK (review_status IN ('pending','approved','rejected','modified')),
    reviewed_at          TIMESTAMPTZ,
    review_notes         TEXT,
    award_calculated     BOOLEAN DEFAULT FALSE,
    award_calculation_at TIMESTAMPTZ,
    payment_run_id       BIGINT REFERENCES payment_runs(id),
    paid_at              TIMESTAMPTZ,
    created_at           TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (paper_id)
);
CREATE INDEX IF NOT EXISTS idx_award_papers_paper_id      ON award_papers(paper_id);
CREATE INDEX IF NOT EXISTS idx_award_papers_eligibility   ON award_papers(eligibility_status);
CREATE INDEX IF NOT EXISTS idx_award_papers_review        ON award_papers(review_status);
CREATE INDEX IF NOT EXISTS idx_award_papers_payment_run   ON award_papers(payment_run_id);

-- ============================================================
-- 6. AWARD POLICIES  (all global, no cycle_id)
-- ============================================================
CREATE TABLE IF NOT EXISTS award_policies (
    id              BIGSERIAL PRIMARY KEY,
    policy_name     TEXT NOT NULL,
    policy_code     TEXT UNIQUE NOT NULL,
    condition_type  TEXT NOT NULL
                    CHECK (condition_type IN (
                        'quartile','percentile','citation_count',
                        'document_type','journal_type','author_role',
                        'author_count','affiliation','open_access','custom'
                    )),
    condition_value JSONB,
    award_amount    NUMERIC(12,2) DEFAULT 0,
    currency        TEXT DEFAULT 'JD',
    distribution_rule TEXT DEFAULT 'equal'
                    CHECK (distribution_rule IN (
                        'equal','weighted_by_order',
                        'corresponding_extra','first_author_extra','custom'
                    )),
    distribution_config JSONB,
    priority        INTEGER DEFAULT 1,
    is_combinable   BOOLEAN DEFAULT TRUE,
    is_active       BOOLEAN DEFAULT TRUE,
    notes           TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_policies_condition_type ON award_policies(condition_type);
CREATE INDEX IF NOT EXISTS idx_policies_is_active      ON award_policies(is_active);

-- ============================================================
-- 7. AWARD CALCULATIONS
-- ============================================================
CREATE TABLE IF NOT EXISTS award_calculations (
    id                  BIGSERIAL PRIMARY KEY,
    award_paper_id      BIGINT NOT NULL REFERENCES award_papers(id) ON DELETE CASCADE,
    paper_author_id     BIGINT NOT NULL REFERENCES paper_authors(id) ON DELETE CASCADE,
    faculty_member_id   TEXT,
    policy_id           BIGINT REFERENCES award_policies(id),
    gross_amount        NUMERIC(12,2),
    net_amount          NUMERIC(12,2),
    distribution_share  NUMERIC(5,2),
    calculation_reason  TEXT,
    calculation_at      TIMESTAMPTZ DEFAULT NOW(),
    status              TEXT DEFAULT 'draft'
                        CHECK (status IN ('draft','approved','rejected','paid')),
    approved_at         TIMESTAMPTZ,
    notes               TEXT
);
CREATE INDEX IF NOT EXISTS idx_calculations_award_paper ON award_calculations(award_paper_id);
CREATE INDEX IF NOT EXISTS idx_calculations_faculty      ON award_calculations(faculty_member_id);
CREATE INDEX IF NOT EXISTS idx_calculations_status       ON award_calculations(status);

-- ============================================================
-- 8. IMPORT BATCHES  (no cycle_id)
-- ============================================================
CREATE TABLE IF NOT EXISTS import_batches (
    id              TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
    scopus_query    TEXT NOT NULL,
    total_fetched   INTEGER DEFAULT 0,
    total_new       INTEGER DEFAULT 0,
    total_updated   INTEGER DEFAULT 0,
    total_skipped   INTEGER DEFAULT 0,
    total_errors    INTEGER DEFAULT 0,
    status          TEXT DEFAULT 'running'
                    CHECK (status IN ('running','completed','failed','partial')),
    started_at      TIMESTAMPTZ DEFAULT NOW(),
    completed_at    TIMESTAMPTZ,
    error_log       TEXT,
    initiated_by    TEXT
);
CREATE INDEX IF NOT EXISTS idx_batches_status ON import_batches(status);

-- ============================================================
-- 9. AUDIT LOG
-- ============================================================
CREATE TABLE IF NOT EXISTS award_audit_logs (
    id          BIGSERIAL PRIMARY KEY,
    table_name  TEXT,
    record_id   BIGINT,
    action      TEXT CHECK (action IN (
                    'import','update','delete','recalculate',
                    'approve','reject','modify','export'
                )),
    old_values  JSONB,
    new_values  JSONB,
    user_id     TEXT,
    ip_address  TEXT,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_audit_table_record ON award_audit_logs(table_name, record_id);
CREATE INDEX IF NOT EXISTS idx_audit_action        ON award_audit_logs(action);
CREATE INDEX IF NOT EXISTS idx_audit_created_at    ON award_audit_logs(created_at DESC);

-- ============================================================
-- SEED: Default Award Policies
-- ============================================================
INSERT INTO award_policies (policy_name, policy_code, condition_type, condition_value, award_amount, currency, distribution_rule, priority, is_combinable, notes)
VALUES
    ('Q1 Journal Award',       'Q1_BASE',    'quartile',       '{"quartile":"Q1"}',                  5000,  'JD', 'equal',              1, true,  'Base award for Q1 journals'),
    ('Q2 Journal Award',       'Q2_BASE',    'quartile',       '{"quartile":"Q2"}',                  3000,  'JD', 'equal',              2, true,  'Base award for Q2 journals'),
    ('Q3 Journal Award',       'Q3_BASE',    'quartile',       '{"quartile":"Q3"}',                  1500,  'JD', 'equal',              3, true,  'Base award for Q3 journals'),
    ('Q4 Journal Award',       'Q4_BASE',    'quartile',       '{"quartile":"Q4"}',                  750,   'JD', 'equal',              4, true,  'Base award for Q4 journals'),
    ('Top 10% Bonus',          'TOP10_BONUS','percentile',     '{"max_percentile":10}',              2000,  'JD', 'equal',              5, true,  'Additional bonus for top 10%'),
    ('Top 5% Bonus',           'TOP5_BONUS', 'percentile',     '{"max_percentile":5}',               3000,  'JD', 'equal',              6, true,  'Additional bonus for top 5%'),
    ('Top 1% Bonus',           'TOP1_BONUS', 'percentile',     '{"max_percentile":1}',               5000,  'JD', 'equal',              7, true,  'Additional bonus for top 1%'),
    ('High Citation Bonus',    'CITE_50',    'citation_count', '{"min_citations":50}',               1000,  'JD', 'equal',              8, true,  'Bonus for 50+ citations'),
    ('Corresponding Author',   'CORR_BONUS', 'author_role',    '{"role":"corresponding"}',           500,   'JD', 'corresponding_extra',9, true,  'Bonus for corresponding author role'),
    ('Open Access Bonus',      'OA_BONUS',   'open_access',    '{"is_open_access":true}',            500,   'JD', 'equal',              10, true, 'Bonus for open access papers')
ON CONFLICT (policy_code) DO NOTHING;

-- ============================================================
-- UPDATED_AT TRIGGER
-- ============================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trg_scopus_settings_updated_at
    BEFORE UPDATE ON scopus_settings
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE OR REPLACE TRIGGER trg_research_papers_updated_at
    BEFORE UPDATE ON research_papers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
