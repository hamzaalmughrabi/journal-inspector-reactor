"""
Awards Module - awards_routes.py
FastAPI router for the Research Awards system.
Uses direct PostgreSQL connection (Supabase pooler) via psycopg2.
Continuous Flow model: no award cycles, uses Payment Runs instead.
"""

import os
import uuid
import json
import time
import asyncio
import httpx
import psycopg2
import psycopg2.extras
import smtplib
from email.message import EmailMessage
from contextlib import contextmanager
from datetime import datetime, date
from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse

from pydantic import BaseModel
from email_utils import send_email_notification

# ── Database Connection ──────────────────────────────────────────────────────
from psycopg2.pool import ThreadedConnectionPool

DATABASE_URL = os.getenv("DATABASE_URL", "")

_db_pool = None

def get_pool():
    global _db_pool
    if not _db_pool:
        if not DATABASE_URL:
            raise HTTPException(503, "DATABASE_URL not configured in .env")
        _db_pool = ThreadedConnectionPool(1, 20, dsn=DATABASE_URL)
    return _db_pool

@contextmanager
def get_db():
    """Context manager for PostgreSQL connections from the pool."""
    pool = get_pool()
    conn = pool.getconn()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        pool.putconn(conn)

def db_fetchall(query: str, params=None) -> list:
    with get_db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params or [])
            return [dict(r) for r in cur.fetchall()]

def db_fetchone(query: str, params=None) -> dict | None:
    with get_db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params or [])
            row = cur.fetchone()
            return dict(row) if row else None

def db_execute(query: str, params=None) -> dict | None:
    """Execute INSERT/UPDATE/DELETE with RETURNING."""
    with get_db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params or [])
            try:
                row = cur.fetchone()
                return dict(row) if row else None
            except Exception:
                return None

def db_run(query: str, params=None):
    """Execute without returning rows."""
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params or [])

def db_run_many(query: str, params_list: list):
    """Execute many without returning rows."""
    if not params_list:
        return
    with get_db() as conn:
        with conn.cursor() as cur:
            psycopg2.extras.execute_batch(cur, query, params_list)

# ── Router ────────────────────────────────────────────────────────────────────
router = APIRouter(prefix="/api/awards", tags=["Awards"])

# Active import jobs (in-memory progress tracking)
_active_imports: Dict[str, dict] = {}

# ══════════════════════════════════════════════════════════════════════════════
# PYDANTIC MODELS
# ══════════════════════════════════════════════════════════════════════════════

class ScopusSettingsUpdate(BaseModel):
    af_id: str
    api_key: str
    inst_token: str | None = None
    base_url: str = "https://api.elsevier.com/content/search/scopus"
    max_results: int = 200
    retry_attempts: int = 3
    retry_delay_sec: int = 5
    global_load_date_from: str = "2026-01-01"

class ImportRequest(BaseModel):
    custom_query_override: str | None = None

class ReviewUpdate(BaseModel):
    review_status: str
    review_notes: str | None = None

class AuthorLinkRequest(BaseModel):
    faculty_member_id: str
    link_status: str = "manual"

class PolicyCreate(BaseModel):
    policy_name: str
    policy_code: str
    condition_type: str
    condition_value: dict
    award_amount: float
    currency: str = "JD"
    distribution_rule: str = "equal"
    distribution_config: dict | None = None
    priority: int = 1
    is_combinable: bool = True
    is_active: bool = True
    notes: str | None = None

class CalculationApprove(BaseModel):
    status: str
    notes: str | None = None

class PaymentRunCreate(BaseModel):
    run_label: str
    notes: str | None = None

# ══════════════════════════════════════════════════════════════════════════════
# HEALTH CHECK
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/health")
async def awards_health():
    """Check database connectivity."""
    try:
        row = db_fetchone("SELECT COUNT(*) as papers FROM research_papers")
        return {"status": "ok", "database": "connected", "papers": row.get("papers", 0)}
    except Exception as e:
        raise HTTPException(503, f"Database error: {e}")

# ══════════════════════════════════════════════════════════════════════════════
# SCOPUS SETTINGS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/scopus-settings")
async def get_scopus_settings():
    row = db_fetchone("""
        SELECT id, af_id, base_url, max_results, retry_attempts, retry_delay_sec,
               is_active, global_load_date_from
        FROM scopus_settings WHERE is_active = TRUE LIMIT 1
    """)
    return row or {}

@router.put("/scopus-settings")
async def upsert_scopus_settings(body: ScopusSettingsUpdate):
    db_run("UPDATE scopus_settings SET is_active = FALSE WHERE is_active = TRUE")
    row = db_execute("""
        INSERT INTO scopus_settings
            (af_id, api_key, inst_token, base_url, max_results, retry_attempts,
             retry_delay_sec, global_load_date_from, is_active)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, TRUE)
        RETURNING id, af_id, base_url, max_results, global_load_date_from
    """, [body.af_id, body.api_key, body.inst_token, body.base_url,
          body.max_results, body.retry_attempts, body.retry_delay_sec,
          body.global_load_date_from])
    return row

