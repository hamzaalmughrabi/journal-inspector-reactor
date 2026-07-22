# Journal Scanner - Stakeholder Report

This repository contains the LaTeX source files for the Journal Scanner Stakeholder Report.

## Compilation Instructions
This project requires `XeLaTeX` or `LuaLaTeX` due to the Arabic text and custom font specifications.

1. Ensure you have a complete TeX distribution installed (e.g., TeX Live, MiKTeX).
2. Ensure you have the required Arabic fonts installed on your system (e.g., Amiri). If not, adjust `report_style.sty` to use a font available on your system (like 'Arial' or 'Times New Roman').
3. Navigate to this directory in your terminal.
4. Run the following command:
   ```bash
   xelatex main.tex
   ```
5. Run the command a second time to ensure the table of contents and references are generated correctly.

## Branding Applied
- **Primary Color**: Deep Navy Blue (`#0F204B`) - Used for main headings and headers.
- **Secondary Color**: Cyan/Teal (`#00A8B5`) - Used for subheadings, bullet points, and card borders.
- **Accent Color**: Gold/Amber (`#FFB347`) - Used for highlights and risk alerts.
- **Visual Style**: Clean, modern academic look with `tcolorbox` mimicking the UI's rounded cards and subtle drop shadows.
- **Typography**: `Amiri` for professional Arabic typesetting.
