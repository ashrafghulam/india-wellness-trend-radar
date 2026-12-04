"""Collect recent Indian news headlines for each keyword (Google News RSS).

Usage:
    python -m src.collect_news
"""
import time
import urllib.parse

import feedparser
import pandas as pd

from src.common import NEWS_CSV, keyword_categories, load_config


def news_for(keyword: str, n: int) -> list:
    q = urllib.parse.quote(f'"{keyword}" india')
    url = f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"
    feed = feedparser.parse(url)
    rows = []
    for e in feed.entries[:n]:
        title = e.get("title", "")
        source = e.get("source", {}).get("title", "")
        if source and title.endswith(f" - {source}"):
            title = title[: -len(source) - 3]
        rows.append({
            "keyword": keyword,
            "title": title,
            "source": source,
            "published": e.get("published", ""),
            "link": e.get("link", ""),
        })
    return rows


def main() -> None:
    cfg = load_config()
    n = cfg["news"]["per_keyword"]
    rows = []
    for kw in keyword_categories(cfg):
        got = news_for(kw, n)
        print(f"{kw}: {len(got)} headlines")
        rows += got
        time.sleep(1)
    pd.DataFrame(rows).to_csv(NEWS_CSV, index=False)
    print(f"Saved {len(rows)} headlines to {NEWS_CSV}")


if __name__ == "__main__":
    main()
