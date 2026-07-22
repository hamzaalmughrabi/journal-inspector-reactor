"""
standalone_runner.py — Self-contained local runner for Windows.

Runs the complete researcher evaluation pipeline WITHOUT needing:
- Redis (Celery tasks run synchronously inline)
- Docker
- PostgreSQL (uses SQLite locally)

Perfect for: development, testing, demos on Windows.

Usage:
    python researcher_eval/standalone_runner.py --input sample.csv

Or launch the Streamlit dashboard:
    streamlit run researcher_eval/dashboard/standalone_dashboard.py
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

# ── Setup paths ───────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent  # PythonProject4/
sys.path.insert(0, str(BASE_DIR))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("standalone")

# ── SQLite local database ─────────────────────────────────────────────────────
DB_PATH = BASE_DIR / "researcher_eval" / "local_eval.db"


def init_sqlite_db():
    """Create SQLite tables for local storage."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS batch_jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT,
            status TEXT DEFAULT 'pending',
            total INTEGER DEFAULT 0,
            processed INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now')),
            completed_at TEXT
        );

        CREATE TABLE IF NOT EXISTS researchers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER,
            input_name TEXT,
            canonical_name TEXT,
            scopus_id TEXT,
            department TEXT,
            affiliation TEXT,
            subject_areas TEXT,  -- JSON
            is_resolved INTEGER DEFAULT 0,
            resolution_note TEXT,
            h_index INTEGER,
            total_citations INTEGER,
            total_publications INTEGER,
            q1_count INTEGER,
            q2_count INTEGER,
            q1q2_ratio REAL,
            coauthor_count INTEGER,
            yearly_publications TEXT,  -- JSON
            productivity_trend REAL,
            score REAL,
            rank INTEGER,
            category TEXT,
            score_breakdown TEXT,  -- JSON
            ai_summary TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS publications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            researcher_id INTEGER,
            eid TEXT,
            title TEXT,
            pub_year INTEGER,
            journal_name TEXT,
            issn TEXT,
            sjr_quartile TEXT,
            citations INTEGER,
            doc_type TEXT,
            coauthor_ids TEXT  -- JSON
        );
    """)
    conn.commit()
    conn.close()
    logger.info(f"SQLite DB initialized at {DB_PATH}")


def create_job(filename: str, total: int) -> int:
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.execute(
        "INSERT INTO batch_jobs (filename, status, total) VALUES (?, 'running', ?)",
        (filename, total)
    )
    job_id = cur.lastrowid
    conn.commit()
    conn.close()
    return job_id


def create_researcher_row(job_id: int, name: str, dept: Optional[str]) -> int:
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.execute(
        "INSERT INTO researchers (job_id, input_name, department) VALUES (?, ?, ?)",
        (job_id, name, dept)
    )
    rid = cur.lastrowid
    conn.commit()
    conn.close()
    return rid


def save_researcher(rid: int, data: Dict[str, Any], job_id: int):
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("""
        UPDATE researchers SET
            canonical_name=?, scopus_id=?, affiliation=?, subject_areas=?,
            is_resolved=?, resolution_note=?,
            h_index=?, total_citations=?, total_publications=?,
            q1_count=?, q2_count=?, q1q2_ratio=?,
            coauthor_count=?, yearly_publications=?,
            score=?, rank=?, category=?, score_breakdown=?, ai_summary=?
        WHERE id=?
    """, (
        data.get("canonical_name"),
        data.get("scopus_id"),
        data.get("affiliation"),
        json.dumps(data.get("subject_areas") or []),
        1 if data.get("is_resolved") else 0,
        data.get("resolution_note", ""),
        data.get("h_index", 0),
        data.get("total_citations", 0),
        data.get("total_publications", 0),
        data.get("q1_count", 0),
        data.get("q2_count", 0),
        data.get("q1q2_ratio", 0.0),
        data.get("coauthor_count", 0),
        json.dumps({str(k): v for k, v in (data.get("yearly_publications") or {}).items()}),
        data.get("score"),
        data.get("rank"),
        data.get("category"),
        json.dumps(data.get("score_breakdown") or {}),
        data.get("ai_summary", ""),
        rid,
    ))
    conn.execute("UPDATE batch_jobs SET processed=processed+1 WHERE id=?", (job_id,))
    conn.commit()
    conn.close()


def save_publications(rid: int, pubs: List[Dict]):
    if not pubs:
        return
    conn = sqlite3.connect(str(DB_PATH))
    for p in pubs:
        conn.execute("""
            INSERT INTO publications (researcher_id, eid, title, pub_year, journal_name,
                issn, sjr_quartile, citations, doc_type, coauthor_ids)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            rid, p.get("eid"), p.get("title"), p.get("pub_year"),
            p.get("journal_name"), p.get("issn"), p.get("sjr_quartile"),
            p.get("citations", 0), p.get("doc_type"),
            json.dumps(p.get("coauthor_ids") or []),
        ))
    conn.commit()
    conn.close()


