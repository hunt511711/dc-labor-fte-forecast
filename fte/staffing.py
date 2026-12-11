"""Turn a volume forecast into hours, FTEs and a staffing gap."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Policy:
    hours_per_fte: float = 40.0
    absence_rate: float = 0.06       # unplanned absence
    pto_rate: float = 0.06           # planned time off
    overtime_cap: float = 0.10       # overtime hours as a share of straight-time hours

    @property
    def productive_hours(self) -> float:
        return self.hours_per_fte * (1 - self.absence_rate - self.pto_rate)


def plan(forecast: pd.DataFrame, standards: pd.DataFrame, headcount: pd.DataFrame, policy: Policy = Policy()) -> pd.DataFrame:
    df = forecast.merge(standards, on=["dc_code", "function"]).merge(headcount, on=["dc_code", "function"])
    df["required_hours"] = df.forecast_volume / df.units_per_hour
    df["required_fte"] = df.required_hours / policy.productive_hours
    df["gap_fte"] = df.required_fte - df.headcount
    ot_capacity_fte = df.headcount * policy.overtime_cap
    df["cover_with_overtime_fte"] = df.gap_fte.clip(lower=0).clip(upper=ot_capacity_fte)
    df["temps_needed_fte"] = (df.gap_fte - ot_capacity_fte).clip(lower=0)
    df["idle_fte"] = (-df.gap_fte).clip(lower=0)
    return df.round({"required_hours": 1, "required_fte": 2, "gap_fte": 2, "cover_with_overtime_fte": 2,
                     "temps_needed_fte": 2, "idle_fte": 2})
