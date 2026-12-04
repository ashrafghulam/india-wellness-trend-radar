"""Turn raw trend data into simple, explainable growth metrics.

For each keyword:
  recent      = average interest over the last 3 months (13 weeks)
  year_ago    = average over the same weeks one year earlier
  yoy_growth  = recent / year_ago - 1   (year-over-year change)
  momentum    = slope of the 12-month rolling average over the last 6 months, % per month
  signal      = Rising / Stable / Cooling

Usage:
    python -m src.analyze
"""
import numpy as np
import pandas as pd

from src.common import METRICS_CSV, TRENDS_CSV, load_config


def metrics_for(series: pd.Series, recent_w: int, base_w: int, monthly: bool = False) -> dict:
    s = series.sort_index().astype(float)
    recent = s.iloc[-recent_w:].mean()
    ya = s.iloc[-(recent_w + base_w):-base_w] if len(s) >= recent_w + base_w else s.iloc[:recent_w]
    year_ago = ya.mean()
    yoy = (recent / year_ago - 1) if year_ago > 0 else np.nan

    # momentum on the 12-month rolling average, so seasonal peaks don't mislead
    smooth = s.rolling(12 if monthly else 52, min_periods=6).mean().dropna()
    last = smooth.iloc[-6:] if monthly else smooth.iloc[-26:]   # last ~6 months
    x = np.arange(len(last))
    slope = np.polyfit(x, last.values, 1)[0] if last.std() > 0 else 0.0
    per_month = 1.0 if monthly else 4.33
    momentum = (slope * per_month) / last.mean() if last.mean() > 0 else 0.0

    if yoy >= 0.15 and momentum > 0:
        signal = "Rising"
    elif yoy <= -0.15 and momentum < 0:
        signal = "Cooling"
    else:
        signal = "Stable"
    return {
        "recent_interest": round(recent, 1),
        "year_ago_interest": round(year_ago, 1),
        "yoy_growth": round(yoy, 3) if pd.notna(yoy) else None,
        "momentum_per_month": round(momentum, 3),
        "peak_interest": round(s.max(), 1),
        "signal": signal,
    }


def main() -> pd.DataFrame:
    cfg = load_config()
    a = cfg["analysis"]
    df = pd.read_csv(TRENDS_CSV, parse_dates=["date"])
    rows = []
    step_days = df["date"].drop_duplicates().sort_values().diff().dt.days.median()
    monthly = step_days > 20
    recent, base = (3, 12) if monthly else (a["recent_weeks"], a["baseline_weeks"])
    for (kw, cat), g in df.groupby(["keyword", "category"]):
        m = metrics_for(g.set_index("date")["interest"], recent, base, monthly)
        rows.append({"keyword": kw, "category": cat, **m})
    out = pd.DataFrame(rows)
    # opportunity score: growth matters most, but tiny niches are discounted
    size = out["recent_interest"] / out["recent_interest"].max()
    out["opportunity_score"] = (
        out["yoy_growth"].fillna(0).clip(-1, 3) * 0.6
        + out["momentum_per_month"].clip(-0.5, 0.5) * 0.8
        + np.sqrt(size) * 0.4
    ).round(3)
    out = out.sort_values("opportunity_score", ascending=False)
    out.to_csv(METRICS_CSV, index=False)
    print(out[["keyword", "category", "yoy_growth", "signal", "opportunity_score"]].to_string(index=False))
    return out


if __name__ == "__main__":
    main()
