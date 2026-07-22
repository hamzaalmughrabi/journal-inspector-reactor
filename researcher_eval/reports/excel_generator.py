"""
reports/excel_generator.py — openpyxl-based Excel report generation.

Generates a multi-sheet Excel workbook:
  Sheet 1: Ranked Researcher Table (with conditional formatting)
  Sheet 2: Score Breakdown per researcher
  Sheet 3: Department Summary pivot
  Sheet 4: Publication Details
"""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, List

import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.series import DataPoint
from openpyxl.styles import (
    Alignment,
    Border,
    Font,
    GradientFill,
    PatternFill,
    Side,
)
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule

from researcher_eval.config import settings

logger = logging.getLogger(__name__)

# ── Color constants ───────────────────────────────────────────────────────────
NAVY = "1B3A6B"
BLUE = "2563EB"
GREEN = "059669"
AMBER = "D97706"
RED = "DC2626"
LIGHT_BLUE = "DBEAFE"
LIGHT_GREEN = "D1FAE5"
LIGHT_RED = "FEE2E2"
WHITE = "FFFFFF"
LIGHT_GRAY = "F8FAFC"
BORDER_GRAY = "CBD5E1"

CATEGORY_BG = {
    "Excellent": "D1FAE5",
    "Very Good": "DBEAFE",
    "Good":      "EDE9FE",
    "Average":   "FEF3C7",
    "Weak":      "FEE2E2",
    "Unresolved": "F1F5F9",
}


def _header_style(navy: bool = True) -> dict:
    fill_color = NAVY if navy else BLUE
    return {
        "font": Font(bold=True, color=WHITE, size=11),
        "fill": PatternFill("solid", fgColor=fill_color),
        "alignment": Alignment(horizontal="center", vertical="center", wrap_text=True),
        "border": Border(
            bottom=Side(style="thin", color=BORDER_GRAY),
            right=Side(style="thin", color=BORDER_GRAY),
        ),
    }


def _apply_style(cell, style_dict: dict):
    for attr, val in style_dict.items():
        setattr(cell, attr, val)


def _data_style(bg: str = WHITE, bold: bool = False, center: bool = True):
    return {
        "fill": PatternFill("solid", fgColor=bg),
        "font": Font(bold=bold, size=10),
        "alignment": Alignment(
            horizontal="center" if center else "left",
            vertical="center",
            wrap_text=False,
        ),
        "border": Border(
            bottom=Side(style="thin", color="E2E8F0"),
            right=Side(style="thin", color="E2E8F0"),
        ),
    }


async def generate_full_excel(researchers: List[Any], job_id: int) -> Path:
    """
    Generate a full Excel workbook for a batch job.

    Args:
        researchers: List of SQLAlchemy Researcher objects (with publications loaded)
        job_id: BatchJob ID

    Returns:
        Path to the generated .xlsx file
    """
    out_dir = settings.reports_dir_path
    filename = f"evaluation_report_job{job_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    out_path = out_dir / filename

    wb = openpyxl.Workbook()
    wb.remove(wb.active)  # Remove default sheet

    resolved = [r for r in researchers if r.is_resolved]

    _build_rankings_sheet(wb, resolved, job_id)
    _build_breakdown_sheet(wb, resolved)
    _build_department_sheet(wb, resolved)
    _build_publications_sheet(wb, resolved)

    wb.save(str(out_path))
    logger.info(f"Excel report generated: {out_path}")
    return out_path


