"""Three explainable weekly forecasting methods and a backtest to choose between them."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

SEASON = 52


def seasonal_naive(history: np.ndarray, horizon: int) -> np.ndarray:
    """Same week last year."""
    return np.array([history[len(history) - SEASON + (h % SEASON)] for h in range(horizon)])


def yoy_trend(history: np.ndarray, horizon: int, window: int = 13) -> np.ndarray:
    """Same week last year, scaled by the growth of the last `window` weeks over the same weeks a year earlier."""
    recent = history[-window:].sum()
    prior = history[-window - SEASON:-SEASON].sum()
    return seasonal_naive(history, horizon) * (recent / prior)


def holt_winters(history: np.ndarray, horizon: int) -> np.ndarray:
    """Additive trend, multiplicative 52-week seasonality, damped."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = ExponentialSmoothing(history, trend="add", damped_trend=True, seasonal="mul",
                                     seasonal_periods=SEASON, initialization_method="estimated").fit()
    return model.forecast(horizon)


METHODS = {"Seasonal naive": seasonal_naive, "YoY trend": yoy_trend, "Holt-Winters": holt_winters}


def wape(actual: np.ndarray, forecast: np.ndarray) -> float:
    """Weighted absolute percentage error: total miss as a share of total volume."""
    return float(np.abs(actual - forecast).sum() / actual.sum())


def backtest(series: pd.Series, holdout: int = 26) -> dict[str, float]:
    train, test = series.to_numpy()[:-holdout], series.to_numpy()[-holdout:]
    return {name: wape(test, fn(train, holdout)) for name, fn in METHODS.items()}


def forecast_all(volume: pd.DataFrame, horizon: int = 52, holdout: int = 26) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Backtest every DC/function series, then forecast each with its best method."""
    scores, forecasts = [], []
    for (dc, fn), g in volume.sort_values("week_start").groupby(["dc_code", "function"]):
        s = g.set_index("week_start").volume
        bt = backtest(s, holdout)
        best = min(bt, key=bt.get)
        scores.append({"dc_code": dc, "function": fn, **{f"wape_{k}": v for k, v in bt.items()}, "chosen_method": best})
        fc = METHODS[best](s.to_numpy(), horizon)
        last = pd.Timestamp(s.index[-1])
        for h in range(horizon):
            forecasts.append({"week_start": (last + pd.Timedelta(weeks=h + 1)).date().isoformat(),
                              "fiscal_year": 2027, "fiscal_week": h + 1, "dc_code": dc, "function": fn,
                              "forecast_volume": int(round(fc[h])), "method": best})
    return pd.DataFrame(scores), pd.DataFrame(forecasts)
