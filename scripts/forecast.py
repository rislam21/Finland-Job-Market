"""
12-month forecast of job vacancies for the whole of Finland and every region.

Reads  data/vacancies_region_monthly.csv  (made by finland_vacancies.py)
Writes data/forecast.csv           - last 36 months of actuals + 12-month forecast with 80% interval
       data/forecast_backtest.csv  - backtest error of every model, per region and horizon
       data/forecast_models.csv    - overall backtest score per model (which model won)

Models (all on log scale, so seasonality is multiplicative):
  1. seasonal_naive  - next March = last March. The baseline every model must beat.
  2. holt_winters    - exponential smoothing with damped trend and monthly seasonality.
  3. global_ridge    - one machine-learning model trained on all 20 series at once
                       (lags + month of year), one model per forecast horizon.
  4. ensemble        - average of holt_winters and global_ridge.

Evaluation: rolling-origin backtest. Pretend it is an earlier month, forecast 12 months,
compare with what really happened. Repeat for many months between 2014 and 2025.
The model with the lowest average error (MAPE) is used for the final forecast.

Uncertainty: the 80% interval comes from the model's own backtest errors at each horizon
(10th and 90th percentile), so it is as wide as the model has actually been wrong.

Monitoring: every forecast is saved in data/forecast_history.csv (seeded once with the
backtest forecasts, marked source=backtest; real monthly forecasts are source=live).
data/forecast_accuracy.csv compares every past forecast with what really happened.

Only needs numpy, pandas, scipy and scikit-learn.
"""

from pathlib import Path
import warnings

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.linear_model import Ridge

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
H = 12                 # forecast horizon (months)
FIRST_ORIGIN = "2014-12-01"
ORIGIN_STEP = 3        # backtest origin every 3 months
MIN_TRAIN = 60         # months of history a model needs
warnings.filterwarnings("ignore")


# ------------------------------------------------------------------ data
def load_series():
    df = pd.read_csv(DATA / "vacancies_region_monthly.csv", parse_dates=["date"])
    df["RegionName"] = np.where(df["region_code"] == "SSS", "Whole country",
                                df["region"].str.split(" ", n=1).str[1])
    wide = df.pivot_table(index="date", columns="RegionName", values="vacancies").sort_index()
    wide = wide.asfreq("MS")
    wide = wide.clip(lower=1)                 # log needs positive values
    return np.log(wide)


# ------------------------------------------------------------------ models
def seasonal_naive(y, h=H):
    """y: 1-D array of log values. Repeats the last 12 months."""
    last = y[-12:]
    return np.array([last[i % 12] for i in range(h)])


def _hw_filter(params, y, m=12):
    a, b, g, phi = params
    level = y[:m].mean()
    trend = (y[m:2 * m].mean() - y[:m].mean()) / m
    season = list(y[:m] - level)
    sse = 0.0
    for t in range(m, len(y)):
        s = season[t - m]
        pred = level + phi * trend + s
        err = y[t] - pred
        sse += err * err
        new_level = a * (y[t] - s) + (1 - a) * (level + phi * trend)
        trend = b * (new_level - level) + (1 - b) * phi * trend
        season.append(g * (y[t] - new_level) + (1 - g) * s)
        level = new_level
    return sse, level, trend, season


def holt_winters(y, h=H, m=12):
    """Additive Holt-Winters on log values with a damped trend."""
    res = minimize(lambda p: _hw_filter(p, y, m)[0], x0=[0.5, 0.05, 0.2, 0.9],
                   bounds=[(0.01, 0.99), (0.0, 0.5), (0.0, 0.99), (0.8, 0.98)], method="L-BFGS-B")
    _, level, trend, season = _hw_filter(res.x, y, m)
    phi = res.x[3]
    out, damp = [], 0.0
    for i in range(1, h + 1):
        damp += phi ** i
        out.append(level + damp * trend + season[len(season) - m + (i - 1) % m])
    return np.array(out)


def _features(y, t):
    """Features known at the end of month t (index into y)."""
    lags = y[t - 11:t + 1][::-1] - y[t]            # last 12 months relative to now
    yoy = y[t] - y[t - 12]
    return np.concatenate([lags, [yoy]])