# ── Sheet 1: Rankings ─────────────────────────────────────────────────────────
def _build_rankings_sheet(wb, researchers: List[Any], job_id: int):
    ws = wb.create_sheet("🏆 Rankings")
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A3"

    # Title row
    ws.merge_cells("A1:L1")
    title_cell = ws["A1"]
    title_cell.value = f"Researcher Evaluation Rankings — Job #{job_id} | {datetime.now().strftime('%Y-%m-%d')}"
    title_cell.font = Font(bold=True, size=14, color=WHITE)
    title_cell.fill = PatternFill("solid", fgColor=NAVY)
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    # Headers
    headers = [
        "Rank", "Name", "Department", "Scopus ID",
        "H-Index", "Citations", "Publications", "Q1", "Q2",
        "Q1/Q2 %", "Score", "Category"
    ]
    col_widths = [8, 32, 20, 16, 9, 12, 14, 8, 8, 10, 10, 14]

    for col, (header, width) in enumerate(zip(headers, col_widths), 1):
        cell = ws.cell(row=2, column=col, value=header)
        _apply_style(cell, _header_style())
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.row_dimensions[2].height = 25

    # Data rows
    sorted_researchers = sorted(
        researchers,
        key=lambda r: r.rank or 9999
    )

    for row_idx, r in enumerate(sorted_researchers, 3):
        bg = LIGHT_GRAY if row_idx % 2 == 0 else WHITE
        category = r.category.value if r.category else "Unresolved"
        cat_bg = CATEGORY_BG.get(category, WHITE)

        row_data = [
            r.rank,
            r.canonical_name or r.input_name,
            r.department or "Unknown",
            r.scopus_id or "—",
            r.h_index or 0,
            r.total_citations or 0,
            r.total_publications or 0,
            r.q1_count or 0,
            r.q2_count or 0,
            round((r.q1q2_ratio or 0) * 100, 1),
            round(r.score or 0, 2),
            category,
        ]

        for col, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col, value=value)
            this_bg = cat_bg if col == 12 else bg  # category column gets color
            _apply_style(cell, _data_style(bg=this_bg, center=(col != 2 and col != 3)))
            if col == 12:  # Category
                cell.font = Font(bold=True, size=10)
        ws.row_dimensions[row_idx].height = 18

    # Auto-filter
    ws.auto_filter.ref = f"A2:{get_column_letter(len(headers))}{len(sorted_researchers) + 2}"

    # Score conditional formatting (column K = 11)
    if sorted_researchers:
        last_row = len(sorted_researchers) + 2
        score_col = "K"
        ws.conditional_formatting.add(
            f"{score_col}3:{score_col}{last_row}",
            ColorScaleRule(
                start_type="num", start_value=0, start_color="FEE2E2",
                mid_type="num", mid_value=50, mid_color="FEF3C7",
                end_type="num", end_value=100, end_color="D1FAE5",
            )
        )

    # Add bar chart for top 20 researchers
    if len(sorted_researchers) > 1:
        chart = BarChart()
        chart.type = "bar"
        chart.title = "Top Researchers by Score"
        chart.y_axis.title = "Score"
        chart.x_axis.title = "Researcher"
        chart.style = 10
        chart.height = 12
        chart.width = 20

        n = min(20, len(sorted_researchers))
        data_ref = Reference(ws, min_col=11, min_row=2, max_row=n + 2)
        cats_ref = Reference(ws, min_col=2, min_row=3, max_row=n + 2)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats_ref)
        ws.add_chart(chart, f"N3")


# ── Sheet 2: Score Breakdown ──────────────────────────────────────────────────
def _build_breakdown_sheet(wb, researchers: List[Any]):
    ws = wb.create_sheet("📊 Score Breakdown")
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A2"

    headers = [
        "Name", "Score", "H-Index Norm", "Citations Norm",
        "Pubs Norm", "Q1Q2 Norm", "Trend Norm", "Collab Norm",
        "H-Index (25%)", "Citations (20%)", "Pubs (15%)",
        "Q1Q2 (20%)", "Trend (10%)", "Collab (10%)"
    ]
    col_widths = [30, 8, 13, 13, 12, 11, 11, 11, 12, 14, 10, 11, 10, 11]

    for col, (h, w) in enumerate(zip(headers, col_widths), 1):
        cell = ws.cell(row=1, column=col, value=h)
        _apply_style(cell, _header_style())
        ws.column_dimensions[get_column_letter(col)].width = w
    ws.row_dimensions[1].height = 25

    for row_idx, r in enumerate(researchers, 2):
        bg = LIGHT_GRAY if row_idx % 2 == 0 else WHITE
        bd = r.score_breakdown or {}

        def g(k, default=0.0):
            v = bd.get(k, default)
            return round(float(v), 4) if v is not None else 0.0

        row_data = [
            r.canonical_name or r.input_name,
            round(r.score or 0, 2),
            g("h_index_norm"),
            g("citations_norm"),
            g("publications_norm"),
            g("q1q2_norm"),
            g("trend_norm"),
            g("collaboration_norm"),
            round(g("h_index_norm") * 25, 2),
            round(g("citations_norm") * 20, 2),
            round(g("publications_norm") * 15, 2),
            round(g("q1q2_norm") * 20, 2),
            round(g("trend_norm") * 10, 2),
            round(g("collaboration_norm") * 10, 2),
        ]

        for col, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col, value=value)
            _apply_style(cell, _data_style(bg=bg, center=(col != 1)))
        ws.row_dimensions[row_idx].height = 18

    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(researchers) + 1}"


