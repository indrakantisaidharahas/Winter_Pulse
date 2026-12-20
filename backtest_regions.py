"""python3 backtest_regions.py   (after backtest.py and prior_rates.py)"""
import json
import pandas as pd
from locations import LOCATIONS
from quadtree import build_tree, regional_events
from score_live import merge_spells

f = pd.read_csv("data/backtest_flags.csv"); f["date"] = f["date"].astype(str)
rows = f.to_dict("records")
tree = build_tree([{"name": n, "lat": la, "lon": lo} for n, la, lo in LOCATIONS])
rates = json.load(open("rates.json"))
regions, left = regional_events(rows, tree, rates=rates, alpha=0.01)
local = merge_spells(left)
print(f"{len(rows)} place-day flags -> {len(regions)} regional events + {len(local)} single-place events")
print("regional by type:", pd.Series([e["type"] for e in regions]).value_counts().to_dict())
how = lambda e: (f'{e["observed"]} vs {e["expected"]} expected, p={e["p_value"]:.1g}' if e["p_value"] is not None else "agreement rule")
print("\nLargest regional events:")
for e in sorted(regions, key=lambda e: (-len(e["places"]), e["start"]))[:16]:
    print(f'  {e["start"]}..{e["end"]} {e["type"]:11s} {len(e["places"])} places [{how(e)}]: {", ".join(e["places"])}')
print("\nFog spells from the news (18-23 Dec and 27-31 Dec 2025, Delhi included):")
for e in regions:
    if e["type"] == "fog" and "Delhi" in e["places"] and ((e["start"] <= "2025-12-23" and e["end"] >= "2025-12-18") or (e["start"] <= "2025-12-31" and e["end"] >= "2025-12-27")):
        print(f'  {e["start"]}..{e["end"]}: {", ".join(e["places"])}')
