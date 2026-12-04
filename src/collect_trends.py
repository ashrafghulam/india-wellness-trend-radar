"""Collect Google Trends interest for India.

Google Trends scores are relative (0-100) inside each request, so every batch
includes the same anchor term. Each batch is rescaled so the anchor matches
the first batch, which makes all keywords comparable.

Usage:
    python -m src.collect_trends
"""
import json
import random
import time
from datetime import datetime, timezone

import pandas as pd
from pytrends.request import TrendReq

from src.common import META_JSON, TRENDS_CSV, keyword_categories, load_config


def fetch_batch(py: TrendReq, terms: list, geo: str, timeframe: str, tries: int = 4) -> pd.DataFrame:
    for attempt in range(1, tries + 1):
        try:
            py.build_payload(terms, geo=geo, timeframe=timeframe)
            df = py.interest_over_time()
            if df.empty:
                raise RuntimeError("empty response")
            return df.drop(columns=["isPartial"], errors="ignore")
        except Exception as e:  # Google often answers 429 (too many requests)
            wait = 20 * attempt + random.uniform(0, 10)
            print(f"  {terms}: {e} - retry {attempt}/{tries} in {wait:.0f}s")
            time.sleep(wait)
    raise RuntimeError(f"Google Trends failed for {terms}")


def main() -> None:
    cfg = load_config()
    geo, timeframe, anchor = cfg["geo"], cfg["timeframe"], cfg["anchor"]
    cats = keyword_categories(cfg)
    keywords = list(cats)

    py = TrendReq(hl="en-US", tz=-330)  # India time zone offset in minutes
    frames, anchor_ref = [], None
    for i in range(0, len(keywords), 4):
        batch = keywords[i:i + 4]
        print(f"Fetching {batch} ...")
        df = fetch_batch(py, batch + [anchor], geo, timeframe)
        a = df[anchor].astype(float)
        if anchor_ref is None:
            anchor_ref = a
            scale = 1.0
        else:
            # rescale this batch so its anchor matches the first batch
            scale = anchor_ref.mean() / a.mean() if a.mean() > 0 else 1.0
        frames.append(df[batch].astype(float) * scale)
        time.sleep(random.uniform(8, 15))  # be polite to Google

    wide = pd.concat(frames, axis=1)
    long = (wide.reset_index()
            .melt(id_vars="date", var_name="keyword", value_name="interest"))
    long["category"] = long["keyword"].map(cats)
    long.to_csv(TRENDS_CSV, index=False)

    META_JSON.write_text(json.dumps({
        "source": "Google Trends (pytrends)",
        "geo": geo, "timeframe": timeframe, "anchor": anchor,
        "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "demo": False,
    }, indent=2))
    print(f"Saved {len(long):,} rows to {TRENDS_CSV}")


if __name__ == "__main__":
    main()
