"""Build the staffing workbook with live formulas, so planners can change an assumption and see FTEs move.

    python excel/build_workbook.py
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "excel" / "FY27_Staffing_Plan.xlsx"
HEAD = Font(bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="257DE0")
INPUT_FILL = PatternFill("solid", fgColor="FFF4CC")


def header(ws, cols):
    for i, c in enumerate(cols, 1):
        cell = ws.cell(row=1, column=i, value=c)
        cell.font, cell.fill = HEAD, HEAD_FILL
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = max(12, len(c) + 2)
    ws.freeze_panes = "A2"


def main() -> None:
    fc = pd.read_csv(ROOT / "output/forecast_fy27.csv")
    std = pd.read_csv(ROOT / "data/labor_standards.csv")
    hc = pd.read_csv(ROOT / "data/current_headcount.csv")
    wb = Workbook()

    # Inputs
    ws = wb.active
    ws.title = "Inputs"
    ws["A1"], ws["A1"].font = "Planning assumptions (yellow cells can be changed)", Font(bold=True, size=12)
    rows = [("Hours per FTE per week", 40, "HoursPerFTE"), ("Unplanned absence rate", 0.06, "AbsenceRate"),
            ("Planned time off rate", 0.06, "PTORate"), ("Overtime cap (share of straight time)", 0.10, "OvertimeCap")]
    for r, (label, val, name) in enumerate(rows, 3):
        ws.cell(row=r, column=1, value=label)
        c = ws.cell(row=r, column=2, value=val)
        c.fill = INPUT_FILL
        if isinstance(val, float):
            c.number_format = "0.0%"
        wb.defined_names[name] = DefinedName(name, attr_text=f"Inputs!$B${r}")
    ws.cell(row=8, column=1, value="Productive hours per FTE")
    ws.cell(row=8, column=2, value="=HoursPerFTE*(1-AbsenceRate-PTORate)").number_format = "0.0"
    wb.defined_names["ProductiveHours"] = DefinedName("ProductiveHours", attr_text="Inputs!$B$8")
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 40, 12

    # Standards and headcount
    st = wb.create_sheet("Standards")
    header(st, ["dc_code", "function", "units_per_hour", "headcount"])
    merged = std.merge(hc, on=["dc_code", "function"])
    for r, row in enumerate(merged.itertuples(index=False), 2):
        st.append([row.dc_code, row.function, row.units_per_hour, row.headcount])
        st.cell(row=r, column=3).fill = INPUT_FILL
        st.cell(row=r, column=4).fill = INPUT_FILL
    n_std = len(merged) + 1

    # Forecast with formulas
    f = wb.create_sheet("Forecast")
    cols = ["week_start", "fiscal_week", "dc_code", "function", "forecast_volume", "units_per_hour",
            "required_hours", "required_fte", "headcount", "gap_fte", "overtime_fte", "temps_fte"]
    header(f, cols)
    rng = lambda col: f"Standards!${col}$2:${col}${n_std}"  # noqa: E731
    for r, row in enumerate(fc.itertuples(index=False), 2):
        f.append([row.week_start, row.fiscal_week, row.dc_code, row.function, row.forecast_volume,
                  f"=SUMIFS({rng('C')},{rng('A')},C{r},{rng('B')},D{r})",
                  f"=E{r}/F{r}",
                  f"=G{r}/ProductiveHours",
                  f"=SUMIFS({rng('D')},{rng('A')},C{r},{rng('B')},D{r})",
                  f"=H{r}-I{r}",
                  f"=MIN(MAX(J{r},0),I{r}*OvertimeCap)",
                  f"=MAX(J{r}-I{r}*OvertimeCap,0)"])
        for c, fmt in zip("EFGHIJKL", ["#,##0", "0", "#,##0", "0.0", "0", "0.0", "0.0", "0.0"]):
            f[f"{c}{r}"].number_format = fmt
    n_fc = len(fc) + 1
    f.auto_filter.ref = f"A1:L{n_fc}"

    # Weekly network view
    w = wb.create_sheet("Weekly")
    dcs = sorted(fc.dc_code.unique())
    header(w, ["week_start", "required_fte", "headcount", "overtime_fte", "temps_fte"] + [f"{d}_required_fte" for d in dcs])
    weeks = sorted(fc.week_start.unique())
    frng = lambda col: f"Forecast!${col}$2:${col}${n_fc}"  # noqa: E731
    for r, wk in enumerate(weeks, 2):
        w.append([wk] + [f"=SUMIFS({frng(c)},{frng('A')},A{r})" for c in "HIKL"]
                 + [f"=SUMIFS({frng('H')},{frng('A')},A{r},{frng('C')},\"{d}\")" for d in dcs])
        for c in range(2, 6 + len(dcs)):
            w.cell(row=r, column=c).number_format = "0.0"
    w.conditional_formatting.add(f"E2:E{len(weeks)+1}", CellIsRule(operator="greaterThan", formula=["0"],
                                 fill=PatternFill("solid", fgColor="FBD5D5")))

    # Summary by DC
    s = wb.create_sheet("Summary", 0)
    s["A1"], s["A1"].font = "FY27 staffing plan by DC (synthetic data)", Font(bold=True, size=12)
    cols = ["dc_code", "headcount", "avg_required_fte", "peak_required_fte", "temp_fte_weeks", "overtime_fte_weeks"]
    for i, c in enumerate(cols, 1):
        cell = s.cell(row=3, column=i, value=c)
        cell.font, cell.fill = HEAD, HEAD_FILL
        s.column_dimensions[get_column_letter(i)].width = 20
    for r, dc in enumerate(sorted(fc.dc_code.unique()), 4):
        s.cell(row=r, column=1, value=dc)
        s.cell(row=r, column=2, value=f"=SUMIFS({rng('D')},{rng('A')},A{r})")
        s.cell(row=r, column=3, value=f"=SUMIFS({frng('H')},{frng('C')},A{r})/{len(weeks)}")
        wcol = get_column_letter(6 + dcs.index(dc))  # this DC's weekly required FTE on the Weekly sheet
        s.cell(row=r, column=4, value=f"=MAX(Weekly!{wcol}2:{wcol}{len(weeks)+1})")
        s.cell(row=r, column=5, value=f"=SUMIFS({frng('L')},{frng('C')},A{r})")
        s.cell(row=r, column=6, value=f"=SUMIFS({frng('K')},{frng('C')},A{r})")
        for c in "CDEF":
            s[f"{c}{r}"].number_format = "0.0"
    last = 3 + len(fc.dc_code.unique())
    t = last + 1
    s.cell(row=t, column=1, value="Network").font = Font(bold=True)
    s.cell(row=t, column=2, value=f"=SUM(B4:B{last})")
    s.cell(row=t, column=3, value=f"=SUM(C4:C{last})")
    s.cell(row=t, column=4, value=f"=MAX(Weekly!B2:B{len(weeks)+1})")
    s.cell(row=t, column=5, value=f"=SUM(E4:E{last})")
    s.cell(row=t, column=6, value=f"=SUM(F4:F{last})")
    for c in "CDEF":
        s[f"{c}{t}"].number_format = "0.0"
    s.cell(row=t + 2, column=1, value="Peak week temps needed")
    s.cell(row=t + 2, column=2, value=f"=MAX(Weekly!E2:E{len(weeks)+1})").number_format = "0.0"
    s.cell(row=t + 3, column=1, value="Change the yellow cells on Inputs or Standards; everything here recalculates.")

    wb.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
