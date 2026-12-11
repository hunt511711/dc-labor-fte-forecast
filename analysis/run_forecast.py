"""Backtest, forecast all 52 weeks of FY27, and build the staffing plan.

    python analysis/run_forecast.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fte.forecast import forecast_all  # noqa: E402
from fte.staffing import Policy, plan  # noqa: E402

DATA, OUT, DOCS = ROOT / "data", ROOT / "output", ROOT / "docs"


def main() -> None:
    OUT.mkdir(exist_ok=True)
    volume = pd.read_csv(DATA / "weekly_volume.csv")
    standards = pd.read_csv(DATA / "labor_standards.csv")
    headcount = pd.read_csv(DATA / "current_headcount.csv")

    scores, fc = forecast_all(volume)
    scores.round(4).to_csv(OUT / "backtest_scores.csv", index=False)
    fc.to_csv(OUT / "forecast_fy27.csv", index=False)

    p = plan(fc, standards, headcount, Policy())
    p.to_csv(OUT / "staffing_plan.csv", index=False)

    wcols = [c for c in scores.columns if c.startswith("wape_")]
    overall = scores[wcols].mean().rename(lambda c: c.replace("wape_", ""))
    chosen = scores.chosen_method.value_counts()
    best_wape = scores.apply(lambda r: r[f"wape_{r.chosen_method}"], axis=1).mean()

    weekly = p.groupby("week_start")[["required_fte", "headcount", "temps_needed_fte", "cover_with_overtime_fte"]].sum()
    peak = weekly.required_fte.idxmax()
    dc = p.groupby(["dc_code", "week_start"])[["required_fte", "headcount", "temps_needed_fte"]].sum().reset_index()
    dc_sum = dc.groupby("dc_code").agg(current_headcount=("headcount", "first"), avg_required=("required_fte", "mean"),
                                        peak_required=("required_fte", "max"), peak_week=("required_fte", lambda x: dc.loc[x.idxmax(), "week_start"]),
                                        peak_temps=("temps_needed_fte", "max"),
                                        temp_fte_weeks=("temps_needed_fte", "sum")).round(1)

    md = [
        "# Forecast and staffing results (synthetic data)", "",
        "## Backtest: last 26 weeks of FY26 held out", "",
        "Average WAPE across the 18 DC and function series (lower is better):", "",
        "| Method | Avg WAPE | Series where it won |", "|---|---:|---:|",
        *[f"| {m} | {overall[m]:.1%} | {int(chosen.get(m, 0))} |" for m in overall.index],
        f"| **Best method per series** | **{best_wape:.1%}** | 18 |", "",
        "## FY27: network", "",
        f"- Current headcount: **{int(weekly.headcount.iloc[0])}** direct associates.",
        f"- Average weekly need: **{weekly.required_fte.mean():.0f} FTE**; peak **{weekly.required_fte.max():.0f} FTE** in the week of {peak}.",
        f"- Overtime covers up to 10% of straight time. Beyond that the plan needs **{weekly.temps_needed_fte.max():.0f} temporary FTE** at the peak week "
        f"and **{weekly.temps_needed_fte.sum():.0f} temp FTE-weeks** across the year.", "",
        "## By DC", "", dc_sum.to_markdown(), "",
    ]
    (DOCS / "results.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
