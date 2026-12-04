"""Build data/trends.csv from Google Trends CSV downloads.

Use this when automatic collection is blocked: in Google Trends, compare up to
4 topics plus the same anchor term (here "protein powder"), click
"Download interest over time CSV", and save the files as data/b1.csv, b2.csv ...

    python -m src.import_csv
"""
import json
from datetime import date, datetime, timezone

import pandas as pd

from src.common import DATA, META_JSON, TRENDS_CSV, keyword_categories, load_config

ANCHOR = "protein powder"


def main() -> None:
    cfg = load_config()
    cats = keyword_categories(cfg)
    files = sorted(DATA.glob("b[0-9]*.csv"))
    frames, ref = [], None
    for f in files:
        df = pd.read_csv(f, parse_dates=["Time"]).set_index("Time")
        df = df.replace("<1", 0.5).astype(float)
        if ANCHOR not in df.columns:
            print(f"skip {f.name}: no anchor term")
            continue
        a = df[ANCHOR]
        if ref is None:
            ref, scale = a, 1.0
        else:
            scale = ref.mean() / a.mean()
        print(f"{f.name}: {list(df.columns)}  scale={scale:.3f}")
        frames.append(df.drop(columns=[ANCHOR]) * scale)
        if ANCHOR not in [c for fr in frames for c in fr.columns]:
            frames.append((a * scale).to_frame(ANCHOR))
    wide = pd.concat(frames, axis=1)
    wide = wide.loc[:, ~wide.columns.duplicated()]
    # drop the current, still-incomplete month
    today = date.today()
    wide = wide[~((wide.index.year == today.year) & (wide.index.month == today.month))]
    long = wide.reset_index().rename(columns={"Time": "date"}).melt(
        id_vars="date", var_name="keyword", value_name="interest")
    long["category"] = long["keyword"].map(cats)
    long = long.dropna(subset=["category"])
    long.to_csv(TRENDS_CSV, index=False)
    META_JSON.write_text(json.dumps({
        "source": "Google Trends (monthly, India, past 5 years)",
        "geo": cfg["geo"], "timeframe": "past 5 years, monthly", "anchor": ANCHOR,
        "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "demo": False}, indent=2))
    print(f"Saved {long['keyword'].nunique()} topics, {len(long)} rows, "
          f"{long['date'].min():%Y-%m} to {long['date'].max():%Y-%m}")


if __name__ == "__main__":
    main()
