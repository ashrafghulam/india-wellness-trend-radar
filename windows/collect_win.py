"""Collect Google Trends + Google News for India using ONLY the Python standard
library (for PCs where security policy blocks pandas and other compiled packages).

    python windows\\collect_win.py

Writes data\\trends.csv, data\\news.csv, data\\meta.json.
"""
import csv
import http.cookiejar
import json
import random
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
CFG = json.loads((ROOT / "windows" / "config.json").read_text(encoding="utf-8"))
LOG = open(DATA / "collect_log.txt", "w", encoding="utf-8")


def log(*a):
    msg = " ".join(str(x) for x in a)
    print(msg)
    LOG.write(msg + "\n")
    LOG.flush()


UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")
jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
opener.addheaders = [("User-Agent", UA), ("Accept-Language", "en-US,en;q=0.9")]


def get(url: str, timeout: int = 30) -> str:
    with opener.open(url, timeout=timeout) as r:
        return r.read().decode("utf-8")


def gt_json(text: str):
    # Google Trends prefixes its JSON with junk like )]}'
    return json.loads(text[text.index("{"):])


def trends_batch(terms: list, geo: str, timeframe: str) -> dict:
    """Return {date: {term: value}} for up to 5 terms."""
    req = {"comparisonItem": [{"keyword": t, "geo": geo, "time": timeframe} for t in terms],
           "category": 0, "property": ""}
    url = ("https://trends.google.com/trends/api/explore?hl=en-US&tz=-330&req="
           + urllib.parse.quote(json.dumps(req)))
    widgets = gt_json(get(url))["widgets"]
    w = next(x for x in widgets if x["id"] == "TIMESERIES")
    url2 = ("https://trends.google.com/trends/api/widgetdata/multiline?hl=en-US&tz=-330"
            "&req=" + urllib.parse.quote(json.dumps(w["request"]))
            + "&token=" + w["token"])
    data = gt_json(get(url2))["default"]["timelineData"]
    out = {}
    for p in data:
        if p.get("isPartial"):
            continue
        d = datetime.fromtimestamp(int(p["time"]), tz=timezone.utc).strftime("%Y-%m-%d")
        out[d] = {t: float(v) for t, v in zip(terms, p["value"])}
    return out


def with_retry(fn, *args, tries=5):
    for i in range(1, tries + 1):
        try:
            return fn(*args)
        except Exception as e:
            wait = 30 * i + random.uniform(0, 15)
            log(f"  attempt {i}/{tries} failed: {e}. Waiting {wait:.0f}s")
            time.sleep(wait)
    raise RuntimeError("Google Trends kept failing; try again later")


def collect_trends():
    geo, tf, anchor = CFG["geo"], CFG["timeframe"], CFG["anchor"]
    cats = {kw: c for c, kws in CFG["categories"].items() for kw in kws}
    kws = list(cats)
    get("https://trends.google.com/?geo=IN")  # sets the cookie Google expects
    rows, ref_mean = [], None
    for i in range(0, len(kws), 4):
        batch = kws[i:i + 4]
        log("Trends:", batch)
        res = with_retry(trends_batch, batch + [anchor], geo, tf)
        a = [v[anchor] for v in res.values()]
        m = sum(a) / len(a) if a else 0
        if ref_mean is None:
            ref_mean, scale = m, 1.0
        else:
            scale = ref_mean / m if m > 0 else 1.0
        for d, vals in sorted(res.items()):
            for t in batch:
                rows.append([d, t, cats[t], round(vals[t] * scale, 2)])
        time.sleep(random.uniform(10, 18))
    with open(DATA / "trends.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "keyword", "category", "interest"])
        w.writerows(rows)
    log(f"Saved {len(rows)} trend rows")


def collect_news():
    n = CFG["news_per_keyword"]
    rows = []
    for c, kws in CFG["categories"].items():
        for kw in kws:
            q = urllib.parse.quote(f'"{kw}" india')
            url = f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en"
            try:
                root = ET.fromstring(get(url))
                items = root.findall("./channel/item")[:n]
                for it in items:
                    title = it.findtext("title", "")
                    src = it.findtext("source", "")
                    if src and title.endswith(" - " + src):
                        title = title[: -len(src) - 3]
                    rows.append([kw, title, src, it.findtext("pubDate", ""), it.findtext("link", "")])
                log(f"News {kw}: {len(items)}")
            except Exception as e:
                log(f"News {kw} failed: {e}")
            time.sleep(1)
    with open(DATA / "news.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["keyword", "title", "source", "published", "link"])
        w.writerows(rows)
    log(f"Saved {len(rows)} headlines")


if __name__ == "__main__":
    log("Started", datetime.now().isoformat(timespec="seconds"))
    collect_news()
    collect_trends()
    (DATA / "meta.json").write_text(json.dumps({
        "source": "Google Trends + Google News RSS",
        "geo": CFG["geo"], "timeframe": CFG["timeframe"], "anchor": CFG["anchor"],
        "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "demo": False}, indent=2))
    log("COLLECT DONE")
    sys.exit(0)
