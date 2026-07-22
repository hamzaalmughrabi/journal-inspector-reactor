"""
reports/pdf_generator.py — ReportLab-based PDF report generation.

Generates:
1. Individual researcher PDF report
2. Department summary PDF report
"""
from __future__ import annotations

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    HRFlowable,
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.flowables import KeepTogether
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics import renderPDF

from researcher_eval.config import settings

logger = logging.getLogger(__name__)

# ── Color Palette ─────────────────────────────────────────────────────────────
PRIMARY = colors.HexColor("#1B3A6B")      # Dark navy
SECONDARY = colors.HexColor("#2563EB")    # Bright blue
ACCENT = colors.HexColor("#10B981")       # Emerald green
WARN = colors.HexColor("#F59E0B")         # Amber
DANGER = colors.HexColor("#EF4444")       # Red
LIGHT_BG = colors.HexColor("#F8FAFC")
DARK_TEXT = colors.HexColor("#1E293B")
LIGHT_TEXT = colors.HexColor("#64748B")
BORDER = colors.HexColor("#CBD5E1")

CATEGORY_COLORS = {
    "Excellent":  colors.HexColor("#059669"),
    "Very Good":  colors.HexColor("#2563EB"),
    "Good":       colors.HexColor("#7C3AED"),
    "Average":    colors.HexColor("#D97706"),
    "Weak":       colors.HexColor("#DC2626"),
    "Unresolved": colors.HexColor("#6B7280"),
}


def _get_styles():
    styles = getSampleStyleSheet()
    custom = {
        "Title": ParagraphStyle("Title", fontName="Helvetica-Bold",
                                fontSize=22, textColor=PRIMARY, spaceAfter=6),
        "Subtitle": ParagraphStyle("Subtitle", fontName="Helvetica",
                                   fontSize=13, textColor=SECONDARY, spaceAfter=12),
        "SectionHeader": ParagraphStyle("SectionHeader", fontName="Helvetica-Bold",
                                        fontSize=13, textColor=PRIMARY, spaceBefore=14, spaceAfter=6),
        "Body": ParagraphStyle("Body", fontName="Helvetica", fontSize=10,
                               textColor=DARK_TEXT, leading=15),
        "Small": ParagraphStyle("Small", fontName="Helvetica", fontSize=8,
                                textColor=LIGHT_TEXT),
        "MetricLabel": ParagraphStyle("MetricLabel", fontName="Helvetica",
                                      fontSize=9, textColor=LIGHT_TEXT),
        "MetricValue": ParagraphStyle("MetricValue", fontName="Helvetica-Bold",
                                      fontSize=16, textColor=PRIMARY),
        "Footer": ParagraphStyle("Footer", fontName="Helvetica", fontSize=8,
                                 textColor=LIGHT_TEXT, alignment=TA_CENTER),
    }
    return custom