@router.post("/scopus-settings/test")
async def test_scopus_connection(body: ScopusSettingsUpdate):
    """Test Scopus API connection with given credentials."""
    headers = {"X-ELS-APIKey": body.api_key, "httpAccept": "application/json"}
    if body.inst_token:
        headers["X-ELS-Insttoken"] = body.inst_token
    params = {"query": f"AF-ID({body.af_id})", "count": 1, "field": "dc:identifier"}
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(body.base_url, headers=headers, params=params)
        if r.status_code == 200:
            total = r.json().get("search-results", {}).get("opensearch:totalResults", "?")
            return {"success": True, "total_records": total,
                    "message": f"✅ Connection OK – {total} records found for AF-ID({body.af_id})"}
        return {"success": False, "message": f"HTTP {r.status_code}: {r.text[:300]}"}
    except Exception as e:
        return {"success": False, "message": str(e)}

# ══════════════════════════════════════════════════════════════════════════════
# IMPORT
# ══════════════════════════════════════════════════════════════════════════════

def _build_scopus_query(af_id: str, load_date_from: str) -> str:
    """Build Scopus query using LOAD-DATE – not PUBYEAR."""
    return f"AF-ID({af_id}) AND LOAD-DATE AFT {load_date_from}"

def _get_active_settings() -> dict:
    s = db_fetchone("SELECT * FROM scopus_settings WHERE is_active = TRUE LIMIT 1")
    if not s:
        raise HTTPException(400, "Scopus settings not configured. Go to Settings tab first.")
    return s

@router.post("/import/preview")
async def preview_import(body: ImportRequest):
    s = _get_active_settings()
    latest_row = db_fetchone("SELECT MAX(load_date) as max_date FROM research_papers")
    if latest_row and latest_row.get("max_date"):
        load_from = str(latest_row["max_date"])[:10]
    else:
        load_from = s.get("global_load_date_from", "2026-01-01")
        
    query = body.custom_query_override or _build_scopus_query(s["af_id"], str(load_from))
    headers = {"X-ELS-APIKey": s["api_key"], "httpAccept": "application/json"}
    if s.get("inst_token"):
        headers["X-ELS-Insttoken"] = s["inst_token"]
    params = {
        "query": query, "count": 5,
        "field": "dc:identifier,eid,dc:title,prism:publicationName,prism:coverDate,load-date,citedby-count"
    }
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.get(s["base_url"], headers=headers, params=params)
    if r.status_code != 200:
        raise HTTPException(502, f"Scopus API error {r.status_code}: {r.text[:300]}")
    data = r.json().get("search-results", {})
    return {
        "query": query,
        "total": int(data.get("opensearch:totalResults", 0)),
        "preview": data.get("entry", [])
    }

@router.post("/import/start")
async def start_import(body: ImportRequest, background_tasks: BackgroundTasks):
    s = _get_active_settings()
    latest_row = db_fetchone("SELECT MAX(load_date) as max_date FROM research_papers")
    if latest_row and latest_row.get("max_date"):
        load_from = str(latest_row["max_date"])[:10]
    else:
        load_from = s.get("global_load_date_from", "2026-01-01")
        
    query = body.custom_query_override or _build_scopus_query(s["af_id"], str(load_from))
    batch_id = str(uuid.uuid4())
    db_execute("""
        INSERT INTO import_batches (id, scopus_query, status)
        VALUES (%s, %s, 'running') RETURNING id
    """, [batch_id, query])
    _active_imports[batch_id] = {
        "status": "running", "total": 0, "fetched": 0,
        "new": 0, "updated": 0, "skipped": 0, "errors": 0,
        "progress": 0, "log": [], "query": query
    }
    background_tasks.add_task(_run_import, batch_id, query, s)
    
    # Send email notification
    send_email_notification(
        subject="Scopus Scan Started",
        message=f"A new Scopus scan has been started.\nBatch ID: {batch_id}\nQuery: {query}"
    )
    
    return {"batch_id": batch_id, "query": query, "message": "Import started in background"}

@router.get("/import/batches")
async def list_batches():
    return {"batches": db_fetchall("SELECT * FROM import_batches ORDER BY started_at DESC LIMIT 20")}

@router.get("/import/batches/{batch_id}")
async def get_batch_status(batch_id: str):
    if batch_id in _active_imports:
        return _active_imports[batch_id]
    row = db_fetchone("SELECT * FROM import_batches WHERE id = %s", [batch_id])
    if not row: raise HTTPException(404, "Batch not found")
    return row

@router.post("/import/batches/{batch_id}/stop")
async def stop_import(batch_id: str):
    if batch_id in _active_imports:
        _active_imports[batch_id]["stop_requested"] = True
        _active_imports[batch_id]["status"] = "stopped"
        return {"message": "Import stopped instantly"}
    raise HTTPException(404, "No active import with that ID")

