# India Wellness Trend Radar

**An AI tool that spots growing consumer demand in India's health supplement and skincare market, and turns it into product ideas a business can act on.**

🔗 **Live dashboard:** [india-wellness-radar.streamlit.app](https://india-wellness-radar.streamlit.app) &nbsp;·&nbsp; 📄 **Report:** [PDF](reports/India_Wellness_Opportunity_Report.pdf)

![Dashboard](docs/dashboard.png)

## The business question

A company that develops supplements, functional drinks and skincare needs to know **what Indian consumers will want next**, before competitors do. Market research reports are expensive and slow. Online search behaviour is free, public and updated every day.

This tool answers three questions:

1. **What is growing?** Which wellness topics are Indians searching for more than a year ago?
2. **Why?** What does recent Indian news say about each topic?
3. **So what?** What product could the company build, for whom, how would it sell it, and what should it check first?

## What I found (December 2026)

I tracked **19 topics** across supplements, skincare and functional food and drinks, using 5 years of Google search data for India.

| Rising topic | Growth vs a year ago | Suggested product idea |
|---|---|---|
| **Protein powder** | **+36%** | Budget-friendly, plant-based protein powder |
| **Electrolyte drinks** | **+33%** | Natural, low-sugar electrolyte drink for exercise and hot weather |
| **Sunscreen** | **+29%** | Mineral-based sunscreen for all skin types |
| **Ceramide** (skincare) | **+24%** | Ceramide moisturizing cream for dry skin |
| **Collagen** | **+16%** | Collagen powder for skin and joint health |

**Cooling down:** ashwagandha (-16%), probiotics (-20%), apple cider vinegar (-21%), millets (-26%) and moringa (-31%).

**Takeaway:** demand is moving towards **fitness nutrition** (protein, hydration) and **science-led skincare** (sunscreen, ceramide, collagen), while several traditional "superfood" topics are past their peak.

📄 **Full report for management:** [India Wellness Opportunity Report (PDF)](reports/India_Wellness_Opportunity_Report.pdf)

![Trend chart](docs/trend_chart.png)

## How it works

```
 Google Trends (India, 5 years)  ─┐
                                  ├─► Growth analysis ─► AI product ideas ─► Human review ─► Dashboard + PDF report
 Google News (Indian headlines)  ─┘
```

1. **Collect:** monthly search interest for each topic in India, plus recent Indian news headlines.
2. **Measure:** compare the last 3 months with the same 3 months a year ago, so seasonal products like sunscreen are compared fairly. Topics are labelled **Rising**, **Stable** or **Cooling**, and ranked with an opportunity score that balances growth and market size.
3. **Suggest:** a local AI model (Qwen 2.5 via Ollama, running privately on my own computer) reads the numbers and headlines and proposes a product, target customer, go-to-market idea and key risk.
4. **Review:** I check every AI suggestion before it goes into the report. In this run I corrected two:
   - the AI described a target customer by skin tone, which I removed as biased;
   - the AI used the name "ORS" for an electrolyte drink, which India's food regulator (FSSAI) has allowed only for WHO-formula products since October 2025.
5. **Share:** results appear in an interactive dashboard and a short PDF report.

## Honest limits

- Search interest shows **attention, not sales**. It is a signal for where to look, not proof of market size.
- Google Trends gives **relative** numbers (0-100), not search counts.
- AI suggestions are a **starting point** for the team's own research, which is why every idea is reviewed.

---

## For technical readers

**Stack:** Python, pandas, Google Trends, Google News RSS, Ollama (Qwen 2.5), Streamlit, Plotly, ReportLab, GitHub Actions.

### Run it

```bash
pip install -r requirements.txt
python run.py --import        # build trends from Google Trends CSV exports in data/b1.csv ...
python run.py                 # or collect automatically (Google may rate-limit this)
python run.py --demo          # fake data, for testing only
streamlit run app.py          # open the dashboard
```

AI backend (`config.yaml`, `llm.backend`): `ollama` (free, local), `gemini` (free tier, needs `GEMINI_API_KEY`) or `none`. If no AI can be reached, earlier AI results are kept.

**If Google blocks automatic collection:** in Google Trends (India, past 5 years), compare up to 4 topics plus `protein powder` as a common anchor, click *Download interest over time CSV*, save the files as `data/b1.csv`, `data/b2.csv`, and so on, then run `python run.py --import`. The anchor term lets all topics be compared on one scale.

### Method details
- **Growth:** last 3 months vs the same 3 months one year earlier.
- **Momentum:** slope of the 12-month rolling average over the last 6 months, which removes seasonal peaks.
- **Signal:** Rising (growth ≥ +15% and positive momentum), Cooling (≤ -15% and negative momentum), otherwise Stable.
- **Opportunity score:** combines growth, momentum and relative size, so a tiny niche doesn't top the list.

### Project structure
```
config.yaml              topics, region, AI settings
run.py                   runs the full pipeline
app.py                   Streamlit dashboard
src/import_csv.py        builds the dataset from Google Trends exports
src/collect_trends.py    automatic Google Trends collector (with retries)
src/collect_news.py      Google News RSS headlines per topic
src/analyze.py           growth, momentum, signal, opportunity score
src/insights.py          AI product ideas (Ollama / Gemini / none)
src/report.py            PDF report
windows/                 standard-library-only scripts for locked-down PCs
data/                    the December 2026 dataset and results
reports/                 the PDF report
```

## Author

**Ghulam Ashraf** · M.S. in Software Engineering and Management, National Kaohsiung Normal University, Taiwan  
[ghulamashraf.netlify.app](https://ghulamashraf.netlify.app) · ghulamashraf.jec@gmail.com
