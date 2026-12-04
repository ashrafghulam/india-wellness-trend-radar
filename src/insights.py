"""Use an LLM to turn the top rising topics into product opportunities.

The model only sees our own numbers and real headlines, and is told not to
invent facts. Backends: local Ollama (free), Google Gemini (free tier with an
API key), or "none" (simple template, no AI).

Usage:
    python -m src.insights
"""
import json
import os
import re

import pandas as pd
import requests

from src.common import INSIGHTS_JSON, METRICS_CSV, NEWS_CSV, load_config

PROMPT = """You are a market analyst for a Taiwanese company that develops and \
manufactures dietary supplements, functional drinks and skincare for other brands.

Topic: "{keyword}" (category: {category}) in India.
Google Trends data for India:
- Interest in the last 3 months vs the same period a year ago: {yoy}
- Momentum over the last 6 months: {momentum} per month
- Signal: {signal}

Recent Indian news headlines about this topic:
{headlines}

Using ONLY the information above plus general, well-known knowledge, return JSON with:
  "why_rising": one sentence on the likely reason for the trend,
  "product_idea": one concrete product the company could develop for India,
  "target_customer": who would buy it,
  "go_to_market": one sentence on how to reach them,
  "risk": one sentence on the main risk or what to check first.
Keep each value under 30 words. Do not invent statistics. Refer to Indian regulators \
(FSSAI for food, CDSCO for drugs and cosmetics), never the US FDA. Never target customers \
by skin tone, religion or caste. Return only JSON."""


def pct(x) -> str:
    return "n/a" if pd.isna(x) else f"{x:+.0%}"


def ask_ollama(prompt: str, cfg: dict) -> str:
    r = requests.post(f"{cfg['ollama_url']}/api/generate", json={
        "model": cfg["ollama_model"], "prompt": prompt,
        "format": "json", "stream": False, "options": {"temperature": 0.3},
    }, timeout=300)
    r.raise_for_status()
    return r.json()["response"]


def ask_gemini(prompt: str, cfg: dict) -> str:
    key = os.environ["GEMINI_API_KEY"]
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{cfg['gemini_model']}:generateContent?key={key}")
    r = requests.post(url, json={
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"},
    }, timeout=120)
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def template(row) -> dict:
    """No-AI fallback so the pipeline always runs."""
    return {
        "why_rising": f"Search interest in {row.keyword} changed {pct(row.yoy_growth)} year over year.",
        "product_idea": f"Explore a {row.keyword} product line for Indian consumers.",
        "target_customer": "To be defined with market research.",
        "go_to_market": "Test with an online marketplace launch.",
        "risk": "Check Indian regulations (FSSAI / CDSCO) and competition first.",
    }


def parse_json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0) if m else text)


def main() -> None:
    cfg = load_config()
    llm = cfg["llm"]
    backend = llm["backend"]
    top_n = cfg["analysis"]["top_n"]

    metrics = pd.read_csv(METRICS_CSV)
    news = pd.read_csv(NEWS_CSV) if NEWS_CSV.exists() else pd.DataFrame(columns=["keyword", "title"])
    top = metrics[metrics["signal"] == "Rising"].head(top_n)
    if len(top) < top_n:  # fill up with the best remaining scores
        top = pd.concat([top, metrics[~metrics.index.isin(top.index)].head(top_n - len(top))])

    # keep earlier real AI results if no AI can be reached now
    if INSIGHTS_JSON.exists() and backend != "none":
        old = json.loads(INSIGHTS_JSON.read_text())
        if old and all(i.get("generated_by", "none") != "none" for i in old):
            try:
                requests.get(llm["ollama_url"], timeout=3) if backend == "ollama" else None
            except Exception:
                print("AI not reachable; keeping the existing AI insights.")
                return

    out = []
    for row in top.itertuples():
        heads = news.loc[news["keyword"] == row.keyword, "title"].head(6).tolist()
        prompt = PROMPT.format(
            keyword=row.keyword, category=row.category, yoy=pct(row.yoy_growth),
            momentum=f"{row.momentum_per_month:+.1%}", signal=row.signal,
            headlines="\n".join(f"- {h}" for h in heads) or "- (no headlines collected)",
        )
        used = backend
        try:
            if backend == "ollama":
                idea = parse_json(ask_ollama(prompt, llm))
            elif backend == "gemini":
                idea = parse_json(ask_gemini(prompt, llm))
            else:
                idea, used = template(row), "none"
        except Exception as e:
            print(f"  LLM ({backend}) failed for {row.keyword}: {type(e).__name__}. "
                  f"Using template text from now on. Is Ollama running / is the API key set?")
            backend = "none"
            idea, used = template(row), "none"
        out.append({
            "keyword": row.keyword, "category": row.category,
            "yoy_growth": None if pd.isna(row.yoy_growth) else float(row.yoy_growth),
            "signal": row.signal, "headlines": heads, "generated_by": used, **idea,
        })
        print(f"{row.keyword}: {idea.get('product_idea', '')}")

    INSIGHTS_JSON.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"Saved {len(out)} opportunities to {INSIGHTS_JSON}")


if __name__ == "__main__":
    main()