def fit_global_ridge(panel, end):
    """Train one Ridge model per horizon on all series, using data up to index `end`."""
    models = {}
    for h in range(1, H + 1):
        X, Y, M = [], [], []
        for col in panel.columns:
            y = panel[col].values[:end + 1]
            for t in range(24, len(y) - h):
                X.append(_features(y, t)); Y.append(y[t + h] - y[t])
                M.append((panel.index[t + h].month))
        X = np.array(X); M = np.eye(12)[np.array(M) - 1]
        models[h] = Ridge(alpha=1.0).fit(np.hstack([X, M]), np.array(Y))
    return models


def predict_global_ridge(models, y, last_date):
    t = len(y) - 1
    f = _features(y, t)
    out = []
    for h in range(1, H + 1):
        month = (last_date + pd.DateOffset(months=h)).month
        x = np.concatenate([f, np.eye(12)[month - 1]])
        out.append(y[t] + models[h].predict(x[None, :])[0])
    return np.array(out)


def forecast_all(panel, end):
    """Forecasts of every model for every series, using data up to index `end`."""
    ridge = fit_global_ridge(panel, end)
    last_date = panel.index[end]
    out = {}
    for col in panel.columns:
        y = panel[col].values[:end + 1]
        sn = seasonal_naive(y)
        hw = holt_winters(y)
        gr = predict_global_ridge(ridge, y, last_date)
        out[col] = {"seasonal_naive": sn, "holt_winters": hw, "global_ridge": gr,
                    "ensemble": (hw + gr) / 2}
    return out


# ------------------------------------------------------------------ backtest
def backtest(panel):
    rows = []
    dates = panel.index
    origins = [i for i, d in enumerate(dates)
               if d >= pd.Timestamp(FIRST_ORIGIN) and i + H < len(dates) and i >= MIN_TRAIN]
    origins = origins[::ORIGIN_STEP]
    for n, end in enumerate(origins):
        print(f"  backtest origin {dates[end]:%Y-%m} ({n + 1}/{len(origins)})")
        fc = forecast_all(panel, end)
        for col, models in fc.items():
            actual = panel[col].values[end + 1:end + 1 + H]
            for model, pred in models.items():
                for h in range(H):
                    rows.append({"origin": dates[end], "target": dates[end + 1 + h], "horizon": h + 1,
                                 "RegionName": col, "model": model,
                                 "actual": np.exp(actual[h]), "forecast": np.exp(pred[h])})
    bt = pd.DataFrame(rows)
    bt["ape"] = (bt["forecast"] - bt["actual"]).abs() / bt["actual"] * 100
    bt["log_ratio"] = np.log(bt["actual"] / bt["forecast"])
    return bt


# ------------------------------------------------------------------ main
def main():
    panel = load_series()
    print(f"Series: {panel.shape[1]}, months: {panel.shape[0]} "
          f"({panel.index[0]:%Y-%m} to {panel.index[-1]:%Y-%m})")

    print("Backtesting ...")
    bt = backtest(panel)
    scores = (bt.groupby("model")["ape"].mean().rename("MAPE").to_frame()
              .join(bt[bt["RegionName"] == "Whole country"].groupby("model")["ape"].mean()
                    .rename("MAPE_whole_country"))
              .sort_values("MAPE").round(2))
    best = scores.index[0]
    scores["selected"] = scores.index == best
    print(scores)
    scores.reset_index().to_csv(DATA / "forecast_models.csv", index=False)

    bt_out = (bt.groupby(["model", "RegionName", "horizon"])["ape"].mean().round(2)
              .rename("MAPE").reset_index())
    bt_out.to_csv(DATA / "forecast_backtest.csv", index=False)

    # 80% interval from the selected model's backtest errors per horizon
    q = (bt[bt["model"] == best].groupby("horizon")["log_ratio"]
         .quantile([0.1, 0.9]).unstack())

    print(f"Forecasting with {best} ...")
    end = len(panel) - 1
    fc = forecast_all(panel, end)
    future = pd.date_range(panel.index[-1] + pd.DateOffset(months=1), periods=H, freq="MS")
    rows = []
    for col in panel.columns:
        for d in panel.index[-36:]:
            rows.append({"RegionName": col, "date": d, "type": "Actual",
                         "vacancies": round(float(np.exp(panel.loc[d, col])))})
        pred = fc[col][best]
        for h, d in enumerate(future, start=1):
            f = np.exp(pred[h - 1])
            rows.append({"RegionName": col, "date": d, "type": "Forecast",
                         "forecast": round(float(f)),
                         "lower_80": round(float(f * np.exp(q.loc[h, 0.1]))),
                         "upper_80": round(float(f * np.exp(q.loc[h, 0.9])))})
    out = pd.DataFrame(rows)
    out["model"] = best
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    for c in ["vacancies", "forecast", "lower_80", "upper_80"]:
        out[c] = out[c].astype("Int64")
    out.to_csv(DATA / "forecast.csv", index=False)
    print("Done:", DATA / "forecast.csv")

    update_monitoring(bt, best, q, out, panel)


