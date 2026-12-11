"""Charts for the README. Run after run_forecast.py."""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fte.forecast import holt_winters, seasonal_naive  # noqa: E402

BLUE, ORANGE, RED, INK, INK2, GRID, GRAY = "#257de0", "#f47230", "#ec4647", "#191919", "#666666", "#e6e6e6", "#9c9c9c"
IMG = ROOT / "images"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True})


def backtest_chart() -> None:
    v = pd.read_csv(ROOT / "data/weekly_volume.csv", parse_dates=["week_start"])
    s = v[(v.dc_code == "DC01") & (v.function == "Picking")].sort_values("week_start")
    train, test = s.iloc[:-26], s.iloc[-26:]
    hw = holt_winters(train.volume.to_numpy(), 26)
    sn = seasonal_naive(train.volume.to_numpy(), 26)
    recent = s.iloc[-78:]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot(recent.week_start, recent.volume / 1000, color=INK, lw=2, label="Actual lines picked")
    ax.plot(test.week_start, sn / 1000, color=GRAY, lw=2, ls="--", label="Same week last year")
    ax.plot(test.week_start, hw / 1000, color=BLUE, lw=2, label="Holt-Winters")
    ax.axvline(test.week_start.iloc[0], color=GRAY, lw=1)
    ax.text(test.week_start.iloc[0], ax.get_ylim()[1] * 0.98, "  held out", va="top", color=INK2)
    ax.set_ylabel("Thousand lines per week")
    ax.set_title("Holt-Winters tracks the spring peak more closely than last year's pattern", loc="left", color=INK)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3)
    fig.tight_layout()
    fig.savefig(IMG / "backtest_dc01_picking.png", dpi=150)
    plt.close(fig)


def staffing_chart() -> None:
    p = pd.read_csv(ROOT / "output/staffing_plan.csv", parse_dates=["week_start"])
    w = p.groupby("week_start")[["required_fte", "headcount"]].sum()
    ot = w.headcount * 1.10
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.fill_between(w.index, ot, w.required_fte, where=w.required_fte > ot, color=RED, alpha=0.25, lw=0,
                    label="Needs temporary staff")
    ax.plot(w.index, w.required_fte, color=BLUE, lw=2, label="Required FTE")
    ax.plot(w.index, w.headcount, color=INK, lw=2, label="Current headcount")
    ax.plot(w.index, ot, color=GRAY, lw=1.5, ls="--", label="Headcount plus 10% overtime")
    peak = w.required_fte.idxmax()
    ax.annotate(f"{w.required_fte.max():.0f} FTE needed\nweek of {peak:%b %d}", xy=(peak, w.required_fte.max()),
                xytext=(-140, -10), textcoords="offset points", color=INK2,
                arrowprops=dict(arrowstyle="-", color=GRAY))
    ax.set_ylabel("FTE")
    ax.set_title("FY27: overtime covers most weeks, but the spring peak needs temps", loc="left", color=INK)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=4)
    fig.tight_layout()
    fig.savefig(IMG / "fy27_fte_vs_headcount.png", dpi=150)
    plt.close(fig)


def accuracy_chart() -> None:
    s = pd.read_csv(ROOT / "output/backtest_scores.csv")
    m = s[[c for c in s.columns if c.startswith("wape_")]].mean().rename(lambda c: c.replace("wape_", ""))
    m = m.sort_values()
    fig, ax = plt.subplots(figsize=(7, 2.6))
    colors = [BLUE if i == 0 else GRAY for i in range(len(m))]
    ax.barh(m.index[::-1], m.values[::-1] * 100, color=colors[::-1], height=0.5)
    for y, val in enumerate(m.values[::-1]):
        ax.text(val * 100 + 0.1, y, f"{val:.1%}", va="center", color=INK)
    ax.set_xlabel("Average WAPE on 26 held-out weeks (lower is better)")
    ax.grid(axis="y", visible=False)
    ax.set_title("Holt-Winters is the most accurate on all 18 series", loc="left", color=INK)
    fig.tight_layout()
    fig.savefig(IMG / "backtest_accuracy.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    IMG.mkdir(exist_ok=True)
    backtest_chart(); staffing_chart(); accuracy_chart()
    print("charts written")