async def _run_import(batch_id: str, query: str, settings: dict):
    """Background task: paginate Scopus API and store all papers."""
    state = _active_imports[batch_id]
    start = 0
    total = None
    base_url = settings["base_url"]
    headers = {"X-ELS-APIKey": settings["api_key"], "httpAccept": "application/json"}
    if settings.get("inst_token"):
        headers["X-ELS-Insttoken"] = settings["inst_token"]
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            while True:
                if state.get("stop_requested"):
                    state["status"] = "partial"
                    break
                last_err = None
                for attempt in range(int(settings.get("retry_attempts", 3))):
                    try:
                        r = await client.get(base_url, headers=headers, params={
                            "query": query,
                            "count": 25,
                            "start": start,
                            "view": "COMPLETE"
                        })
                        r.raise_for_status()
                        last_err = None
                        break
                    except Exception as e:
                        last_err = e
                        await asyncio.sleep(int(settings.get("retry_delay_sec", 5)) * (attempt + 1))
                if last_err:
                    raise last_err

                data = r.json().get("search-results", {})
                if total is None:
                    total = int(data.get("opensearch:totalResults", 0))
                    state["total"] = total

                entries = data.get("entry", [])
                if not entries:
                    break

                sem = asyncio.Semaphore(10)
                async def process_one(entry):
                    if state.get("stop_requested"):
                        return
                    async with sem:
                        if state.get("stop_requested"):
                            return
                        try:
                            await asyncio.to_thread(_process_entry_sync, entry, batch_id, state)
                        except Exception as e:
                            state["errors"] += 1
                            state["log"].append(f"Entry error: {str(e)[:100]}")
                        state["fetched"] += 1
                        state["progress"] = round((state["fetched"] / total) * 100) if total else 100

                if entries:
                    await asyncio.gather(*(process_one(entry) for entry in entries))

                if state.get("stop_requested"):
                    break

                start += len(entries)
                state["progress"] = round((start / total) * 100) if total else 100

                await asyncio.to_thread(db_run, """
                    UPDATE import_batches SET
                        total_fetched=%s, total_new=%s, total_updated=%s,
                        total_skipped=%s, total_errors=%s
                    WHERE id=%s
                """, [start, state["new"], state["updated"],
                      state["skipped"], state["errors"], batch_id])

                if start >= total:
                    break

        if not state.get("stop_requested"):
            state["status"] = "completed"
            state["progress"] = 100
    except Exception as e:
        state["status"] = "failed"
        state["log"].append(f"FATAL: {str(e)}")

    await asyncio.to_thread(db_run, """
        UPDATE import_batches SET status=%s, completed_at=NOW(),
            total_new=%s, total_updated=%s, total_skipped=%s, total_errors=%s,
            error_log=%s
        WHERE id=%s
    """, [state["status"], state["new"], state["updated"],
          state["skipped"], state["errors"], "\\n".join(state["log"]), batch_id])

    # Send completion or failure email
    msg = (f"Scan Status: {state['status'].upper()}\n"
           f"Batch ID: {batch_id}\n"
           f"New Papers: {state['new']}\n"
           f"Updated Papers: {state['updated']}\n"
           f"Skipped: {state['skipped']}\n"
           f"Errors: {state['errors']}")
    send_email_notification(f"Scopus Scan {state['status'].capitalize()}", msg)

# ══════════════════════════════════════════════════════════════════════════════
# SJR LOOKUP (publisher + quartile from scimagojr 2024.csv)
# ══════════════════════════════════════════════════════════════════════════════

_sjr_map = None        # issn_norm -> quartile string
_sjr_publisher = None  # issn_norm -> publisher string

def get_sjr_map():
    global _sjr_map, _sjr_publisher
    if _sjr_map is not None:
        return _sjr_map
    _sjr_map = {}
    _sjr_publisher = {}
    try:
        import csv, os as _os
        csv_path = _os.path.join(_os.path.dirname(__file__), "scimagojr 2024.csv")
        with open(csv_path, "r", encoding="utf-8", errors="ignore") as f:
            reader = csv.DictReader(f, delimiter=";")
            for row in reader:
                q = row.get("SJR Best Quartile", "N/A")
                if q not in ("Q1", "Q2", "Q3", "Q4"):
                    q = "N/A"
                pub = row.get("Publisher", "").strip()
                for issn in row.get("Issn", "").split(","):
                    issn_norm = issn.replace("-", "").strip().upper()
                    if issn_norm:
                        _sjr_map[issn_norm] = q
                        if pub:
                            _sjr_publisher[issn_norm] = pub
    except Exception as e:
        print(f"Failed to load SJR CSV: {e}")
    return _sjr_map

def lookup_quartile(issn, eissn):
    smap = get_sjr_map()
    for i in (issn, eissn):
        if not i: continue
        i_norm = str(i).replace("-", "").strip().upper()
        if i_norm in smap:
            return smap[i_norm]
    return "N/A"

def lookup_publisher(issn, eissn):
    get_sjr_map()
    for i in (issn, eissn):
        if not i: continue
        i_norm = str(i).replace("-", "").strip().upper()
        if _sjr_publisher and i_norm in _sjr_publisher:
            return _sjr_publisher[i_norm]
    return None


# ══════════════════════════════════════════════════════════════════════════════
# PAPER PROCESSING (import core)
# ══════════════════════════════════════════════════════════════════════════════

