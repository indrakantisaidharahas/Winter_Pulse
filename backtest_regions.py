"""python3 backtest_regions.py   (run backtest.py first)  How many place flags become regional events?"""
import pandas as pd
from locations import LOCATIONS
from quadtree import build_tree, regional_events
from score_live import merge_spells

f = pd.read_csv("data/backtest_flags.csv")
f["date"] = f["date"].astype(str)
rows = f.to_dict("records")
tree = build_tree([{"name": n, "lat": la, "lon": lo} for n, la, lo in LOCATIONS])
regions, left = regional_events(rows, tree)
local = merge_spells(left)
print(f"{len(rows)} place-day flags -> {len(regions)} regional events + {len(local)} single-place events")
print("\nBy type (regional):", pd.Series([e["type"] for e in regions]).value_counts().to_dict() if regions else {})
print("\nLargest regional events:")
for e in sorted(regions, key=lambda e: -(len(e["places"]) * 100 + len(e["start"]) * 0))[:12]:
    print(f'  {e["start"]}..{e["end"]}  {e["type"]:15s} {len(e["places"])} places: {", ".join(e["places"])}')
