"""Create clearly labelled FAKE data so the dashboard can be tested offline.

Never present demo output as real findings. Run the real collectors instead:
    python run.py
"""
import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from src.common import META_JSON, NEWS_CSV, TRENDS_CSV, keyword_categories, load_config


def main() -> None:
    cfg = load_config()
    cats = keyword_categories(cfg)
    rng = np.random.default_rng(7)
    dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=260, freq="W-SUN")
    rows = []
    for kw, cat in cats.items():
        base = rng.uniform(10, 60)
        growth = rng.normal(0.004, 0.006)  # weekly drift
        season = rng.uniform(0, 6) * np.sin(np.arange(len(dates)) * 2 * np.pi / 52)
        noise = rng.normal(0, 3, len(dates))
        y = np.clip(base * np.exp(growth * np.arange(len(dates))) + season + noise, 0, None)
        rows += [{"date": d, "keyword": kw, "category": cat, "interest": round(v, 1)}
                 for d, v in zip(dates, y)]
    pd.DataFrame(rows).to_csv(TRENDS_CSV, index=False)

    pd.DataFrame([{"keyword": kw, "title": f"[DEMO] Example headline about {kw}",
                   "source": "Demo", "published": "", "link": ""} for kw in cats]).to_csv(NEWS_CSV, index=False)

    META_JSON.write_text(json.dumps({
        "source": "DEMO - synthetic data, not real",
        "geo": cfg["geo"], "timeframe": cfg["timeframe"],
        "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "demo": True,
    }, indent=2))
    print("Wrote DEMO data (fake numbers, for testing only).")


if __name__ == "__main__":
    main()