def _header_footer(canvas, doc):
    """Draw header and footer on every page."""
    canvas.saveState()
    w, h = A4

    # Header bar
    canvas.setFillColor(PRIMARY)
    canvas.rect(0, h - 2.5 * cm, w, 2.5 * cm, fill=True, stroke=False)

    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 14)
    canvas.drawString(1 * cm, h - 1.5 * cm, settings.app_name)
    canvas.setFont("Helvetica", 9)
    canvas.drawRightString(w - 1 * cm, h - 1.5 * cm,
                           f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")

    # Footer
    canvas.setFillColor(LIGHT_TEXT)
    canvas.setFont("Helvetica", 8)
    canvas.drawCentredString(w / 2, 1 * cm, f"Page {doc.page} — Confidential Academic Evaluation")
    canvas.setStrokeColor(BORDER)
    canvas.line(1 * cm, 1.5 * cm, w - 1 * cm, 1.5 * cm)

    canvas.restoreState()


def _score_bar_drawing(score: float, max_score: float = 100.0) -> Drawing:
    """Create a horizontal score progress bar."""
    d = Drawing(400, 30)
    # Background
    d.add(Rect(0, 8, 360, 14, fillColor=colors.HexColor("#E2E8F0"), strokeColor=None))
    # Fill
    fill_w = (score / max_score) * 360
    cat = _get_category(score)
    fill_color = CATEGORY_COLORS.get(cat, SECONDARY)
    d.add(Rect(0, 8, fill_w, 14, fillColor=fill_color, strokeColor=None))
    # Label
    d.add(String(fill_w + 5, 13, f"{score:.1f}/100",
                 fontName="Helvetica-Bold", fontSize=9, fillColor=DARK_TEXT))
    return d


def _get_category(score: float) -> str:
    if score >= 80: return "Excellent"
    if score >= 65: return "Very Good"
    if score >= 50: return "Good"
    if score >= 35: return "Average"
    return "Weak"


# ── Individual PDF ────────────────────────────────────────────────────────────
async def generate_individual_pdf(researcher) -> Path:
    """
    Generate a PDF report for one researcher.

    Args:
        researcher: SQLAlchemy Researcher model instance (with publications loaded)

    Returns:
        Path to the generated PDF file
    """
    out_dir = settings.reports_dir_path
    filename = f"researcher_{researcher.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    out_path = out_dir / filename

    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=3.5 * cm, bottomMargin=2.5 * cm,
        title=f"Researcher Evaluation — {researcher.input_name}",
    )

    styles = _get_styles()
    story = []

    # ── Name + Category Badge ─────────────────────────────────────────────────
    category = researcher.category.value if researcher.category else "Unresolved"
    cat_color = CATEGORY_COLORS.get(category, LIGHT_TEXT)

    story.append(Paragraph(
        researcher.canonical_name or researcher.input_name,
        styles["Title"]
    ))
    story.append(Paragraph(
        f"<b><font color='#{_hex(cat_color)}'>{category}</font></b> &nbsp;|&nbsp; "
        f"Rank #{researcher.rank or '—'} &nbsp;|&nbsp; "
        f"{researcher.department or 'Department not specified'}",
        styles["Subtitle"]
    ))
    story.append(HRFlowable(color=BORDER, thickness=0.5))
    story.append(Spacer(1, 0.3 * cm))

    # ── Score Bar ─────────────────────────────────────────────────────────────
    score = researcher.score or 0.0
    story.append(Paragraph("Scientific Score", styles["SectionHeader"]))
    story.append(_score_bar_drawing(score))
    story.append(Spacer(1, 0.5 * cm))

    # ── Key Metrics Grid ──────────────────────────────────────────────────────
    story.append(Paragraph("Key Metrics", styles["SectionHeader"]))

    metrics_data = [
        ["H-Index", "Total Citations", "Publications", "Q1/Q2 Ratio"],
        [
            str(researcher.h_index or 0),
            f"{researcher.total_citations or 0:,}",
            str(researcher.total_publications or 0),
            f"{(researcher.q1q2_ratio or 0) * 100:.0f}%",
        ],
        ["Co-authors", "Q1 Journals", "Q2 Journals", "Productivity Trend"],
        [
            str(researcher.coauthor_count or 0),
            str(researcher.q1_count or 0),
            str(researcher.q2_count or 0),
            f"{researcher.productivity_trend or 0:+.2f} pubs/yr",
        ],
    ]

    t = Table(metrics_data, colWidths=[4.2 * cm] * 4)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
        ("BACKGROUND", (0, 2), (-1, 2), LIGHT_BG),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("TEXTCOLOR", (0, 0), (-1, 0), LIGHT_TEXT),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 1), (-1, 1), 15),
        ("TEXTCOLOR", (0, 1), (-1, 1), PRIMARY),
        ("FONTNAME", (0, 2), (-1, 2), "Helvetica"),
        ("FONTSIZE", (0, 2), (-1, 2), 8),
        ("TEXTCOLOR", (0, 2), (-1, 2), LIGHT_TEXT),
        ("FONTNAME", (0, 3), (-1, 3), "Helvetica-Bold"),
        ("FONTSIZE", (0, 3), (-1, 3), 15),
        ("TEXTCOLOR", (0, 3), (-1, 3), PRIMARY),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUND", (0, 0), (-1, -1), [colors.white, colors.white]),
        ("GRID", (0, 0), (-1, -1), 0.3, BORDER),
        ("ROWPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.5 * cm))

    # ── Score Breakdown ───────────────────────────────────────────────────────
    if researcher.score_breakdown:
        story.append(Paragraph("Score Breakdown", styles["SectionHeader"]))
        bd = researcher.score_breakdown
        breakdown_rows = [["Component", "Raw Value", "Normalized", "Weight", "Contribution"]]
        components = [
            ("H-Index",        "h_index_raw",       "h_index_norm",       25),
            ("Citations",      "citations_raw",      "citations_norm",     20),
            ("Publications",   "publications_raw",   "publications_norm",  15),
            ("Q1/Q2 Ratio",    "q1q2_ratio_raw",     "q1q2_norm",          20),
            ("Trend",          "trend_raw",          "trend_norm",         10),
            ("Collaboration",  "collaboration_raw",  "collaboration_norm", 10),
        ]
        for label, raw_k, norm_k, weight in components:
            raw = bd.get(raw_k, 0)
            norm = bd.get(norm_k, 0)
            contribution = norm * weight
            breakdown_rows.append([
                label,
                f"{raw:.2f}" if isinstance(raw, float) else str(raw),
                f"{norm:.3f}",
                f"{weight}%",
                f"{contribution:.1f}",
            ])

        bt = Table(breakdown_rows, colWidths=[4*cm, 3*cm, 3*cm, 2*cm, 3*cm])
        bt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("ROWBACKGROUND", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
            ("GRID", (0, 0), (-1, -1), 0.3, BORDER),
            ("ROWPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(bt)
        story.append(Spacer(1, 0.5 * cm))

    # ── AI Summary ────────────────────────────────────────────────────────────
    if researcher.ai_summary:
        story.append(Paragraph("AI-Generated Profile Summary", styles["SectionHeader"]))
        story.append(Paragraph(researcher.ai_summary, styles["Body"]))
        story.append(Spacer(1, 0.5 * cm))

    # ── Recent Publications ───────────────────────────────────────────────────
    pubs = sorted(
        getattr(researcher, "publications", []) or [],
        key=lambda p: p.pub_year or 0,
        reverse=True
    )[:15]

    if pubs:
        story.append(PageBreak())
        story.append(Paragraph(f"Recent Publications (showing top {len(pubs)})",
                               styles["SectionHeader"]))
        pub_data = [["#", "Year", "Title", "Journal", "Q", "Cited"]]
        for i, p in enumerate(pubs, 1):
            title = (p.title or "")[:60] + ("…" if len(p.title or "") > 60 else "")
            journal = (p.journal_name or "")[:35] + ("…" if len(p.journal_name or "") > 35 else "")
            pub_data.append([
                str(i),
                str(p.pub_year or "—"),
                title,
                journal,
                p.sjr_quartile or "—",
                str(p.citations or 0),
            ])

        pt = Table(pub_data, colWidths=[0.7*cm, 1.3*cm, 6.5*cm, 4*cm, 0.8*cm, 1.2*cm])
        pt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), SECONDARY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ROWBACKGROUND", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
            ("GRID", (0, 0), (-1, -1), 0.3, BORDER),
            ("ROWPADDING", (0, 0), (-1, -1), 4),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(pt)

    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    logger.info(f"Individual PDF generated: {out_path}")
    return out_path


# ── Department Summary PDF ────────────────────────────────────────────────────
async def generate_department_pdf(researchers: List[Any], job_id: int) -> Path:
    """Generate a department-level summary PDF report."""
    out_dir = settings.reports_dir_path
    filename = f"department_summary_job{job_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    out_path = out_dir / filename

    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=3.5 * cm, bottomMargin=2.5 * cm,
        title=f"Department Summary Report — Job #{job_id}",
    )

    styles = _get_styles()
    story = []

    story.append(Paragraph("Department Summary Report", styles["Title"]))
    story.append(Paragraph(
        f"Batch Job #{job_id} — {len(researchers)} Researchers Evaluated",
        styles["Subtitle"]
    ))
    story.append(HRFlowable(color=BORDER, thickness=0.5))
    story.append(Spacer(1, 0.5 * cm))

    # Group by department
    from collections import defaultdict
    dept_groups: Dict[str, List] = defaultdict(list)
    for r in researchers:
        dept = r.department or "Unknown"
        dept_groups[dept].append(r)

    for dept, members in sorted(dept_groups.items()):
        resolved = [m for m in members if m.is_resolved and m.score is not None]
        story.append(KeepTogether([
            Paragraph(f"Department: {dept}", styles["SectionHeader"]),
            Paragraph(
                f"Total: {len(members)} researchers | "
                f"Resolved: {len(resolved)} | "
                f"Avg Score: {sum(m.score for m in resolved) / len(resolved):.1f}" if resolved else "No resolved researchers",
                styles["Body"]
            ),
        ]))

        if resolved:
            table_data = [["Rank", "Name", "Score", "Category", "H-Index", "Citations", "Q1/Q2%"]]
            for r in sorted(resolved, key=lambda x: x.rank or 9999):
                q1q2_pct = f"{(r.q1q2_ratio or 0) * 100:.0f}%"
                table_data.append([
                    str(r.rank or "—"),
                    (r.canonical_name or r.input_name)[:35],
                    f"{r.score:.1f}",
                    r.category.value if r.category else "—",
                    str(r.h_index or 0),
                    f"{r.total_citations or 0:,}",
                    q1q2_pct,
                ])

            dt = Table(table_data, colWidths=[1.2*cm, 5*cm, 1.8*cm, 2.2*cm, 1.5*cm, 2*cm, 1.8*cm])
            dt.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUND", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("GRID", (0, 0), (-1, -1), 0.3, BORDER),
                ("ROWPADDING", (0, 0), (-1, -1), 4),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("ALIGN", (1, 1), (1, -1), "LEFT"),
            ]))
            story.append(dt)

        story.append(Spacer(1, 0.8 * cm))

    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    logger.info(f"Department PDF generated: {out_path}")
    return out_path


def _hex(color: colors.Color) -> str:
    """Convert ReportLab Color to hex string (without #)."""
    try:
        r = int(color.red * 255)
        g = int(color.green * 255)
        b = int(color.blue * 255)
        return f"{r:02X}{g:02X}{b:02X}"
    except Exception:
        return "000000"
