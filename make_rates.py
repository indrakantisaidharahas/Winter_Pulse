"""python3 make_rates.py   (after backtest.py)  ->  rates.json
How often each place is flagged for each type in a normal winter, so the regional test knows what 'chance' means."""
import json
import pandas as pd
from locations import LOCATIONS

f = pd.read_csv("data/backtest_flags.csv")
days = (pd.Timestamp("2026-02-15") - pd.Timestamp("2025-11-15")).days + 1
rates = {}
for kind, g in f.groupby("type"):
    c = g.groupby("location").size()
    rates[kind] = {n: float((c.get(n, 0) + 0.5) / (days + 1)) for n, _, _ in LOCATIONS}
rates.pop("fog", None)   # fog history is not usable, so fog regions use the agreement rule
json.dump(rates, open("rates.json", "w"), indent=1)
for kind, r in rates.items():
    top = sorted(r.items(), key=lambda kv: -kv[1])[:3]
    print(f"{kind:15s} mean flag rate {sum(r.values())/len(r):.3f} | highest: " + ", ".join(f"{n} {v:.2f}" for n, v in top))
