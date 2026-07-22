import os, psycopg2
from dotenv import load_dotenv
load_dotenv()
conn = psycopg2.connect(os.getenv('DATABASE_URL'))
conn.autocommit = False
cur = conn.cursor()

steps = [
    # Drop old tables
    "DROP TABLE IF EXISTS award_calculations CASCADE",
    "DROP TABLE IF EXISTS award_papers CASCADE",
    "DROP TABLE IF EXISTS award_policies CASCADE",
    "DROP TABLE IF EXISTS import_batches CASCADE",
    "DROP TABLE IF EXISTS award_cycles CASCADE",
    "DROP TABLE IF EXISTS payment_runs CASCADE",

    # Add global_load_date_from to scopus_settings
    "ALTER TABLE scopus_settings ADD COLUMN IF NOT EXISTS global_load_date_from DATE DEFAULT '2026-01-01'",

    # payment_runs
    """CREATE TABLE IF NOT EXISTS payment_runs (
        id              BIGSERIAL PRIMARY KEY,
        run_label       TEXT NOT NULL,
        run_date        TIMESTAMPTZ DEFAULT NOW(),
        total_papers    INTEGER DEFAULT 0,
        total_authors   INTEGER DEFAULT 0,
        total_amount    NUMERIC(14,2) DEFAULT 0,
        status          TEXT DEFAULT 'finalized' CHECK (status IN ('draft','finalized')),
        notes           TEXT,
        created_at      TIMESTAMPTZ DEFAULT NOW()
    )""",
    "CREATE INDEX IF NOT EXISTS idx_payment_runs_date ON payment_runs(run_date DESC)",

    # award_papers (unique on paper_id, no cycle_id)
    """CREATE TABLE IF NOT EXISTS award_papers (
        id                   BIGSERIAL PRIMARY KEY,
        paper_id             BIGINT NOT NULL REFERENCES research_papers(id) ON DELETE CASCADE,
        import_batch_id      TEXT,
        eligibility_status   TEXT DEFAULT 'pending' CHECK (eligibility_status IN ('eligible','ineligible','pending','manual_review')),
        ineligibility_reason TEXT,
        review_status        TEXT DEFAULT 'pending' CHECK (review_status IN ('pending','approved','rejected','modified')),
        reviewed_at          TIMESTAMPTZ,
        review_notes         TEXT,
        award_calculated     BOOLEAN DEFAULT FALSE,
        award_calculation_at TIMESTAMPTZ,
        payment_run_id       BIGINT REFERENCES payment_runs(id),
        paid_at              TIMESTAMPTZ,
        created_at           TIMESTAMPTZ DEFAULT NOW(),
        UNIQUE (paper_id)
    )""",
    "CREATE INDEX IF NOT EXISTS idx_award_papers_paper_id    ON award_papers(paper_id)",
    "CREATE INDEX IF NOT EXISTS idx_award_papers_eligibility ON award_papers(eligibility_status)",
    "CREATE INDEX IF NOT EXISTS idx_award_papers_review      ON award_papers(review_status)",
    "CREATE INDEX IF NOT EXISTS idx_award_papers_payment_run ON award_papers(payment_run_id)",

    # award_policies (global, no cycle_id)
    """CREATE TABLE IF NOT EXISTS award_policies (
        id              BIGSERIAL PRIMARY KEY,
        policy_name     TEXT NOT NULL,
        policy_code     TEXT UNIQUE NOT NULL,
        condition_type  TEXT NOT NULL,
        condition_value JSONB,
        award_amount    NUMERIC(12,2) DEFAULT 0,
        currency        TEXT DEFAULT 'JD',
        distribution_rule TEXT DEFAULT 'equal',
        distribution_config JSONB,
        priority        INTEGER DEFAULT 1,
        is_combinable   BOOLEAN DEFAULT TRUE,
        is_active       BOOLEAN DEFAULT TRUE,
        notes           TEXT,
        created_at      TIMESTAMPTZ DEFAULT NOW()
    )""",

    # import_batches (no cycle_id)
    """CREATE TABLE IF NOT EXISTS import_batches (
        id              TEXT PRIMARY KEY DEFAULT gen_random_uuid()::text,
        scopus_query    TEXT NOT NULL,
        total_fetched   INTEGER DEFAULT 0,
        total_new       INTEGER DEFAULT 0,
        total_updated   INTEGER DEFAULT 0,
        total_skipped   INTEGER DEFAULT 0,
        total_errors    INTEGER DEFAULT 0,
        status          TEXT DEFAULT 'running' CHECK (status IN ('running','completed','failed','partial')),
        started_at      TIMESTAMPTZ DEFAULT NOW(),
        completed_at    TIMESTAMPTZ,
        error_log       TEXT,
        initiated_by    TEXT
    )""",

    # award_calculations
    """CREATE TABLE IF NOT EXISTS award_calculations (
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
        status              TEXT DEFAULT 'draft' CHECK (status IN ('draft','approved','rejected','paid')),
        approved_at         TIMESTAMPTZ,
        notes               TEXT
    )""",
    "CREATE INDEX IF NOT EXISTS idx_calculations_award_paper ON award_calculations(award_paper_id)",
    "CREATE INDEX IF NOT EXISTS idx_calculations_faculty      ON award_calculations(faculty_member_id)",
    "CREATE INDEX IF NOT EXISTS idx_calculations_status       ON award_calculations(status)",

    # Seed policies
    """INSERT INTO award_policies (policy_name, policy_code, condition_type, condition_value, award_amount, currency, distribution_rule, priority, is_combinable, notes)
    VALUES
        ('Q1 Journal Award',     'Q1_BASE',    'quartile',       '{"quartile":"Q1"}',       5000, 'JD', 'equal',              1, true, 'Base award for Q1 journals'),
        ('Q2 Journal Award',     'Q2_BASE',    'quartile',       '{"quartile":"Q2"}',       3000, 'JD', 'equal',              2, true, 'Base award for Q2 journals'),
        ('Q3 Journal Award',     'Q3_BASE',    'quartile',       '{"quartile":"Q3"}',       1500, 'JD', 'equal',              3, true, 'Base award for Q3 journals'),
        ('Q4 Journal Award',     'Q4_BASE',    'quartile',       '{"quartile":"Q4"}',        750, 'JD', 'equal',              4, true, 'Base award for Q4 journals'),
        ('Top 10% Bonus',        'TOP10_BONUS','percentile',     '{"max_percentile":10}',   2000, 'JD', 'equal',              5, true, 'Bonus for top 10%'),
        ('Top 5% Bonus',         'TOP5_BONUS', 'percentile',     '{"max_percentile":5}',    3000, 'JD', 'equal',              6, true, 'Bonus for top 5%'),
        ('Top 1% Bonus',         'TOP1_BONUS', 'percentile',     '{"max_percentile":1}',    5000, 'JD', 'equal',              7, true, 'Bonus for top 1%'),
        ('High Citation Bonus',  'CITE_50',    'citation_count', '{"min_citations":50}',    1000, 'JD', 'equal',              8, true, 'Bonus for 50+ citations'),
        ('Corresponding Author', 'CORR_BONUS', 'author_role',    '{"role":"corresponding"}', 500, 'JD', 'corresponding_extra',9, true, 'Bonus for corresponding author'),
        ('Open Access Bonus',    'OA_BONUS',   'open_access',    '{"is_open_access":true}',  500, 'JD', 'equal',             10, true, 'Bonus for open access')
    ON CONFLICT (policy_code) DO NOTHING""",
]

for i, sql in enumerate(steps):
    try:
        cur.execute(sql)
        print(f"[{i+1}/{len(steps)}] OK: {sql[:60].strip()}")
    except Exception as e:
        print(f"[{i+1}/{len(steps)}] ERROR: {e}")
        conn.rollback()
        raise

conn.commit()
print("\n✅ Migration complete! All tables created successfully.")

cur.close()
conn.close()