# ------------------------------------------------------------------ monitoring
def update_monitoring(bt, best, q, fc_out, panel):
    """Keep every forecast ever made and compare it with what really happened."""
    path = DATA / "forecast_history.csv"
    cols = ["origin", "RegionName", "date", "horizon", "forecast", "lower_80", "upper_80", "model", "source"]
    if path.exists():
        hist = pd.read_csv(path)
    else:                                    # first run: seed with the backtest forecasts
        b = bt[bt["model"] == best].copy()
        b["lower_80"] = b["forecast"] * np.exp(b["horizon"].map(q[0.1]))
        b["upper_80"] = b["forecast"] * np.exp(b["horizon"].map(q[0.9]))
        b["origin"] = b["origin"].dt.strftime("%Y-%m-%d")
        b["date"] = b["target"].dt.strftime("%Y-%m-%d")
        b["model"] = best
        b["source"] = "backtest"
        for c in ["forecast", "lower_80", "upper_80"]:
            b[c] = b[c].round()
        hist = b[cols]

    origin = panel.index[-1].strftime("%Y-%m-%d")
    live = fc_out[fc_out["type"] == "Forecast"].copy()
    live["origin"] = origin
    live["horizon"] = live.groupby("RegionName").cumcount() + 1
    live["source"] = "live"
    live = live[cols]
    hist = hist[~((hist["origin"] == origin) & (hist["source"] == "live"))]
    hist = pd.concat([hist, live], ignore_index=True).sort_values(["source", "origin", "RegionName", "date"])
    for c in ["forecast", "lower_80", "upper_80"]:
        hist[c] = pd.to_numeric(hist[c]).round().astype("Int64")
    hist.to_csv(path, index=False)

    actual = (np.exp(panel).round().stack().rename("actual").reset_index()
              .rename(columns={"level_1": "RegionName"}))
    actual.columns = ["date", "RegionName", "actual"]
    actual["date"] = actual["date"].dt.strftime("%Y-%m-%d")
    acc = hist.merge(actual, on=["RegionName", "date"], how="inner")
    acc["actual"] = acc["actual"].astype("Int64")
    acc["error_pct"] = ((acc["forecast"] - acc["actual"]) / acc["actual"] * 100).astype(float).round(1)
    acc["abs_error_pct"] = acc["error_pct"].abs()
    acc["inside_80"] = (acc["actual"] >= acc["lower_80"]) & (acc["actual"] <= acc["upper_80"])
    acc.to_csv(DATA / "forecast_accuracy.csv", index=False)

    n_live = (acc["source"] == "live").sum()
    print(f"Monitoring: {len(hist)} forecasts stored, {len(acc)} already comparable "
          f"({n_live} from live forecasts).")
    if n_live:
        lv = acc[acc["source"] == "live"]
        print(f"  live MAPE {lv['abs_error_pct'].mean():.1f}%, inside 80% range {lv['inside_80'].mean():.0%}")


if __name__ == "__main__":
    main()