def complete_job(job_id: int):
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute(
        "UPDATE batch_jobs SET status='completed', completed_at=datetime('now') WHERE id=?",
        (job_id,)
    )
    conn.commit()
    conn.close()


def load_keys() -> List[str]:
    keys_path = BASE_DIR / "keys.txt"
    keys = []
    if keys_path.exists():
        for line in keys_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                keys.append(line)
    return keys


# ── Main pipeline ─────────────────────────────────────────────────────────────
async def run_pipeline(
    csv_path: str,
    name_col: str = "Name",
    dept_col: Optional[str] = "Department",
    max_researchers: int = 1000,
):
    """Run the full evaluation pipeline on a CSV file."""
    logger.info(f"Loading input: {csv_path}")
    
    # Load CSV/Excel
    path = Path(csv_path)
    if path.suffix in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    else:
        df = pd.read_csv(path)

    if name_col not in df.columns:
        logger.error(f"Column '{name_col}' not found. Available: {list(df.columns)}")
        return

    df = df.dropna(subset=[name_col]).head(max_researchers)
    total = len(df)
    logger.info(f"Processing {total} researchers...")

    # Initialize DB
    init_sqlite_db()
    job_id = create_job(path.name, total)
    logger.info(f"Created job #{job_id}")

    # Load agents
    from researcher_eval.agents.agent1_resolver import resolve_researcher, reset_seen_ids
    from researcher_eval.agents.agent2_collector import (
        collect_researcher_metrics, extract_publications_for_db, get_sjr_db
    )
    from researcher_eval.agents.agent3_analyzer import analyze_batch

    reset_seen_ids()
    sjr_db = get_sjr_db()

    # Process each researcher
    collected_metrics: List[Dict] = []
    dept_col_exists = dept_col and dept_col in df.columns

    for i, (_, row) in enumerate(df.iterrows(), 1):
        name = str(row[name_col]).strip()
        dept = str(row[dept_col]).strip() if dept_col_exists and pd.notna(row.get(dept_col)) else None

        logger.info(f"[{i}/{total}] Processing: {name}")
        rid = create_researcher_row(job_id, name, dept)

        try:
            # Agent 1: Resolve
            resolved = await resolve_researcher(name)
            if not resolved.is_resolved:
                logger.warning(f"  Unresolved: {resolved.resolution_note}")
                save_researcher(rid, {
                    "is_resolved": False,
                    "resolution_note": resolved.resolution_note,
                    "canonical_name": resolved.canonical_name,
                }, job_id)
                continue

            logger.info(f"  Resolved → {resolved.canonical_name} [{resolved.scopus_id}]")

            # Agent 2: Collect
            metrics = await collect_researcher_metrics(resolved.scopus_id)
            if metrics.error:
                logger.warning(f"  Metrics error: {metrics.error}")
                continue

            # Save publications
            pub_dicts = extract_publications_for_db(metrics, sjr_db)
            save_publications(rid, pub_dicts)

            m_dict = {
                "researcher_id": rid,
                "input_name": name,
                "scopus_id": resolved.scopus_id,
                "canonical_name": resolved.canonical_name,
                "affiliation": resolved.affiliation,
                "subject_areas": resolved.subject_areas,
                "department": dept,
                "is_resolved": True,
                "resolution_note": resolved.resolution_note,
                "h_index": metrics.h_index,
                "total_citations": metrics.total_citations,
                "total_publications": metrics.total_publications,
                "q1_count": metrics.q1_count,
                "q2_count": metrics.q2_count,
                "q1q2_ratio": metrics.q1q2_ratio,
                "coauthor_count": metrics.coauthor_count,
                "yearly_publications": {str(k): v for k, v in metrics.yearly_publications.items()},
            }
            collected_metrics.append(m_dict)
            logger.info(f"  H={metrics.h_index} | Cit={metrics.total_citations:,} | Q1={metrics.q1_count} | Q2={metrics.q2_count}")

        except Exception as e:
            logger.error(f"  Failed: {e}", exc_info=True)
            save_researcher(rid, {"is_resolved": False, "resolution_note": str(e)}, job_id)

    # Agent 3: Analyze batch
    logger.info(f"\nAnalyzing {len(collected_metrics)} collected researchers...")
    if collected_metrics:
        scored_results = await analyze_batch(collected_metrics, generate_summaries=True)

        # Save scores back
        for scored in scored_results:
            rid = scored["researcher_id"]
            conn = sqlite3.connect(str(DB_PATH))
            conn.execute("""
                UPDATE researchers SET 
                    score=?, rank=?, category=?, score_breakdown=?,
                    productivity_trend=?, ai_summary=?
                WHERE id=?
            """, (
                scored["score"],
                scored["rank"],
                scored["category"],
                json.dumps(scored["score_breakdown"]),
                scored["productivity_trend"],
                scored.get("ai_summary", ""),
                rid,
            ))
            conn.commit()
            conn.close()

        # Print ranking
        print("\n" + "=" * 80)
        print(f"{'RESEARCHER EVALUATION RESULTS':^80}")
        print("=" * 80)
        print(f"{'Rank':<6} {'Name':<35} {'Dept':<20} {'Score':>7} {'Category':<12}")
        print("-" * 80)

        sorted_results = sorted(scored_results, key=lambda x: x["rank"])
        conn = sqlite3.connect(str(DB_PATH))
        for s in sorted_results:
            row_data = conn.execute(
                "SELECT input_name, department FROM researchers WHERE id=?",
                (s["researcher_id"],)
            ).fetchone()
            if row_data:
                name_str = (row_data[0] or "")[:34]
                dept_str = (row_data[1] or "—")[:19]
                print(f"{s['rank']:<6} {name_str:<35} {dept_str:<20} {s['score']:>7.1f} {s['category']:<12}")
        conn.close()
        print("=" * 80)

    complete_job(job_id)
    logger.info(f"\nJob #{job_id} complete. Results saved to: {DB_PATH}")
    logger.info("Launch dashboard with: streamlit run researcher_eval/dashboard/standalone_dashboard.py")
    return job_id


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scopus Researcher Evaluation — Standalone Runner")
    parser.add_argument("--input", "-i", required=True, help="CSV/Excel file with researcher names")
    parser.add_argument("--name-col", default="Name", help="Column name for researcher names")
    parser.add_argument("--dept-col", default="Department", help="Column name for department (optional)")
    parser.add_argument("--max", type=int, default=1000, help="Max researchers to process")
    args = parser.parse_args()

    asyncio.run(run_pipeline(
        csv_path=args.input,
        name_col=args.name_col,
        dept_col=args.dept_col,
        max_researchers=args.max,
    ))
