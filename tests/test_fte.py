import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fte.forecast import seasonal_naive, wape, yoy_trend  # noqa: E402
from fte.staffing import Policy, plan  # noqa: E402


def test_seasonal_naive_repeats_last_year():
    history = np.arange(104, dtype=float)
    assert list(seasonal_naive(history, 3)) == [52.0, 53.0, 54.0]


def test_yoy_trend_scales_by_growth():
    history = np.concatenate([np.full(52, 100.0), np.full(52, 110.0)])
    # same week last year (110) times growth of the last 13 weeks over a year earlier (110 / 100)
    assert np.allclose(yoy_trend(history, 4), 121.0)


def test_wape_is_total_miss_over_total_actual():
    assert wape(np.array([100, 100]), np.array([90, 120])) == 0.15


def test_productive_hours():
    assert abs(Policy().productive_hours - 35.2) < 1e-9


def test_plan_splits_gap_into_overtime_then_temps():
    fc = pd.DataFrame({"dc_code": ["X", "X"], "function": ["Picking"] * 2, "forecast_volume": [35200, 52800]})
    std = pd.DataFrame({"dc_code": ["X"], "function": ["Picking"], "units_per_hour": [100.0]})
    hc = pd.DataFrame({"dc_code": ["X"], "function": ["Picking"], "headcount": [10]})
    p = plan(fc, std, hc)
    # 35,200 / 100 = 352 h = 10 FTE: no gap. 52,800 / 100 = 528 h = 15 FTE: 1 on overtime, 4 temps.
    assert p.loc[0, "gap_fte"] == 0 and p.loc[0, "temps_needed_fte"] == 0
    assert p.loc[1, "cover_with_overtime_fte"] == 1.0 and p.loc[1, "temps_needed_fte"] == 4.0


def test_generated_data_shape():
    v = pd.read_csv(ROOT / "data/weekly_volume.csv")
    assert len(v) == 6 * 3 * 52 * 3
    assert v.volume.min() > 0
    assert v.groupby(["dc_code", "function"]).size().eq(156).all()


def test_plan_output_covers_every_series_and_week():
    p = pd.read_csv(ROOT / "output/staffing_plan.csv")
    assert len(p) == 18 * 52
    assert (p.required_fte > 0).all()
