"""Run the whole pipeline.

    python run.py            # real data: Google Trends + news -> analysis -> AI -> PDF
    python run.py --demo     # fake data, to test everything offline
    python run.py --skip-collect   # reuse data already in data/
    python run.py --import   # build trends from Google Trends CSV downloads (data/b1.csv ...)
"""
import sys

from src import analyze, import_csv, collect_news, collect_trends, demo_data, insights, report


def main() -> None:
    args = set(sys.argv[1:])
    if "--import" in args:
        import_csv.main()
    elif "--demo" in args:
        demo_data.main()
    elif "--skip-collect" not in args:
        collect_trends.main()
        collect_news.main()
    analyze.main()
    insights.main()
    report.main()
    print("\nDone. Open the dashboard with:  streamlit run app.py")


if __name__ == "__main__":
    main()
