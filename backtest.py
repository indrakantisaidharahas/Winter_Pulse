"""python3 backtest.py 2025-11-15 2026-02-15
Scores every location-day in the range, using only OTHER years as the baseline."""
import sys
import pandas as pd
from score import load, window, score

start, end = pd.Timestamp(sys.argv[1]), pd.Timestamp(sys.argv[2])
hist = load()
rows, total = [], 0
for _, r in hist[(hist["date"] >= start) & (hist["date"] <= end)].iterrows():
    total += 1
    w = window(hist, r["location"], r["date"], exclude_year=r["year"])
    for kind, sev, why in score(w, r):
        rows.append({"date": r["date"].date(), "location": r["location"], "type": kind, "severity": round(sev, 2), "why": why})
out = pd.DataFrame(rows)
out.to_csv("data/backtest_flags.csv", index=False)
print(f"{total} location-days scored, {len(out)} flags, {out[['date','location']].drop_duplicates().shape[0] / total:.1%} of location-days flagged")
print("\nFlags by type:\n", out["type"].value_counts().to_string())
print("\nStrongest 15:\n", out.sort_values("severity", ascending=False).head(15).to_string(index=False))
print("\nFlags per location (top 10):\n", out["location"].value_counts().head(10).to_string())
