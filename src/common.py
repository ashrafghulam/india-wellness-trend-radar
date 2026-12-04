"""Shared helpers: paths and config loading."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
DATA.mkdir(exist_ok=True)
REPORTS.mkdir(exist_ok=True)

TRENDS_CSV = DATA / "trends.csv"          # date, keyword, category, interest
NEWS_CSV = DATA / "news.csv"              # keyword, title, source, published, link
METRICS_CSV = DATA / "metrics.csv"        # one row per keyword
INSIGHTS_JSON = DATA / "insights.json"    # AI opportunities
META_JSON = DATA / "meta.json"            # when/how the data was made


def load_config() -> dict:
    with open(ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def keyword_categories(cfg: dict) -> dict:
    """Map keyword -> category."""
    return {kw: cat for cat, kws in cfg["categories"].items() for kw in kws}
