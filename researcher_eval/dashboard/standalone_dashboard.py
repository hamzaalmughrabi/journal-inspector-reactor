"""
dashboard/standalone_dashboard.py — Self-contained Streamlit dashboard.

Reads directly from SQLite (local_eval.db). No FastAPI server needed.
This is the local development version that works on Windows without Docker.

Run:
    streamlit run researcher_eval/dashboard/standalone_dashboard.py
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ── Path Setup ────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent.parent  # PythonProject4/
sys.path.insert(0, str(BASE_DIR))

DB_PATH = BASE_DIR / "researcher_eval" / "local_eval.db"

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="🎓 Researcher Evaluation System",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Styling ───────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%); }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #1B3A6B 0%, #0F172A 100%); }
[data-testid="stSidebar"] * { color: #CBD5E1 !important; }
.metric-card {
    background: rgba(30,41,59,0.8); border: 1px solid rgba(99,102,241,0.3);
    border-radius: 12px; padding: 20px 24px; text-align: center;
}
div[data-testid="stMetric"] {
    background: rgba(30,41,59,0.6); border: 1px solid #334155;
    border-radius: 10px; padding: 12px 16px;
}
div[data-testid="stMetric"] label { color: #64748B !important; font-size: 0.8rem; }
div[data-testid="stMetric"] [data-testid="stMetricValue"] { color: #60A5FA !important; font-weight: 700; }
.section-title {
    font-size: 1.4rem; font-weight: 700; color: #F1F5F9;
    border-left: 4px solid #2563EB; padding-left: 12px; margin: 20px 0 12px;
}
.badge { padding: 3px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; }
.badge-Excellent  { background: #059669; color: white; }
.badge-Very.Good  { background: #2563EB; color: white; }
.badge-Good       { background: #7C3AED; color: white; }
.badge-Average    { background: #D97706; color: white; }
.badge-Weak       { background: #DC2626; color: white; }
.ai-box {
    background: rgba(37,99,235,0.1); border: 1px solid rgba(37,99,235,0.3);
    border-radius: 8px; padding: 16px; color: #CBD5E1; line-height: 1.7;
}
.stDataFrame { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)


# ── DB helpers ────────────────────────────────────────────────────────────────
def get_conn():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def db_exists():
    return DB_PATH.exists()


def get_jobs():
    if not db_exists(): return []
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM batch_jobs ORDER BY created_at DESC LIMIT 50"
        ).fetchall()


def get_researchers(job_id: int, dept_filter="", cat_filter="All",
                    min_score=0.0, max_score=100.0):
    with get_conn() as conn:
        q = "SELECT * FROM researchers WHERE job_id=?"
        params = [job_id]
        if dept_filter:
            q += " AND LOWER(department) LIKE ?"
            params.append(f"%{dept_filter.lower()}%")
        if cat_filter != "All":
            q += " AND category=?"
            params.append(cat_filter)
        q += " AND (score IS NULL OR (score>=? AND score<=?))"
        params += [min_score, max_score]
        q += " ORDER BY rank ASC, score DESC NULLS LAST"
        rows = conn.execute(q, params).fetchall()
        return [dict(r) for r in rows]


def get_researcher(rid: int):
    with get_conn() as conn:
        r = conn.execute("SELECT * FROM researchers WHERE id=?", (rid,)).fetchone()
        return dict(r) if r else None


def get_publications(rid: int):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM publications WHERE researcher_id=? ORDER BY pub_year DESC",
            (rid,)
        ).fetchall()
        return [dict(r) for r in rows]


def score_color(score):
    if score is None: return "#64748B"
    if score >= 80: return "#059669"
    if score >= 65: return "#2563EB"
    if score >= 50: return "#7C3AED"
    if score >= 35: return "#D97706"
    return "#DC2626"


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🎓 Researcher Eval")
    st.markdown("---")
    page = st.radio(
        "Navigate",
        ["📤 Run Evaluation", "🏆 Rankings", "👤 Researcher Profile", "📊 Analytics", "📥 Reports"],
        label_visibility="collapsed",
    )
    st.markdown("---")
    jobs = get_jobs()
    if jobs:
        job_opts = {f"Job #{j['id']} — {j['filename'] or ''} ({j['status']})": j["id"] for j in jobs}
        sel = st.selectbox("Active Job", list(job_opts.keys()))
        st.session_state["job_id"] = job_opts[sel]
    else:
        st.info("No jobs yet.")
        st.session_state["job_id"] = None
    st.markdown("---")
    if db_exists():
        st.caption(f"📁 DB: `local_eval.db`")
    else:
        st.warning("No database yet. Run an evaluation first.")

job_id = st.session_state.get("job_id")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: RUN EVALUATION
# ══════════════════════════════════════════════════════════════════════════════
if page == "📤 Run Evaluation":
    st.markdown('<div class="section-title">Upload & Evaluate Researchers</div>',
                unsafe_allow_html=True)

    col1, col2 = st.columns([2, 1])
    with col1:
        uploaded = st.file_uploader("Upload CSV or Excel", type=["csv", "xlsx", "xls"])

        if uploaded:
            try:
                if uploaded.name.endswith((".xlsx", ".xls")):
                    df = pd.read_excel(uploaded)
                else:
                    df = pd.read_csv(uploaded)

                st.success(f"✅ {len(df)} rows · {len(df.columns)} columns")
                st.dataframe(df.head(5), use_container_width=True)

                with st.expander("⚙️ Column Mapping"):
                    name_col = st.selectbox("Name Column", df.columns.tolist())
                    dept_opts = ["(none)"] + df.columns.tolist()
                    dept_col = st.selectbox("Department Column", dept_opts)
                    if dept_col == "(none)": dept_col = None
                    max_r = st.number_input("Max researchers to process", 1, 5000, 100)

                if st.button("🚀 Start Evaluation", type="primary", use_container_width=True):
                    # Save file temporarily
                    tmp = BASE_DIR / "researcher_eval" / "_upload_temp.csv"
                    df.to_csv(str(tmp), index=False)

                    st.info("⏳ Running pipeline... This may take a few minutes per researcher.")
                    progress_bar = st.progress(0)
                    status_text = st.empty()

                    import subprocess, sys
                    cmd = [
                        sys.executable,
                        str(BASE_DIR / "researcher_eval" / "standalone_runner.py"),
                        "--input", str(tmp),
                        "--name-col", name_col,
                        "--max", str(max_r),
                    ]
                    if dept_col:
                        cmd += ["--dept-col", dept_col]

                    with st.spinner("Running evaluation pipeline..."):
                        result = subprocess.run(
                            cmd, capture_output=True, text=True,
                            cwd=str(BASE_DIR)
                        )

                    if result.returncode == 0:
                        st.success("✅ Evaluation complete!")
                        st.text_area("Output", result.stdout[-3000:], height=300)
                        st.rerun()
                    else:
                        st.error("❌ Pipeline error")
                        st.text_area("Error", result.stderr[-3000:], height=300)

            except Exception as e:
                st.error(f"Error reading file: {e}")

    with col2:
        st.markdown("### 📋 Format Guide")
        eg = pd.DataFrame({
            "Name": ["Mohammed Al-Ahmad", "Sara Hassan", "Ahmed Khalil"],
            "Department": ["CS", "Medicine", "Engineering"],
        })
        st.dataframe(eg, hide_index=True, use_container_width=True)
        csv_bytes = eg.to_csv(index=False).encode()
        st.download_button("⬇️ Template CSV", csv_bytes, "template.csv", "text/csv",
                           use_container_width=True)

        st.markdown("### ⚡ Pipeline")
        st.markdown("""
        1. 🔍 **Agent 1**: Name → Scopus ID
        2. 📊 **Agent 2**: Collect metrics + Q1/Q2
        3. 🧮 **Agent 3**: Score + Rank + Summary
        """)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: RANKINGS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "🏆 Rankings":
    st.markdown('<div class="section-title">Researcher Rankings</div>', unsafe_allow_html=True)

    if not job_id:
        st.warning("Select a job from the sidebar.")
        st.stop()

    with st.expander("🔍 Filters", expanded=True):
        fc1, fc2, fc3, fc4 = st.columns(4)
        dept_f = fc1.text_input("Department")
        cat_f  = fc2.selectbox("Category", ["All","Excellent","Very Good","Good","Average","Weak"])
        min_s  = fc3.slider("Min Score", 0, 100, 0)
        max_s  = fc4.slider("Max Score", 0, 100, 100)

    rows = get_researchers(job_id, dept_f, cat_f, min_s, max_s)
    if not rows:
        st.info("No results match the filters.")
        st.stop()

    resolved = [r for r in rows if r["is_resolved"]]
    avg_s = sum(r["score"] or 0 for r in resolved) / len(resolved) if resolved else 0
    excellent = sum(1 for r in resolved if r["category"] == "Excellent")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total", len(rows))
    c2.metric("Resolved", f"{len(resolved)}")
    c3.metric("Avg Score", f"{avg_s:.1f}")
    c4.metric("Excellent", excellent)

    st.markdown("---")

    # Table
    df_display = pd.DataFrame([{
        "Rank": r["rank"] or "-",
        "Name": r["canonical_name"] or r["input_name"],
        "Department": r["department"] or "-",
        "H-Index": r["h_index"] or 0,
        "Citations": r["total_citations"] or 0,
        "Pubs": r["total_publications"] or 0,
        "Q1": r["q1_count"] or 0,
        "Q2": r["q2_count"] or 0,
        "Q1/Q2%": f"{(r['q1q2_ratio'] or 0)*100:.0f}%",
        "Score": round(r["score"] or 0, 1),
        "Category": r["category"] or "-",
    } for r in rows])

    st.dataframe(
        df_display,
        use_container_width=True,
        height=520,
        column_config={
            "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.1f"),
            "Citations": st.column_config.NumberColumn(format="%d"),
        },
        hide_index=True,
    )

    # Export
    ecol1, ecol2 = st.columns(2)
    csv_data = df_display.to_csv(index=False)
    ecol1.download_button("⬇️ Export CSV", csv_data, "rankings.csv", "text/csv",
                          use_container_width=True)

    if ecol2.button("📊 Generate Excel Report", use_container_width=True):
        with st.spinner("Generating Excel..."):
            try:
                from researcher_eval.reports.excel_generator import generate_full_excel
                import asyncio

                # Build mock researcher objects from SQLite rows
                class FakeR:
                    def __init__(self, r, pubs):
                        for k, v in r.items():
                            setattr(self, k, v)
                        self.publications = pubs
                        # Parse JSON fields
                        self.subject_areas = json.loads(r.get("subject_areas") or "[]")
                        self.yearly_publications = json.loads(r.get("yearly_publications") or "{}")
                        self.score_breakdown = json.loads(r.get("score_breakdown") or "{}")

                    class FakePub:
                        def __init__(self, p):
                            for k, v in p.items():
                                setattr(self, k, v)

                researchers_objs = []
                for r in rows:
                    pubs_raw = get_publications(r["id"])
                    pubs_objs = [FakeR.FakePub(p) for p in pubs_raw]
                    researchers_objs.append(FakeR(r, pubs_objs))

                path = asyncio.run(generate_full_excel(researchers_objs, job_id))
                with open(str(path), "rb") as f:
                    st.download_button(
                        "⬇️ Download Excel",
                        f.read(),
                        path.name,
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    )
                st.success(f"✅ Generated: {path.name}")
            except Exception as e:
                st.error(f"Excel error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: RESEARCHER PROFILE
# ══════════════════════════════════════════════════════════════════════════════
elif page == "👤 Researcher Profile":
    st.markdown('<div class="section-title">Researcher Profile</div>', unsafe_allow_html=True)

    if not job_id:
        st.warning("Select a job from the sidebar.")
        st.stop()

    researchers = get_researchers(job_id)
    resolved = [r for r in researchers if r["is_resolved"]]
    if not resolved:
        st.info("No resolved researchers yet.")
        st.stop()

    opts = {f"#{r['rank'] or '?'} — {r['input_name']} ({r['department'] or '—'})": r["id"]
            for r in resolved}
    sel = st.selectbox("Select Researcher", list(opts.keys()))
    rid = opts[sel]
    r = get_researcher(rid)
    if not r: st.stop()

    pubs = get_publications(rid)
    score = r["score"] or 0
    cat = r["category"] or "Unknown"
    bd = json.loads(r["score_breakdown"] or "{}")
    yearly = json.loads(r["yearly_publications"] or "{}")

    # Header
    hc1, hc2 = st.columns([3, 1])
    with hc1:
        st.markdown(f"## {r['canonical_name'] or r['input_name']}")
        badge_cls = cat.replace(" ", "-")
        st.markdown(
            f'<span class="badge badge-{cat}">{cat}</span> &nbsp; '
            f"**Rank #{r['rank'] or '—'}** &nbsp;|&nbsp; **{score:.1f}/100** &nbsp;|&nbsp; "
            f"{r['department'] or '—'}",
            unsafe_allow_html=True
        )
        if r.get("affiliation"):
            st.caption(f"🏛️ {r['affiliation']}")
        if r.get("scopus_id"):
            st.markdown(f"[🔗 Scopus Profile](https://www.scopus.com/authid/detail.uri?authorId={r['scopus_id']})")

    with hc2:
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=score,
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": score_color(score)},
                "bgcolor": "#1E293B",
                "steps": [
                    {"range": [0, 35], "color": "#2D0A0A"},
                    {"range": [35, 65], "color": "#1A1A2E"},
                    {"range": [65, 100], "color": "#0A2D1A"},
                ],
            },
            number={"font": {"color": "#F1F5F9", "size": 26}},
            title={"text": "Score", "font": {"color": "#CBD5E1"}},
        ))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", height=200,
                          margin=dict(t=40, b=10, l=20, r=20))
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # Metrics
    m1,m2,m3,m4,m5,m6 = st.columns(6)
    m1.metric("H-Index", r["h_index"] or 0)
    m2.metric("Citations", f"{r['total_citations'] or 0:,}")
    m3.metric("Publications", r["total_publications"] or 0)
    m4.metric("Q1 Journals", r["q1_count"] or 0)
    m5.metric("Q2 Journals", r["q2_count"] or 0)
    m6.metric("Co-authors", r["coauthor_count"] or 0)

    st.markdown("---")

    # Charts
    ch1, ch2 = st.columns(2)
    with ch1:
        st.markdown("**📈 Publication Trend**")
        if yearly:
            ydf = pd.DataFrame([(int(k), v) for k, v in yearly.items()],
                               columns=["Year", "Count"]).sort_values("Year")
            fig_t = go.Figure()
            fig_t.add_bar(x=ydf["Year"], y=ydf["Count"],
                          marker_color="#2563EB", name="Publications")
            fig_t.add_scatter(x=ydf["Year"], y=ydf["Count"],
                              mode="lines+markers", line=dict(color="#10B981", width=2),
                              marker=dict(size=6))
            fig_t.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(15,23,42,0.8)",
                font=dict(color="#CBD5E1"), height=280, showlegend=False,
                margin=dict(t=10, b=30, l=40, r=10),
                xaxis=dict(gridcolor="#1E293B"), yaxis=dict(gridcolor="#1E293B"),
            )
            st.plotly_chart(fig_t, use_container_width=True)
        else:
            st.info("No yearly data")

    with ch2:
        st.markdown("**🎯 Score Radar**")
        if bd:
            cats = ["H-Index", "Citations", "Pubs", "Q1/Q2", "Trend", "Collab"]
            vals = [
                bd.get("h_index_norm", 0)*100,
                bd.get("citations_norm", 0)*100,
                bd.get("publications_norm", 0)*100,
                bd.get("q1q2_norm", 0)*100,
                bd.get("trend_norm", 0)*100,
                bd.get("collaboration_norm", 0)*100,
            ]
            fig_r = go.Figure(go.Scatterpolar(
                r=vals+[vals[0]], theta=cats+[cats[0]], fill="toself",
                fillcolor="rgba(37,99,235,0.2)", line=dict(color="#2563EB", width=2),
            ))
            fig_r.update_layout(
                polar=dict(
                    bgcolor="rgba(15,23,42,0.8)",
                    radialaxis=dict(range=[0, 100], gridcolor="#334155"),
                    angularaxis=dict(gridcolor="#334155"),
                ),
                paper_bgcolor="rgba(0,0,0,0)", height=280,
                font=dict(color="#CBD5E1"), showlegend=False,
                margin=dict(t=20, b=20, l=30, r=30),
            )
            st.plotly_chart(fig_r, use_container_width=True)

    # AI Summary
    if r.get("ai_summary"):
        st.markdown("---")
        st.markdown("**🤖 AI Profile Summary**")
        st.markdown(f'<div class="ai-box">{r["ai_summary"]}</div>', unsafe_allow_html=True)

    # Publications
    if pubs:
        st.markdown("---")
        st.markdown(f"**📄 Publications ({len(pubs)})**")
        pubs_df = pd.DataFrame([{
            "Year": p["pub_year"],
            "Title": (p["title"] or "")[:80],
            "Journal": (p["journal_name"] or "")[:40],
            "Q": p["sjr_quartile"] or "—",
            "Cited": p["citations"] or 0,
            "Type": p["doc_type"] or "—",
        } for p in pubs])
        st.dataframe(pubs_df, use_container_width=True, height=350, hide_index=True,
                     column_config={"Cited": st.column_config.NumberColumn(format="%d"),
                                    "Year": st.column_config.NumberColumn(format="%d")})

    # PDF
    if st.button("📥 Generate Individual PDF Report", type="primary"):
        with st.spinner("Generating PDF..."):
            try:
                from researcher_eval.reports.pdf_generator import generate_individual_pdf
                import asyncio

                class FakeR2:
                    def __init__(self, data, pub_list):
                        for k, v in data.items():
                            setattr(self, k, v)
                        self.publications = pub_list
                        self.score_breakdown = json.loads(data.get("score_breakdown") or "{}")
                        # Map category string to value accessor
                    @property
                    def category(self):
                        class Cat:
                            def __init__(self, val): self.value = val
                        c = self.__dict__.get("_category_raw")
                        return Cat(c) if c else None

                class FakePub2:
                    def __init__(self, p):
                        for k, v in p.items(): setattr(self, k, v)

                fr = FakeR2(r, [FakePub2(p) for p in pubs])
                fr._category_raw = r.get("category")
                path = asyncio.run(generate_individual_pdf(fr))
                with open(str(path), "rb") as f:
                    st.download_button("⬇️ Download PDF", f.read(), path.name, "application/pdf")
                st.success(f"✅ {path.name}")
            except Exception as e:
                st.error(f"PDF error: {e}")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: ANALYTICS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📊 Analytics":
    st.markdown('<div class="section-title">Analytics Dashboard</div>', unsafe_allow_html=True)

    if not job_id:
        st.warning("Select a job from the sidebar.")
        st.stop()

    rows = get_researchers(job_id)
    resolved = [r for r in rows if r["is_resolved"] and r["score"] is not None]
    if not resolved:
        st.info("No resolved researchers in this job.")
        st.stop()

    df = pd.DataFrame(resolved)

    # Row 1: Histogram + Pie
    rc1, rc2 = st.columns(2)
    with rc1:
        st.markdown("**Score Distribution**")
        fig_h = px.histogram(df, x="score", nbins=20, color_discrete_sequence=["#2563EB"])
        fig_h.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(15,23,42,0.8)",
                            font=dict(color="#CBD5E1"), height=300,
                            margin=dict(t=10, b=40, l=40, r=10),
                            xaxis=dict(gridcolor="#1E293B"), yaxis=dict(gridcolor="#1E293B"))
        st.plotly_chart(fig_h, use_container_width=True)

    with rc2:
        st.markdown("**Category Distribution**")
        cat_c = df["category"].value_counts()
        cat_colors = {"Excellent":"#059669","Very Good":"#2563EB","Good":"#7C3AED",
                      "Average":"#D97706","Weak":"#DC2626"}
        fig_p = go.Figure(go.Pie(
            labels=cat_c.index.tolist(), values=cat_c.values.tolist(), hole=0.4,
            marker=dict(colors=[cat_colors.get(c,"#64748B") for c in cat_c.index]),
        ))
        fig_p.update_layout(paper_bgcolor="rgba(0,0,0,0)", font=dict(color="#CBD5E1"),
                            height=300, margin=dict(t=10,b=10,l=10,r=10), showlegend=True)
        st.plotly_chart(fig_p, use_container_width=True)

    # Department comparison
    if "department" in df.columns and df["department"].notna().any():
        st.markdown("---")
        st.markdown("**Department Comparison**")
        ds = df.groupby("department").agg(
            avg_score=("score","mean"), count=("score","count"), max_score=("score","max")
        ).reset_index().sort_values("avg_score", ascending=False).head(15)

        fig_d = go.Figure()
        fig_d.add_bar(x=ds["department"], y=ds["avg_score"], name="Avg Score",
                      marker_color="#2563EB", text=ds["avg_score"].round(1), textposition="outside")
        fig_d.add_scatter(x=ds["department"], y=ds["max_score"], mode="markers",
                          name="Max Score", marker=dict(color="#10B981", size=10, symbol="diamond"))
        fig_d.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(15,23,42,0.8)",
            font=dict(color="#CBD5E1"), height=360,
            margin=dict(t=10, b=100, l=40, r=10),
            xaxis=dict(tickangle=-35, gridcolor="#1E293B"),
            yaxis=dict(title="Score", range=[0,100], gridcolor="#1E293B"),
            legend=dict(bgcolor="rgba(0,0,0,0)"),
        )
        st.plotly_chart(fig_d, use_container_width=True)

    # Top 10
    st.markdown("---")
    st.markdown("**🏆 Top 10 Researchers**")
    top10 = df.nsmallest(10, "rank")[
        ["rank","input_name","department","h_index","total_citations","score","category"]
    ].rename(columns={"rank":"Rank","input_name":"Name","department":"Dept",
                       "h_index":"H-Index","total_citations":"Citations",
                       "score":"Score","category":"Category"})
    st.dataframe(
        top10, use_container_width=True, hide_index=True,
        column_config={
            "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.1f"),
            "Citations": st.column_config.NumberColumn(format="%d"),
        }
    )

    # Scatter
    st.markdown("---")
    st.markdown("**H-Index vs Citations**")
    fig_s = px.scatter(
        df, x="h_index", y="total_citations", size="score",
        color="category", hover_name="input_name",
        color_discrete_map={"Excellent":"#059669","Very Good":"#2563EB",
                             "Good":"#7C3AED","Average":"#D97706","Weak":"#DC2626"},
        size_max=40,
    )
    fig_s.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(15,23,42,0.8)",
        font=dict(color="#CBD5E1"), height=400,
        xaxis=dict(gridcolor="#1E293B"), yaxis=dict(gridcolor="#1E293B"),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        margin=dict(t=20, b=40, l=60, r=20),
    )
    st.plotly_chart(fig_s, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: REPORTS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📥 Reports":
    st.markdown('<div class="section-title">Generate Reports</div>', unsafe_allow_html=True)

    if not job_id:
        st.warning("Select a job from the sidebar.")
        st.stop()

    rows = get_researchers(job_id)
    resolved = [r for r in rows if r["is_resolved"]]

    st.markdown(f"Job #{job_id} has **{len(resolved)}** resolved researchers.")
    st.markdown("---")

    rc1, rc2 = st.columns(2)
    with rc1:
        st.markdown("### 📊 Full Excel Report")
        st.markdown("4-sheet workbook: Rankings · Breakdown · Departments · Publications")
        if st.button("Generate Excel", type="primary", use_container_width=True):
            with st.spinner("Generating..."):
                try:
                    from researcher_eval.reports.excel_generator import generate_full_excel
                    import asyncio

                    class ER:
                        def __init__(self, r, pubs):
                            for k, v in r.items(): setattr(self, k, v)
                            self.publications = pubs
                            self.score_breakdown = json.loads(r.get("score_breakdown") or "{}")
                        @property
                        def category(self):
                            class C:
                                def __init__(self, v): self.value = v
                            return C(self.__dict__.get("_category") or self.__dict__.get("category"))

                    class EP:
                        def __init__(self, p):
                            for k, v in p.items(): setattr(self, k, v)

                    objs = []
                    for r in resolved:
                        p_list = [EP(p) for p in get_publications(r["id"])]
                        er = ER(r, p_list)
                        objs.append(er)

                    path = asyncio.run(generate_full_excel(objs, job_id))
                    with open(str(path), "rb") as f:
                        st.download_button(
                            "⬇️ Download Excel",
                            f.read(), path.name,
                            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        )
                    st.success(f"✅ {path.name}")
                except Exception as e:
                    st.error(f"Error: {e}")
                    import traceback
                    st.code(traceback.format_exc())

    with rc2:
        st.markdown("### 📄 Department Summary PDF")
        st.markdown("Multi-page PDF with per-department researcher tables")
        if st.button("Generate PDF", use_container_width=True):
            with st.spinner("Generating..."):
                try:
                    from researcher_eval.reports.pdf_generator import generate_department_pdf
                    import asyncio

                    class PR:
                        def __init__(self, r):
                            for k, v in r.items(): setattr(self, k, v)
                        @property
                        def category(self):
                            class C:
                                def __init__(self, v): self.value = v
                            val = self.__dict__.get("_category") or self.__dict__.get("category")
                            return C(val) if val else None

                    pr_objs = [PR(r) for r in resolved]
                    path = asyncio.run(generate_department_pdf(pr_objs, job_id))
                    with open(str(path), "rb") as f:
                        st.download_button("⬇️ Download PDF", f.read(), path.name, "application/pdf")
                    st.success(f"✅ {path.name}")
                except Exception as e:
                    st.error(f"Error: {e}")
