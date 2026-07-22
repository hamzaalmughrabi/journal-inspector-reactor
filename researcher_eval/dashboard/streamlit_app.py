"""
dashboard/streamlit_app.py — Full Streamlit dashboard for researcher evaluation.

Pages:
  📤 Upload & Process
  🏆 Rankings
  👤 Researcher Profile
  📊 Analytics

Run with: streamlit run researcher_eval/dashboard/streamlit_app.py
"""
from __future__ import annotations

import io
import time
from typing import Any, Dict, List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

# ── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Scopus Researcher Evaluation",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── API Base URL ──────────────────────────────────────────────────────────────
import os
API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000")

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Main background */
.stApp {
    background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
    color: #E2E8F0;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1B3A6B 0%, #0F172A 100%);
}
[data-testid="stSidebar"] * {
    color: #CBD5E1 !important;
}

/* Cards */
.metric-card {
    background: rgba(30, 41, 59, 0.8);
    border: 1px solid rgba(99, 102, 241, 0.3);
    border-radius: 12px;
    padding: 20px 24px;
    text-align: center;
    backdrop-filter: blur(10px);
    transition: transform 0.2s, box-shadow 0.2s;
}
.metric-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 30px rgba(37, 99, 235, 0.3);
}
.metric-value {
    font-size: 2.4rem;
    font-weight: 700;
    background: linear-gradient(135deg, #60A5FA, #818CF8);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    line-height: 1.1;
}
.metric-label {
    font-size: 0.8rem;
    color: #64748B;
    margin-top: 4px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

/* Category badges */
.badge-excellent { background: #059669; color: white; padding: 3px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; }
.badge-very-good { background: #2563EB; color: white; padding: 3px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; }
.badge-good      { background: #7C3AED; color: white; padding: 3px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; }
.badge-average   { background: #D97706; color: white; padding: 3px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; }
.badge-weak      { background: #DC2626; color: white; padding: 3px 10px; border-radius: 20px; font-size: 0.75rem; font-weight: 600; }

/* Progress bar */
.score-bar-bg {
    background: #1E293B;
    border-radius: 8px;
    height: 20px;
    width: 100%;
    overflow: hidden;
}
.score-bar-fill {
    height: 100%;
    border-radius: 8px;
    transition: width 0.5s ease;
    background: linear-gradient(90deg, #2563EB, #10B981);
}

/* Section headers */
.section-title {
    font-size: 1.5rem;
    font-weight: 700;
    color: #F1F5F9;
    border-left: 4px solid #2563EB;
    padding-left: 12px;
    margin: 24px 0 16px;
}

/* Summary box */
.ai-summary-box {
    background: rgba(37, 99, 235, 0.1);
    border: 1px solid rgba(37, 99, 235, 0.3);
    border-radius: 8px;
    padding: 16px;
    font-size: 0.9rem;
    line-height: 1.6;
    color: #CBD5E1;
}

/* Streamlit overrides */
div[data-testid="stMetric"] {
    background: rgba(30, 41, 59, 0.6);
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 12px 16px;
}
div[data-testid="stMetric"] label {
    color: #64748B !important;
    font-size: 0.8rem;
}
div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: #60A5FA !important;
    font-weight: 700;
}
</style>
""", unsafe_allow_html=True)


# ── API helpers ───────────────────────────────────────────────────────────────
def api_get(path: str, params: dict = None) -> Optional[Any]:
    try:
        r = requests.get(f"{API_BASE}{path}", params=params, timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None


def api_post(path: str, **kwargs) -> Optional[Any]:
    try:
        r = requests.post(f"{API_BASE}{path}", **kwargs, timeout=30)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None


def badge_html(category: str) -> str:
    cls = category.lower().replace(" ", "-")
    return f'<span class="badge-{cls}">{category}</span>'


def score_color(score: float) -> str:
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
        ["📤 Upload & Process", "🏆 Rankings", "👤 Researcher Profile", "📊 Analytics"],
        label_visibility="collapsed",
    )

    st.markdown("---")

    # Job selector
    jobs_data = api_get("/jobs/") or []
    job_options = {f"Job #{j['job_id']} — {j.get('filename', '')[:20]} ({j['status']})": j["job_id"]
                   for j in jobs_data}

    if job_options:
        selected_label = st.selectbox("Active Job", list(job_options.keys()))
        st.session_state["active_job_id"] = job_options.get(selected_label)
    else:
        st.info("No jobs yet. Upload a file to start.")
        st.session_state["active_job_id"] = None

    st.markdown("---")
    st.caption(f"API: `{API_BASE}`")

active_job_id = st.session_state.get("active_job_id")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1: UPLOAD & PROCESS
# ══════════════════════════════════════════════════════════════════════════════
if page == "📤 Upload & Process":
    st.markdown('<div class="section-title">Upload Researcher List</div>', unsafe_allow_html=True)

    col1, col2 = st.columns([2, 1])

    with col1:
        uploaded_file = st.file_uploader(
            "Upload CSV or Excel file",
            type=["csv", "xlsx", "xls"],
            help="File must contain at minimum a column with researcher full names.",
        )

        if uploaded_file:
            # Preview
            try:
                if uploaded_file.name.endswith((".xlsx", ".xls")):
                    df_preview = pd.read_excel(uploaded_file)
                else:
                    df_preview = pd.read_csv(uploaded_file)
                uploaded_file.seek(0)

                st.success(f"✅ File loaded: {len(df_preview)} rows, {len(df_preview.columns)} columns")
                st.dataframe(df_preview.head(5), use_container_width=True)

                with st.expander("⚙️ Column Mapping"):
                    name_col = st.selectbox("Name Column", df_preview.columns.tolist(), index=0)
                    dept_options = ["(none)"] + df_preview.columns.tolist()
                    dept_col = st.selectbox("Department Column (optional)", dept_options)
                    if dept_col == "(none)":
                        dept_col = None

                if st.button("🚀 Start Evaluation", type="primary", use_container_width=True):
                    with st.spinner("Submitting batch job..."):
                        params = {"name_column": name_col}
                        if dept_col:
                            params["department_column"] = dept_col

                        result = api_post(
                            "/jobs/upload",
                            files={"file": (uploaded_file.name, uploaded_file.getvalue())},
                            params=params,
                        )

                    if result:
                        job_id = result.get("job_id")
                        st.success(f"✅ Job #{job_id} started! Processing {result.get('total_researchers')} researchers.")
                        st.session_state["active_job_id"] = job_id
                        st.rerun()

            except Exception as e:
                st.error(f"Error reading file: {e}")

    with col2:
        st.markdown("### 📋 CSV Format Guide")
        st.markdown("""
        Your file should have:
        - **Name** (required): Full researcher name
        - **Department** (optional): Faculty/department

        **Example:**
        """)
        example_df = pd.DataFrame({
            "Name": ["Mohammed Al-Ahmad", "Sara Hassan", "Ahmed Khalil"],
            "Department": ["Computer Science", "Medicine", "Engineering"],
        })
        st.dataframe(example_df, use_container_width=True, hide_index=True)

        st.download_button(
            "⬇️ Download Template",
            data=example_df.to_csv(index=False),
            file_name="researcher_template.csv",
            mime="text/csv",
        )

    # ── Job Progress ──────────────────────────────────────────────────────────
    if active_job_id:
        st.markdown("---")
        st.markdown('<div class="section-title">Job Progress</div>', unsafe_allow_html=True)

        status = api_get(f"/jobs/{active_job_id}/status")
        if status:
            cols = st.columns(4)
            cols[0].metric("Status", status["status"].upper())
            cols[1].metric("Progress", f"{status['progress_pct']:.1f}%")
            cols[2].metric("Processed", f"{status['processed_researchers']}/{status['total_researchers']}")
            cols[3].metric("Failed", status["failed_researchers"])

            st.progress(status["progress_pct"] / 100)

            if status["status"] == "running":
                if st.button("🔄 Refresh"):
                    st.rerun()
                time.sleep(3)
                st.rerun()
            elif status["status"] == "completed":
                st.success("✅ Evaluation complete! Navigate to Rankings to see results.")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2: RANKINGS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "🏆 Rankings":
    st.markdown('<div class="section-title">Researcher Rankings</div>', unsafe_allow_html=True)

    if not active_job_id:
        st.warning("Please select or create a job from the sidebar.")
        st.stop()

    # ── Filters ───────────────────────────────────────────────────────────────
    with st.expander("🔍 Filters", expanded=True):
        f_col1, f_col2, f_col3, f_col4 = st.columns(4)
        with f_col1:
            dept_filter = st.text_input("Department contains", "")
        with f_col2:
            cat_options = ["All", "Excellent", "Very Good", "Good", "Average", "Weak"]
            cat_filter = st.selectbox("Category", cat_options)
        with f_col3:
            min_score = st.slider("Min Score", 0, 100, 0)
        with f_col4:
            max_score = st.slider("Max Score", 0, 100, 100)

    # ── Fetch results ─────────────────────────────────────────────────────────
    params = {
        "department": dept_filter if dept_filter else None,
        "category": cat_filter if cat_filter != "All" else None,
        "min_score": min_score,
        "max_score": max_score,
    }
    params = {k: v for k, v in params.items() if v is not None}

    results = api_get(f"/jobs/{active_job_id}/results", params=params)

    if not results:
        st.info("No results yet. Check back after the evaluation completes.")
        st.stop()

    # ── Summary cards ─────────────────────────────────────────────────────────
    resolved = [r for r in results if r["is_resolved"] and r["score"] is not None]
    total = len(results)
    avg_score = sum(r["score"] for r in resolved) / len(resolved) if resolved else 0
    excellent_count = sum(1 for r in resolved if r["category"] == "Excellent")

    card_cols = st.columns(4)
    card_cols[0].metric("Total Researchers", total)
    card_cols[1].metric("Resolved", f"{len(resolved)} ({len(resolved)/total*100:.0f}%)")
    card_cols[2].metric("Avg Score", f"{avg_score:.1f}")
    card_cols[3].metric("Excellent Category", excellent_count)

    st.markdown("---")

    # ── Table ─────────────────────────────────────────────────────────────────
    df = pd.DataFrame(results)
    if df.empty:
        st.info("No results match the current filters.")
        st.stop()

    # Build display dataframe
    display_cols = {
        "rank": "Rank",
        "input_name": "Name",
        "department": "Department",
        "h_index": "H-Index",
        "total_citations": "Citations",
        "total_publications": "Publications",
        "q1q2_ratio": "Q1/Q2 %",
        "score": "Score",
        "category": "Category",
    }

    df_display = df[[c for c in display_cols.keys() if c in df.columns]].copy()
    df_display = df_display.rename(columns=display_cols)
    if "Q1/Q2 %" in df_display.columns:
        df_display["Q1/Q2 %"] = (df_display["Q1/Q2 %"] * 100).round(1)

    st.dataframe(
        df_display,
        use_container_width=True,
        height=500,
        column_config={
            "Rank": st.column_config.NumberColumn(format="%d"),
            "Score": st.column_config.ProgressColumn(
                "Score", min_value=0, max_value=100, format="%.1f"
            ),
            "Citations": st.column_config.NumberColumn(format="%d"),
            "H-Index": st.column_config.NumberColumn(format="%d"),
            "Q1/Q2 %": st.column_config.NumberColumn(format="%.1f%%"),
        },
        hide_index=True,
    )

    # ── Export ────────────────────────────────────────────────────────────────
    col_dl1, col_dl2 = st.columns(2)
    with col_dl1:
        csv_data = df_display.to_csv(index=False)
        st.download_button("⬇️ Export CSV", csv_data, "rankings.csv", "text/csv",
                           use_container_width=True)
    with col_dl2:
        if st.button("📊 Generate Excel Report", use_container_width=True):
            with st.spinner("Generating Excel..."):
                task = api_post(f"/reports/excel/{active_job_id}")
                if task:
                    st.success(f"Report queued. Task ID: {task.get('task_id')}")
                    st.info("Download from /reports/download/{task_id} when ready.")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 3: RESEARCHER PROFILE
# ══════════════════════════════════════════════════════════════════════════════
elif page == "👤 Researcher Profile":
    st.markdown('<div class="section-title">Researcher Profile</div>', unsafe_allow_html=True)

    if not active_job_id:
        st.warning("Please select a job from the sidebar.")
        st.stop()

    # Load researcher list for dropdown
    all_researchers = api_get(f"/jobs/{active_job_id}/results") or []
    resolved_list = [r for r in all_researchers if r["is_resolved"]]

    if not resolved_list:
        st.info("No resolved researchers in this job yet.")
        st.stop()

    options = {f"#{r['rank'] or '?'} — {r['input_name']} ({r.get('department', '—')})": r["id"]
               for r in resolved_list}
    selected_label = st.selectbox("Select Researcher", list(options.keys()))
    researcher_id = options[selected_label]

    # Fetch full profile
    profile = api_get(f"/researchers/{researcher_id}")
    if not profile:
        st.stop()

    # ── Header ────────────────────────────────────────────────────────────────
    p_col1, p_col2 = st.columns([3, 1])
    with p_col1:
        cat = profile.get("category", "Unknown")
        score = profile.get("score", 0) or 0
        rank = profile.get("rank", "—")
        st.markdown(f"## {profile.get('canonical_name') or profile.get('input_name')}")
        st.markdown(
            f"{badge_html(cat)} &nbsp; "
            f"**Rank #{rank}** &nbsp;|&nbsp; "
            f"**Score: {score:.1f}/100** &nbsp;|&nbsp; "
            f"{profile.get('department', 'No Department')}",
            unsafe_allow_html=True,
        )
        if profile.get("affiliation"):
            st.caption(f"🏛️ {profile['affiliation']}")
        if profile.get("scopus_id"):
            scopus_url = f"https://www.scopus.com/authid/detail.uri?authorId={profile['scopus_id']}"
            st.markdown(f"[🔗 View on Scopus]({scopus_url})")

    with p_col2:
        # Score gauge
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=score,
            domain={"x": [0, 1], "y": [0, 1]},
            title={"text": "Score", "font": {"color": "#CBD5E1"}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#CBD5E1"},
                "bar": {"color": score_color(score)},
                "bgcolor": "#1E293B",
                "bordercolor": "#334155",
                "steps": [
                    {"range": [0, 35], "color": "#3F1212"},
                    {"range": [35, 50], "color": "#3F2F00"},
                    {"range": [50, 65], "color": "#1A0A3F"},
                    {"range": [65, 80], "color": "#0A1F3F"},
                    {"range": [80, 100], "color": "#0A3F20"},
                ],
            },
            number={"font": {"color": "#F1F5F9", "size": 28}},
        ))
        fig_gauge.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=40, b=10, l=20, r=20), height=200
        )
        st.plotly_chart(fig_gauge, use_container_width=True)

    st.markdown("---")

    # ── Key Metrics ───────────────────────────────────────────────────────────
    m1, m2, m3, m4, m5, m6 = st.columns(6)
    m1.metric("H-Index", profile.get("h_index", 0))
    m2.metric("Citations", f"{profile.get('total_citations', 0):,}")
    m3.metric("Publications", profile.get("total_publications", 0))
    m4.metric("Q1 Journals", profile.get("q1_count", 0))
    m5.metric("Q2 Journals", profile.get("q2_count", 0))
    q1q2_pct = (profile.get("q1q2_ratio") or 0) * 100
    m6.metric("Q1/Q2 Ratio", f"{q1q2_pct:.0f}%")

    st.markdown("---")

    # ── Charts Row ────────────────────────────────────────────────────────────
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("**📈 Publication Trend**")
        yearly = profile.get("yearly_publications") or {}
        if yearly:
            years = sorted(yearly.keys())
            counts = [yearly[y] for y in years]
            fig_trend = go.Figure()
            fig_trend.add_trace(go.Bar(
                x=years, y=counts,
                marker_color=[score_color(c * 10) for c in counts],
                name="Publications"
            ))
            fig_trend.add_trace(go.Scatter(
                x=years, y=counts,
                mode="lines+markers",
                line=dict(color="#60A5FA", width=2),
                marker=dict(size=6),
                name="Trend",
            ))
            fig_trend.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(15,23,42,0.8)",
                font=dict(color="#CBD5E1"), height=280,
                margin=dict(t=10, b=30, l=40, r=10),
                xaxis=dict(gridcolor="#1E293B"), yaxis=dict(gridcolor="#1E293B"),
                showlegend=False,
            )
            st.plotly_chart(fig_trend, use_container_width=True)
        else:
            st.info("No yearly data available.")

    with chart_col2:
        st.markdown("**🎯 Score Radar**")
        bd = profile.get("score_breakdown") or {}
        if bd:
            categories_radar = ["H-Index", "Citations", "Publications", "Q1/Q2", "Trend", "Collaboration"]
            values_radar = [
                bd.get("h_index_norm", 0) * 100,
                bd.get("citations_norm", 0) * 100,
                bd.get("publications_norm", 0) * 100,
                bd.get("q1q2_norm", 0) * 100,
                bd.get("trend_norm", 0) * 100,
                bd.get("collaboration_norm", 0) * 100,
            ]
            fig_radar = go.Figure(go.Scatterpolar(
                r=values_radar + [values_radar[0]],
                theta=categories_radar + [categories_radar[0]],
                fill="toself",
                fillcolor="rgba(37, 99, 235, 0.2)",
                line=dict(color="#2563EB", width=2),
                marker=dict(color="#60A5FA"),
            ))
            fig_radar.update_layout(
                polar=dict(
                    bgcolor="rgba(15,23,42,0.8)",
                    radialaxis=dict(range=[0, 100], gridcolor="#334155", tickcolor="#64748B"),
                    angularaxis=dict(gridcolor="#334155"),
                ),
                paper_bgcolor="rgba(0,0,0,0)", height=280,
                margin=dict(t=20, b=20, l=30, r=30),
                font=dict(color="#CBD5E1"),
                showlegend=False,
            )
            st.plotly_chart(fig_radar, use_container_width=True)

    # ── AI Summary ────────────────────────────────────────────────────────────
    if profile.get("ai_summary"):
        st.markdown("---")
        st.markdown("**🤖 AI Profile Summary**")
        st.markdown(
            f'<div class="ai-summary-box">{profile["ai_summary"]}</div>',
            unsafe_allow_html=True
        )

    # ── Publications Table ────────────────────────────────────────────────────
    pubs = profile.get("publications", [])
    if pubs:
        st.markdown("---")
        st.markdown(f"**📄 Publications ({len(pubs)} total)**")

        pubs_df = pd.DataFrame(pubs)[["pub_year", "title", "journal_name", "sjr_quartile", "citations", "doc_type"]]
        pubs_df.columns = ["Year", "Title", "Journal", "Quartile", "Citations", "Type"]
        pubs_df = pubs_df.sort_values("Year", ascending=False)

        st.dataframe(
            pubs_df,
            use_container_width=True,
            height=350,
            column_config={
                "Citations": st.column_config.NumberColumn(format="%d"),
                "Year": st.column_config.NumberColumn(format="%d"),
                "Quartile": st.column_config.TextColumn(),
            },
            hide_index=True,
        )

    # ── PDF Download ──────────────────────────────────────────────────────────
    if st.button("📥 Generate Individual PDF Report", type="primary"):
        with st.spinner("Generating PDF..."):
            task = api_post(
                f"/reports/pdf/{researcher_id}",
                params={"job_id": active_job_id}
            )
            if task:
                st.success(f"PDF queued! Task: `{task.get('task_id')}`")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 4: ANALYTICS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📊 Analytics":
    st.markdown('<div class="section-title">Analytics Dashboard</div>', unsafe_allow_html=True)

    if not active_job_id:
        st.warning("Please select a job from the sidebar.")
        st.stop()

    results = api_get(f"/jobs/{active_job_id}/results") or []
    resolved = [r for r in results if r["is_resolved"] and r["score"] is not None]

    if not resolved:
        st.info("No resolved researchers in this job.")
        st.stop()

    df = pd.DataFrame(resolved)

    # ── Row 1: Score Distribution + Category Pie ──────────────────────────────
    row1_col1, row1_col2 = st.columns(2)

    with row1_col1:
        st.markdown("**Score Distribution**")
        fig_hist = px.histogram(
            df, x="score", nbins=20,
            color_discrete_sequence=["#2563EB"],
            title="",
        )
        fig_hist.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(15,23,42,0.8)",
            font=dict(color="#CBD5E1"), height=300,
            margin=dict(t=10, b=40, l=40, r=10),
            xaxis=dict(title="Score", gridcolor="#1E293B"),
            yaxis=dict(title="Count", gridcolor="#1E293B"),
        )
        st.plotly_chart(fig_hist, use_container_width=True)

    with row1_col2:
        st.markdown("**Category Distribution**")
        if "category" in df.columns:
            cat_counts = df["category"].value_counts()
            cat_colors = {
                "Excellent": "#059669", "Very Good": "#2563EB", "Good": "#7C3AED",
                "Average": "#D97706", "Weak": "#DC2626",
            }
            fig_pie = go.Figure(go.Pie(
                labels=cat_counts.index.tolist(),
                values=cat_counts.values.tolist(),
                marker=dict(colors=[cat_colors.get(c, "#64748B") for c in cat_counts.index]),
                hole=0.45,
                textinfo="label+percent",
            ))
            fig_pie.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#CBD5E1"), height=300,
                margin=dict(t=10, b=10, l=10, r=10),
                showlegend=False,
            )
            st.plotly_chart(fig_pie, use_container_width=True)

    # ── Row 2: Department Comparison ──────────────────────────────────────────
    if "department" in df.columns:
        st.markdown("---")
        st.markdown("**Department Comparison**")
        dept_stats = df.groupby("department").agg(
            avg_score=("score", "mean"),
            count=("score", "count"),
            max_score=("score", "max"),
        ).reset_index().sort_values("avg_score", ascending=False).head(15)

        fig_dept = go.Figure()
        fig_dept.add_trace(go.Bar(
            x=dept_stats["department"],
            y=dept_stats["avg_score"],
            name="Avg Score",
            marker_color="#2563EB",
            text=dept_stats["avg_score"].round(1),
            textposition="outside",
        ))
        fig_dept.add_trace(go.Scatter(
            x=dept_stats["department"],
            y=dept_stats["max_score"],
            mode="markers",
            name="Max Score",
            marker=dict(color="#10B981", size=10, symbol="diamond"),
        ))
        fig_dept.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(15,23,42,0.8)",
            font=dict(color="#CBD5E1"), height=380,
            margin=dict(t=10, b=100, l=40, r=10),
            xaxis=dict(tickangle=-35, gridcolor="#1E293B"),
            yaxis=dict(title="Score", range=[0, 100], gridcolor="#1E293B"),
            legend=dict(bgcolor="rgba(0,0,0,0)"),
        )
        st.plotly_chart(fig_dept, use_container_width=True)

    # ── Top 10 Leaderboard ────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("**🏆 Top 10 Researchers**")
    top10 = df.nsmallest(10, "rank")[["rank", "input_name", "department", "h_index",
                                      "total_citations", "score", "category"]]
    top10.columns = ["Rank", "Name", "Department", "H-Index", "Citations", "Score", "Category"]

    st.dataframe(
        top10,
        use_container_width=True,
        column_config={
            "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.1f"),
            "Citations": st.column_config.NumberColumn(format="%d"),
        },
        hide_index=True,
    )

    # ── Scatter: h-index vs citations ─────────────────────────────────────────
    st.markdown("---")
    st.markdown("**H-Index vs Citations (bubble size = score)**")
    fig_scatter = px.scatter(
        df,
        x="h_index", y="total_citations",
        size="score",
        color="category",
        hover_name="input_name",
        hover_data={"score": ":.1f", "department": True},
        color_discrete_map={
            "Excellent": "#059669", "Very Good": "#2563EB", "Good": "#7C3AED",
            "Average": "#D97706", "Weak": "#DC2626",
        },
        size_max=40,
    )
    fig_scatter.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(15,23,42,0.8)",
        font=dict(color="#CBD5E1"), height=420,
        margin=dict(t=20, b=40, l=60, r=20),
        xaxis=dict(title="H-Index", gridcolor="#1E293B"),
        yaxis=dict(title="Total Citations", gridcolor="#1E293B"),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    # ── Generate Reports ──────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("**📥 Generate Reports**")
    btn_col1, btn_col2 = st.columns(2)
    with btn_col1:
        if st.button("📊 Full Excel Report", use_container_width=True, type="primary"):
            task = api_post(f"/reports/excel/{active_job_id}")
            if task:
                st.success(f"Excel queued. Task: `{task.get('task_id')}`")
    with btn_col2:
        if st.button("📄 Department Summary PDF", use_container_width=True):
            task = api_post(f"/reports/department-summary/{active_job_id}")
            if task:
                st.success(f"PDF queued. Task: `{task.get('task_id')}`")
