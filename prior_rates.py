"""python3 prior_rates.py
Base flag rates from the THREE EARLIER winters only (each scored against the other years),
so the 2025-26 winter is a genuine held-out test. Writes rates.json (old one kept as rates_same_winter.json)."""
import json, os, shutil
import pandas as pd
from locations import LOCATIONS
from score import load, window, score

WINTERS = [("2022-11-15", "2023-02-15"), ("2023-11-15", "2024-02-15"), ("2024-11-15", "2025-02-15")]
hist = load()
rows, days = [], 0
for a, b in WINTERS:
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    days += (b - a).days + 1
    for _, r in hist[(hist["date"] >= a) & (hist["date"] <= b)].iterrows():
        w = window(hist, r["location"], r["date"], exclude_year=r["year"])
        for kind, sev, why in score(w, r):
            rows.append({"location": r["location"], "type": kind})
    print("scored winter", a.date(), "to", b.date(), "| flags so far:", len(rows))
f = pd.DataFrame(rows, columns=["location", "type"])
f.to_csv("data/prior_flags.csv", index=False)
if os.path.exists("rates.json"):
    shutil.copy("rates.json", "rates_same_winter.json")
rates = {}
for kind, g in f.groupby("type"):
    c = g.groupby("location").size()
    rates[kind] = {n: float((c.get(n, 0) + 0.5) / (days + 1)) for n, _, _ in LOCATIONS}
rates.pop("fog", None)   # fog history is not usable, so fog regions use the agreement rule
json.dump(rates, open("rates.json", "w"), indent=1)
for kind, r in rates.items():
    top = sorted(r.items(), key=lambda kv: -kv[1])[:3]
    print(f"{kind:15s} mean rate {sum(r.values())/len(r):.3f} | highest: " + ", ".join(f"{n} {v:.2f}" for n, v in top))