# ── Sheet 3: Department Summary ───────────────────────────────────────────────
def _build_department_sheet(wb, researchers: List[Any]):
    ws = wb.create_sheet("🏛️ Departments")
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A2"

    headers = [
        "Department", "Total Researchers", "Resolved",
        "Avg Score", "Max Score", "Min Score",
        "Excellent", "Very Good", "Good", "Average", "Weak",
        "Top Researcher"
    ]
    col_widths = [24, 18, 10, 11, 11, 11, 11, 11, 8, 10, 8, 30]

    for col, (h, w) in enumerate(zip(headers, col_widths), 1):
        cell = ws.cell(row=1, column=col, value=h)
        _apply_style(cell, _header_style())
        ws.column_dimensions[get_column_letter(col)].width = w
    ws.row_dimensions[1].height = 25

    # Group by department
    from collections import defaultdict
    dept_groups = defaultdict(list)
    for r in researchers:
        dept_groups[r.department or "Unknown"].append(r)

    for row_idx, (dept, members) in enumerate(sorted(dept_groups.items()), 2):
        bg = LIGHT_GRAY if row_idx % 2 == 0 else WHITE
        scores = [m.score for m in members if m.score is not None]
        categories = [m.category.value if m.category else "Unresolved" for m in members]
        top = max(members, key=lambda x: x.score or 0, default=None)

        row_data = [
            dept,
            len(members),
            sum(1 for m in members if m.is_resolved),
            round(sum(scores) / len(scores), 2) if scores else 0,
            max(scores) if scores else 0,
            min(scores) if scores else 0,
            categories.count("Excellent"),
            categories.count("Very Good"),
            categories.count("Good"),
            categories.count("Average"),
            categories.count("Weak"),
            (top.canonical_name or top.input_name) if top else "—",
        ]

        for col, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col, value=value)
            _apply_style(cell, _data_style(bg=bg, center=(col != 1 and col != 12)))
        ws.row_dimensions[row_idx].height = 18


# ── Sheet 4: Publications ─────────────────────────────────────────────────────
def _build_publications_sheet(wb, researchers: List[Any]):
    ws = wb.create_sheet("📄 Publications")
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A2"

    headers = [
        "Researcher", "Department", "Year", "Title",
        "Journal", "ISSN", "Quartile", "Citations", "Doc Type"
    ]
    col_widths = [28, 20, 7, 50, 30, 12, 9, 10, 14]

    for col, (h, w) in enumerate(zip(headers, col_widths), 1):
        cell = ws.cell(row=1, column=col, value=h)
        _apply_style(cell, _header_style(navy=False))
        ws.column_dimensions[get_column_letter(col)].width = w
    ws.row_dimensions[1].height = 25

    row_idx = 2
    for r in researchers:
        name = r.canonical_name or r.input_name
        pubs = getattr(r, "publications", []) or []
        for p in sorted(pubs, key=lambda x: x.pub_year or 0, reverse=True):
            bg = LIGHT_GRAY if row_idx % 2 == 0 else WHITE

            q_bg = {
                "Q1": LIGHT_GREEN, "Q2": LIGHT_BLUE,
            }.get(p.sjr_quartile or "", bg)

            row_data = [
                name,
                r.department or "Unknown",
                p.pub_year,
                p.title or "",
                p.journal_name or "",
                p.issn or "",
                p.sjr_quartile or "",
                p.citations or 0,
                p.doc_type or "",
            ]

            for col, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_idx, column=col, value=value)
                this_bg = q_bg if col == 7 else bg
                _apply_style(cell, _data_style(bg=this_bg, center=(col not in [1, 2, 4, 5])))
            ws.row_dimensions[row_idx].height = 16
            row_idx += 1

    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{row_idx - 1}"
