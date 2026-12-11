"""Generate three fiscal years of weekly DC volume, labor standards and headcount.

The network matches the other portfolio repos (six fictional DCs). All numbers
are synthetic and seeded.

    python generator/generate_data.py
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 1977
OUT = Path(__file__).resolve().parents[1] / "data"
FY_START = {2024: date(2023, 7, 2), 2025: date(2024, 6, 30), 2026: date(2025, 6, 29)}  # Sundays

DCS = {  # code: (name, size factor, yearly growth)
    "DC01": ("Riverton", 1.35, 0.03), "DC02": ("Maple Falls", 1.00, 0.05),
    "DC03": ("Copper Ridge", 0.85, 0.01), "DC04": ("Harbor Point", 1.15, -0.02),
    "DC05": ("Prairie Glen", 0.70, 0.12), "DC06": ("Sunmesa", 0.80, 0.04),
}
FUNCTIONS = {  # function: (volume unit, base weekly volume at size 1.0, base units per hour)
    "Receiving": ("cases received", 52_000, 210.0),
    "Picking": ("lines picked", 118_000, 105.0),
    "Loading": ("cases loaded", 61_000, 260.0),
}


def season(week: int) -> float:
    """Fiscal week 1 = early July. Spring peak lands around weeks 40-47."""
    return (1.0 + 0.26 * np.exp(-((week - 44) / 5.5) ** 2) + 0.07 * np.exp(-((week - 17) / 4) ** 2)
            - 0.10 * np.exp(-((week - 28) / 3) ** 2))


def holiday_factor(week_start: date) -> float:
    days = [week_start + timedelta(d) for d in range(7)]
    if any(d.month == 12 and d.day == 25 for d in days) or any(d.month == 1 and d.day == 1 for d in days):
        return 0.80
    if any(d.month == 11 and 22 <= d.day <= 28 and d.weekday() == 3 for d in days):  # Thanksgiving
        return 0.84
    if any(d.month == 7 and d.day == 4 for d in days):
        return 0.86
    return 1.0


def main() -> None:
    rng = np.random.default_rng(SEED)
    OUT.mkdir(exist_ok=True)
    rows = []
    for fy, start in FY_START.items():
        for wk in range(1, 53):
            ws = start + timedelta(weeks=wk - 1)
            t = (fy - 2024) + (wk - 1) / 52
            for dc, (name, size, growth) in DCS.items():
                for fn, (unit, base, _) in FUNCTIONS.items():
                    v = base * size * season(wk) * holiday_factor(ws) * (1 + growth) ** t
                    v *= rng.lognormal(0, 0.045)
                    rows.append({"week_start": ws.isoformat(), "fiscal_year": fy, "fiscal_week": wk,
                                 "dc_code": dc, "function": fn, "volume_unit": unit, "volume": int(round(v))})
    volume = pd.DataFrame(rows)

    standards = []
    for dc, (name, size, growth) in DCS.items():
        skill = rng.uniform(0.9, 1.1)
        for fn, (unit, base, uph) in FUNCTIONS.items():
            standards.append({"dc_code": dc, "function": fn, "units_per_hour": round(uph * skill * rng.uniform(0.95, 1.05), 1)})
    standards = pd.DataFrame(standards)

    # Current headcount: staffed for an average FY26 week, so peak weeks will run short
    fy26 = volume[volume.fiscal_year == 2026].groupby(["dc_code", "function"]).volume.mean().reset_index()
    hc = fy26.merge(standards)
    hc["headcount"] = np.round(hc.volume / hc.units_per_hour / (40 * 0.88) * rng.uniform(0.97, 1.06, len(hc))).astype(int)
    headcount = hc[["dc_code", "function", "headcount"]]

    dcs = pd.DataFrame([{"dc_code": k, "dc_name": f"{k} {v[0]}"} for k, v in DCS.items()])
    volume.to_csv(OUT / "weekly_volume.csv", index=False)
    standards.to_csv(OUT / "labor_standards.csv", index=False)
    headcount.to_csv(OUT / "current_headcount.csv", index=False)
    dcs.to_csv(OUT / "dcs.csv", index=False)
    print(f"{len(volume):,} weekly volume rows, {len(standards)} standards, headcount {headcount.headcount.sum():,}")


if __name__ == "__main__":
    main()