def _process_entry_sync(entry: dict, batch_id: str, state: dict):
    """Parse one Scopus entry and upsert into PostgreSQL."""
    scopus_id = entry.get("dc:identifier", "").replace("SCOPUS_ID:", "").strip()
    if not scopus_id:
        return

    def parse_date(s):
        if not s: return None
        try: return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()
        except: return None

    cover_date_raw = entry.get("prism:coverDate")
    pub_year = int(cover_date_raw[:4]) if cover_date_raw and len(cover_date_raw) >= 4 else None

    issn  = entry.get("prism:issn")
    eissn = entry.get("prism:eIssn")
    paper_data = {
        "scopus_id": scopus_id,
        "eid": entry.get("eid"),
        "doi": entry.get("prism:doi"),
        "title": (entry.get("dc:title") or "Untitled")[:2000],
        "journal_name": entry.get("prism:publicationName"),
        "issn":  issn,
        "eissn": eissn,
        "quartile":  lookup_quartile(issn, eissn),
        "publisher": lookup_publisher(issn, eissn),
        "document_type": entry.get("subtypeDescription"),
        "citation_count": int(entry.get("citedby-count") or 0),
        "cover_date": parse_date(cover_date_raw),
        "pub_year": pub_year,
        "load_date": parse_date(entry.get("load-date")) or datetime.utcnow(),
        "source_id": entry.get("source-id"),
        "is_open_access": entry.get("openaccess") in ("1", 1, True),
        "scopus_link": next(
            (lnk.get("@href") for lnk in (entry.get("link") or [])
             if lnk.get("@ref") == "scopus"), None
        ),
        "keywords": json.dumps([
            k.strip() for k in (entry.get("authkeywords") or "").split("|") if k.strip()
        ]) or None,
    }

    # Upsert paper
    existing = db_fetchone("SELECT id FROM research_papers WHERE scopus_id = %s", [scopus_id])

    if existing:
        paper_id = existing["id"]
        db_run("""
            UPDATE research_papers SET
                title=%s, journal_name=%s, issn=%s, eissn=%s, quartile=%s, publisher=%s,
                document_type=%s, citation_count=%s, cover_date=%s, pub_year=%s, load_date=%s,
                source_id=%s, is_open_access=%s, keywords=%s,
                updated_at=NOW()
            WHERE id=%s
        """, [paper_data["title"], paper_data["journal_name"], paper_data["issn"],
              paper_data["eissn"], paper_data["quartile"], paper_data["publisher"],
              paper_data["document_type"], paper_data["citation_count"],
              paper_data["cover_date"], paper_data["pub_year"], paper_data["load_date"],
              paper_data["source_id"], paper_data["is_open_access"], paper_data["keywords"],
              paper_id])
        db_run("DELETE FROM paper_authors WHERE paper_id = %s", [paper_id])
        state["updated"] += 1
    else:
        result = db_execute("""
            INSERT INTO research_papers
                (scopus_id, eid, doi, title, journal_name, issn, eissn, quartile, publisher,
                 document_type, citation_count, cover_date, pub_year, load_date, source_id,
                 is_open_access, scopus_link, keywords)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (scopus_id) DO NOTHING
            RETURNING id
        """, [paper_data["scopus_id"], paper_data["eid"], paper_data["doi"],
              paper_data["title"], paper_data["journal_name"], paper_data["issn"],
              paper_data["eissn"], paper_data["quartile"], paper_data["publisher"],
              paper_data["document_type"], paper_data["citation_count"],
              paper_data["cover_date"], paper_data["pub_year"], paper_data["load_date"],
              paper_data["source_id"], paper_data["is_open_access"], paper_data["scopus_link"],
              paper_data["keywords"]])

        if not result:
            state["skipped"] += 1
            return
        paper_id = result["id"]
        state["new"] += 1

    # Insert authors
    affils = entry.get("affiliation", [])
    if isinstance(affils, dict):
        affils = [affils]
    affil_map = {}
    for af in affils:
        if af.get("afid"):
            affil_map[str(af["afid"])] = af.get("affilname", "")

    authors = entry.get("author", [])
    if isinstance(authors, dict):
        authors = [authors]

    author_params = []
    for idx, a in enumerate(authors or []):
        author_affil = a.get("affilname")
        if not author_affil:
            author_afids = a.get("afid", [])
            if isinstance(author_afids, list) and len(author_afids) > 0:
                first_afid = author_afids[0].get("$", author_afids[0]) if isinstance(author_afids[0], dict) else author_afids[0]
                author_affil = affil_map.get(str(first_afid), "")
            elif isinstance(author_afids, (str, int)):
                author_affil = affil_map.get(str(author_afids), "")

        # Extract first/last name from COMPLETE view
        first_name = a.get("ce:given-name") or a.get("given-name")
        last_name  = a.get("ce:surname")     or a.get("surname")
        full_name  = a.get("authname") or a.get("ce:indexed-name")
        if not first_name and not last_name and full_name:
            parts = full_name.rsplit(" ", 1)
            if len(parts) == 2:
                last_name  = parts[0].strip()
                first_name = parts[1].strip()

        pref = a.get("preferred-name", {})
        if isinstance(pref, dict):
            first_name = first_name or pref.get("ce:given-name")
            last_name  = last_name  or pref.get("ce:surname")

        author_params.append([
            paper_id,
            a.get("authid") or a.get("@auid"),
            full_name,
            first_name,
            last_name,
            author_affil,
            idx + 1,
            idx == 0
        ])

    db_run_many("""
        INSERT INTO paper_authors
            (paper_id, scopus_author_id, full_name, first_name, last_name,
             affiliation, author_order, is_first_author)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, author_params)

    # Link paper to award_papers (unpaid by default)
    db_run("""
        INSERT INTO award_papers (paper_id, import_batch_id, eligibility_status)
        VALUES (%s, %s, 'pending')
        ON CONFLICT (paper_id) DO NOTHING
    """, [paper_id, batch_id])

# ══════════════════════════════════════════════════════════════════════════════
# PAPERS (Review Screen)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/papers")
async def list_papers(
    paid: str | None = None,        # 'paid' | 'unpaid'
    quartile: str | None = None,
    eligibility: str | None = None,
    review_status: str | None = None,
    doc_type: str | None = None,
    search_query: str | None = None,
    year: int | None = None,
    year_mismatch: str | None = None,
    page: int = 1,
    per_page: int = 20
):
    offset = (page - 1) * per_page
    conditions = ["1=1"]
    params = []
    if paid == "paid":
        conditions.append("ap.payment_run_id IS NOT NULL")
    elif paid == "unpaid":
        conditions.append("ap.payment_run_id IS NULL")
    if eligibility:
        conditions.append("ap.eligibility_status = %s"); params.append(eligibility)
    if review_status:
        conditions.append("ap.review_status = %s"); params.append(review_status)
    if quartile:
        conditions.append("rp.quartile = %s"); params.append(quartile)
    if doc_type:
        conditions.append("rp.document_type = %s"); params.append(doc_type)
    if search_query:
        conditions.append("rp.title ILIKE %s"); params.append(f"%{search_query}%")
    if year:
        conditions.append("rp.pub_year = %s"); params.append(year)
    if year_mismatch == 'mismatch':
        conditions.append("EXTRACT(YEAR FROM rp.load_date) != rp.pub_year")
    where = " AND ".join(conditions)
    params += [per_page, offset]
    rows = db_fetchall(f"""
        SELECT ap.*, rp.scopus_id, rp.title, rp.journal_name, rp.quartile,
               rp.publisher, rp.load_date, rp.cover_date, rp.citation_count,
               rp.document_type, rp.is_open_access, rp.pub_year
        FROM award_papers ap
        JOIN research_papers rp ON rp.id = ap.paper_id
        WHERE {where}
        ORDER BY rp.load_date DESC NULLS LAST
        LIMIT %s OFFSET %s
    """, params)
    return {"papers": rows, "page": page, "per_page": per_page}

@router.get("/papers/{award_paper_id}")
async def get_paper_detail(award_paper_id: int):
    row = db_fetchone("""
        SELECT ap.*, rp.*
        FROM award_papers ap
        JOIN research_papers rp ON rp.id = ap.paper_id
        WHERE ap.id = %s
    """, [award_paper_id])
    if not row: raise HTTPException(404, "Not found")
    row["authors"] = db_fetchall(
        "SELECT * FROM paper_authors WHERE paper_id = %s ORDER BY author_order", [row["paper_id"]]
    )
    return row

@router.patch("/papers/{award_paper_id}/review")
async def review_paper(award_paper_id: int, body: ReviewUpdate):
    old = db_fetchone("SELECT review_status FROM award_papers WHERE id = %s", [award_paper_id])
    row = db_execute("""
        UPDATE award_papers SET review_status=%s, review_notes=%s, reviewed_at=NOW()
        WHERE id=%s RETURNING *
    """, [body.review_status, body.review_notes, award_paper_id])
    _audit("award_papers", award_paper_id, body.review_status, old, row)
    return row

# ══════════════════════════════════════════════════════════════════════════════
# AUTHOR LINKING
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/authors/unmatched")
async def get_unmatched_authors(page: int = 1, per_page: int = 50):
    offset = (page - 1) * per_page
    rows = db_fetchall("""
        SELECT pa.*, rp.title as paper_title, rp.scopus_id as paper_scopus_id
        FROM paper_authors pa
        JOIN research_papers rp ON rp.id = pa.paper_id
        WHERE pa.link_status = 'unmatched'
        ORDER BY pa.id DESC
        LIMIT %s OFFSET %s
    """, [per_page, offset])
    return {"authors": rows}

@router.post("/authors/{author_id}/link")
async def link_author(author_id: int, body: AuthorLinkRequest):
    row = db_execute("""
        UPDATE paper_authors SET faculty_member_id=%s, link_status='manual', linked_at=NOW()
        WHERE id=%s RETURNING *
    """, [body.faculty_member_id, author_id])
    _audit("paper_authors", author_id, "update", None, row)
    return row

# ══════════════════════════════════════════════════════════════════════════════
# POLICIES
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/policies")
async def list_policies():
    rows = db_fetchall("SELECT * FROM award_policies ORDER BY priority ASC")
    return {"policies": rows}

@router.post("/policies", status_code=201)
async def create_policy(body: PolicyCreate):
    row = db_execute("""
        INSERT INTO award_policies
            (policy_name, policy_code, condition_type, condition_value, award_amount,
             currency, distribution_rule, distribution_config, priority, is_combinable, is_active, notes)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *
    """, [body.policy_name, body.policy_code, body.condition_type,
          json.dumps(body.condition_value), body.award_amount, body.currency,
          body.distribution_rule, json.dumps(body.distribution_config) if body.distribution_config else None,
          body.priority, body.is_combinable, body.is_active, body.notes])
    return row

@router.put("/policies/{policy_id}")
async def update_policy(policy_id: int, body: PolicyCreate):
    row = db_execute("""
        UPDATE award_policies SET
            policy_name=%s, condition_type=%s, condition_value=%s, award_amount=%s,
            distribution_rule=%s, priority=%s, is_combinable=%s, is_active=%s, notes=%s
        WHERE id=%s RETURNING *
    """, [body.policy_name, body.condition_type, json.dumps(body.condition_value),
          body.award_amount, body.distribution_rule, body.priority,
          body.is_combinable, body.is_active, body.notes, policy_id])
    return row

@router.delete("/policies/{policy_id}")
async def delete_policy(policy_id: int):
    db_run("DELETE FROM award_policies WHERE id = %s", [policy_id])
    return {"success": True}

# ══════════════════════════════════════════════════════════════════════════════
# AWARD CALCULATION ENGINE
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/calculate")
def calculate_awards():
    """Run award calculation for all pending eligible papers (not yet in a payment run)."""
    policies = db_fetchall(
        "SELECT * FROM award_policies WHERE is_active = TRUE ORDER BY priority ASC"
    )
    pending = db_fetchall("""
        SELECT ap.id as award_paper_id, ap.paper_id,
               rp.quartile, rp.percentile, rp.citation_count, rp.document_type,
               rp.is_open_access, rp.title
        FROM award_papers ap
        JOIN research_papers rp ON rp.id = ap.paper_id
        WHERE ap.award_calculated = FALSE AND ap.payment_run_id IS NULL
    """)

    calculated = 0
    if not pending:
        return {"message": "No pending papers to calculate", "calculated": 0}

    paper_ids = tuple(ap["paper_id"] for ap in pending)
    all_authors = db_fetchall(
        "SELECT * FROM paper_authors WHERE paper_id IN %s ORDER BY author_order",
        [paper_ids]
    )
    authors_by_paper = {}
    for author in all_authors:
        authors_by_paper.setdefault(author["paper_id"], []).append(author)

    update_ineligible = []
    update_eligible   = []
    insert_calculations = []

    for ap in pending:
        paper_id = ap["paper_id"]
        award_paper_id = ap["award_paper_id"]
        authors = authors_by_paper.get(paper_id, [])

        matched = []
        for policy in policies:
            cond = policy.get("condition_value") or {}
            if isinstance(cond, str):
                cond = json.loads(cond)
            if _policy_matches(ap, policy, cond, authors):
                matched.append(policy)
                if not policy.get("is_combinable"):
                    break

        if not matched:
            update_ineligible.append([award_paper_id])
            continue

        update_eligible.append([award_paper_id])

        for policy in matched:
            gross = float(policy.get("award_amount") or 0)
            dist = _distribute(gross, authors, policy)
            for author in authors:
                affil = (author.get("affiliation") or "").lower()
                if "zarqa" not in affil:
                    continue
                share = dist.get(author["id"], 0)
                insert_calculations.append([
                    award_paper_id, author["id"], author.get("faculty_member_id"),
                    policy["id"], gross, share,
                    round((share / gross * 100) if gross > 0 else 0, 2),
                    f"Policy: {policy['policy_name']} ({policy['policy_code']})"
                ])
        calculated += 1

    if update_ineligible:
        db_run_many("""
            UPDATE award_papers SET eligibility_status='ineligible',
                ineligibility_reason='No matching award policy',
                award_calculated=TRUE, award_calculation_at=NOW()
            WHERE id=%s
        """, update_ineligible)

    if update_eligible:
        db_run_many("""
            UPDATE award_papers SET eligibility_status='eligible',
                award_calculated=TRUE, award_calculation_at=NOW()
            WHERE id=%s
        """, update_eligible)

    if insert_calculations:
        db_run_many("""
            INSERT INTO award_calculations
                (award_paper_id, paper_author_id, faculty_member_id, policy_id,
                 gross_amount, net_amount, distribution_share, calculation_reason, status)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'draft')
        """, insert_calculations)

    return {"message": f"Calculated {calculated} papers", "calculated": calculated}

def _policy_matches(paper: dict, policy: dict, cond: dict, authors: list) -> bool:
    ct = policy.get("condition_type", "")
    if ct == "quartile":
        return str(paper.get("quartile", "")) == str(cond.get("quartile", ""))
    if ct == "percentile":
        p = paper.get("percentile")
        return p is not None and float(p) <= float(cond.get("max_percentile", 100))
    if ct == "citation_count":
        return int(paper.get("citation_count") or 0) >= int(cond.get("min_citations", 0))
    if ct == "document_type":
        return str(paper.get("document_type", "")) in [t.strip() for t in cond.get("types", [])]
    if ct == "open_access":
        return bool(paper.get("is_open_access")) == bool(cond.get("is_open_access", True))
    if ct == "author_role":
        role = cond.get("role", "")
        if role == "corresponding":
            return any(a.get("is_corresponding") for a in authors)
        if role == "first":
            return len(authors) > 0
    return False

def _distribute(total: float, authors: list, policy: dict) -> dict:
    rule = policy.get("distribution_rule", "equal")
    n = len(authors)
    if n == 0:
        return {}
    if rule == "equal":
        share = total / n
        return {a["id"]: share for a in authors}
    if rule == "first_author_extra":
        cfg = policy.get("distribution_config") or {}
        if isinstance(cfg, str): cfg = json.loads(cfg)
        bonus = float(cfg.get("first_author_bonus", 0.3))
        first = total * bonus
        rest = (total - first) / max(n - 1, 1)
        return {a["id"]: (first if i == 0 else rest) for i, a in enumerate(authors)}
    if rule == "corresponding_extra":
        cfg = policy.get("distribution_config") or {}
        if isinstance(cfg, str): cfg = json.loads(cfg)
        extra = float(cfg.get("corresponding_bonus", 0.2))
        base = total / n
        return {a["id"]: (base * (1 + extra) if a.get("is_corresponding") else base) for a in authors}
    weights = [1 / (i + 1) for i in range(n)]
    ws = sum(weights)
    return {a["id"]: total * (weights[i] / ws) for i, a in enumerate(authors)}

@router.get("/calculations")
async def list_calculations(status: str | None = None, page: int = 1, per_page: int = 20):
    offset = (page - 1) * per_page
    cond = "WHERE ac2.status = %s" if status else ""
    params = ([status] if status else []) + [per_page, offset]
    rows = db_fetchall(f"""
        SELECT ac2.*, pa.full_name, pa.is_corresponding, pa.author_order,
               rp.title as paper_title, rp.quartile,
               ac2.policy_id, pol.policy_name, pol.policy_code
        FROM award_calculations ac2
        JOIN paper_authors pa ON pa.id = ac2.paper_author_id
        JOIN award_papers ap ON ap.id = ac2.award_paper_id
        JOIN research_papers rp ON rp.id = ap.paper_id
        LEFT JOIN award_policies pol ON pol.id = ac2.policy_id
        {cond}
        ORDER BY ac2.id DESC
        LIMIT %s OFFSET %s
    """, params)
    return {"calculations": rows, "page": page}

@router.get("/calculations/authors")
async def list_calculations_by_author(search_query: str | None = None):
    where_clauses = []
    params = []
    if search_query:
        where_clauses.append("(pa.full_name ILIKE %s OR pa.scopus_author_id ILIKE %s)")
        q = f"%{search_query}%"
        params.extend([q, q])
    where = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""
    rows = db_fetchall(f"""
        SELECT pa.scopus_author_id, pa.full_name, pa.affiliation,
               SUM(ac.net_amount) as total_award, COUNT(ac.id) as paper_count,
               json_agg(json_build_object(
                   'calc_id', ac.id,
                   'paper_title', rp.title,
                   'quartile', rp.quartile,
                   'net_amount', ac.net_amount,
                   'policy_name', pol.policy_name,
                   'status', ac.status
               )) as papers
        FROM award_calculations ac
        JOIN paper_authors pa ON pa.id = ac.paper_author_id
        JOIN award_papers ap ON ap.id = ac.award_paper_id
        JOIN research_papers rp ON rp.id = ap.paper_id
        LEFT JOIN award_policies pol ON pol.id = ac.policy_id
        {where}
        GROUP BY pa.scopus_author_id, pa.full_name, pa.affiliation
        ORDER BY total_award DESC
    """, params)
    return {"authors": rows}

@router.patch("/calculations/{calc_id}/approve")
async def approve_calculation(calc_id: int, body: CalculationApprove):
    row = db_execute("""
        UPDATE award_calculations SET status=%s, approved_at=NOW(), notes=%s
        WHERE id=%s RETURNING *
    """, [body.status, body.notes, calc_id])
    _audit("award_calculations", calc_id, body.status, None, row)
    return row

# ══════════════════════════════════════════════════════════════════════════════
# PAYMENT RUNS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/payment-runs")
async def list_payment_runs():
    rows = db_fetchall("SELECT * FROM payment_runs ORDER BY run_date DESC")
    return {"payment_runs": rows}

@router.post("/payment-runs", status_code=201)
async def create_payment_run(body: PaymentRunCreate):
    """
    Create a payment run: marks all approved calculations as paid,
    links their award_papers to this run, and records totals.
    """
    # Find all eligible approved calculations not yet in a payment run
    eligible = db_fetchall("""
        SELECT ac.id as calc_id, ac.paper_author_id, ac.net_amount,
               ac.award_paper_id, ap.paper_id
        FROM award_calculations ac
        JOIN award_papers ap ON ap.id = ac.award_paper_id
        WHERE ac.status = 'approved' AND ap.payment_run_id IS NULL
    """)

    if not eligible:
        raise HTTPException(400, "No approved calculations ready for payment. Run Calculate Awards first and approve results.")

    total_papers  = len(set(e["award_paper_id"] for e in eligible))
    total_authors = len(set(e["paper_author_id"] for e in eligible))
    total_amount  = sum(float(e["net_amount"] or 0) for e in eligible)

    # Create the run
    run = db_execute("""
        INSERT INTO payment_runs (run_label, total_papers, total_authors, total_amount, status, notes)
        VALUES (%s, %s, %s, %s, 'finalized', %s)
        RETURNING *
    """, [body.run_label, total_papers, total_authors, total_amount, body.notes])

    run_id = run["id"]

    # Mark calculations as paid
    calc_ids = [e["calc_id"] for e in eligible]
    if calc_ids:
        db_run_many(
            "UPDATE award_calculations SET status='paid' WHERE id=%s",
            [[c] for c in calc_ids]
        )

    # Link award_papers to this run
    award_paper_ids = list(set(e["award_paper_id"] for e in eligible))
    if award_paper_ids:
        db_run_many(
            "UPDATE award_papers SET payment_run_id=%s, paid_at=NOW() WHERE id=%s",
            [[run_id, ap_id] for ap_id in award_paper_ids]
        )

    _audit("payment_runs", run_id, "import", None, run)
    return {**run, "papers_paid": total_papers, "authors_paid": total_authors}

@router.get("/payment-runs/{run_id}/report")
async def payment_run_report(run_id: int):
    """Return a detailed breakdown of a specific payment run."""
    run = db_fetchone("SELECT * FROM payment_runs WHERE id = %s", [run_id])
    if not run: raise HTTPException(404, "Payment run not found")

    details = db_fetchall("""
        SELECT pa.full_name, pa.first_name, pa.last_name, pa.scopus_author_id,
               pa.affiliation,
               rp.title as paper_title, rp.journal_name, rp.quartile,
               rp.pub_year, rp.load_date,
               pol.policy_name, ac.net_amount, ac.gross_amount
        FROM award_calculations ac
        JOIN paper_authors pa ON pa.id = ac.paper_author_id
        JOIN award_papers ap ON ap.id = ac.award_paper_id
        JOIN research_papers rp ON rp.id = ap.paper_id
        LEFT JOIN award_policies pol ON pol.id = ac.policy_id
        WHERE ap.payment_run_id = %s
        ORDER BY pa.full_name, rp.load_date DESC
    """, [run_id])

    return {"run": run, "details": details, "count": len(details)}

# ══════════════════════════════════════════════════════════════════════════════
# DASHBOARD & REPORTS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/dashboard/stats")
async def dashboard_stats():
    totals = db_fetchone("""
        SELECT
            COUNT(*)                                                         AS total_papers,
            COUNT(*) FILTER (WHERE ap.eligibility_status = 'eligible')      AS eligible_papers,
            COUNT(*) FILTER (WHERE ap.eligibility_status = 'ineligible')    AS ineligible_papers,
            COUNT(*) FILTER (WHERE ap.eligibility_status = 'pending')       AS pending_papers,
            COUNT(*) FILTER (WHERE ap.payment_run_id IS NOT NULL)           AS paid_papers,
            COUNT(*) FILTER (WHERE ap.payment_run_id IS NULL
                             AND ap.eligibility_status = 'eligible')        AS unpaid_eligible_papers
        FROM award_papers ap
    """)

    award_totals = db_fetchone("""
        SELECT COUNT(ac.id) AS total_awards,
               COALESCE(SUM(ac.net_amount), 0) AS total_value,
               COUNT(DISTINCT ac.paper_author_id) as total_authors
        FROM award_calculations ac
        WHERE status IN ('approved','draft','paid')
    """)

    qdist = db_fetchall("""
        SELECT rp.quartile, COUNT(*) as cnt
        FROM award_papers ap
        JOIN research_papers rp ON rp.id = ap.paper_id
        GROUP BY rp.quartile
    """)

    q_map = {r["quartile"] or "N/A": r["cnt"] for r in qdist}

    last_run = db_fetchone("SELECT * FROM payment_runs ORDER BY run_date DESC LIMIT 1")

    return {
        "total_papers":          totals.get("total_papers", 0),
        "eligible_papers":       totals.get("eligible_papers", 0),
        "ineligible_papers":     totals.get("ineligible_papers", 0),
        "pending_papers":        totals.get("pending_papers", 0),
        "paid_papers":           totals.get("paid_papers", 0),
        "unpaid_eligible_papers":totals.get("unpaid_eligible_papers", 0),
        "total_authors":         award_totals.get("total_authors", 0),
        "total_awards":          award_totals.get("total_awards", 0),
        "total_award_value":     float(award_totals.get("total_value", 0)),
        "last_payment_run":      last_run,
        "quartile_distribution": {
            "Q1": q_map.get("Q1", 0), "Q2": q_map.get("Q2", 0),
            "Q3": q_map.get("Q3", 0), "Q4": q_map.get("Q4", 0),
            "N/A": q_map.get("N/A", 0)
        }
    }

@router.get("/reports/eligible-papers")
async def report_eligible():
    rows = db_fetchall("""
        SELECT rp.*, ap.eligibility_status, ap.review_status,
               ap.payment_run_id, ap.paid_at
        FROM award_papers ap
        JOIN research_papers rp ON rp.id = ap.paper_id
        WHERE ap.eligibility_status = 'eligible'
        ORDER BY rp.load_date DESC
    """)
    return {"data": rows, "count": len(rows)}

@router.get("/reports/by-quartile")
async def report_by_quartile():
    rows = db_fetchall("""
        SELECT rp.quartile, COUNT(*) as paper_count,
               COALESCE(SUM(rp.citation_count), 0) as total_citations
        FROM award_papers ap
        JOIN research_papers rp ON rp.id = ap.paper_id
        GROUP BY rp.quartile ORDER BY rp.quartile
    """)
    return rows

@router.get("/audit-logs")
async def list_audit_logs(page: int = 1, per_page: int = 50):
    offset = (page - 1) * per_page
    rows = db_fetchall("""
        SELECT * FROM award_audit_logs ORDER BY created_at DESC LIMIT %s OFFSET %s
    """, [per_page, offset])
    return {"logs": rows, "page": page}

# ══════════════════════════════════════════════════════════════════════════════
# HELPER
# ══════════════════════════════════════════════════════════════════════════════

def _audit(table: str, record_id: Any, action: str, old: Any, new: Any):
    try:
        db_run("""
            INSERT INTO award_audit_logs (table_name, record_id, action, old_values, new_values)
            VALUES (%s, %s, %s, %s, %s)
        """, [table, record_id, action,
              json.dumps(old, default=str) if old else None,
              json.dumps(new, default=str) if new else None])
    except Exception:
        pass
