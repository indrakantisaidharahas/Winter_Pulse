"""python3 iforest.py
Isolation Forest over the COMBINATION of weather variables, relative to each place's own normal.
Trained only on data before the test window; the baseline uses 2021 to 2024 only, so the test is fair."""
import numpy as np, pandas as pd
from sklearn.ensemble import IsolationForest

TEST_START, TEST_END = pd.Timestamp("2025-11-15"), pd.Timestamp("2026-02-15")
WINDOW = 7

from score import load
d = load(); d["fog_hours"] = d["vis_hours"].fillna(0)
d["doy"], d["year"] = d["date"].dt.dayofyear, d["date"].dt.year
mad = lambda s: max(1.4826 * (s - s.median()).abs().median(), 1.0)

# per place and day-of-year normals from 2021-2024 only
base = {}
for loc, g in d[d["year"] <= 2024].groupby("location"):
    doy = g["doy"].to_numpy()
    for day in range(1, 367):
        gap = np.abs(doy - day)
        w = g[np.minimum(gap, 365 - gap) <= WINDOW]
        base[(loc, day)] = (w["tmin"].median(), mad(w["tmin"]), w["tmax"].median(), mad(w["tmax"]),
                            w["wind_max"].median(), w["fog_hours"].median())
def features(r):
    b = base[(r["location"], r["doy"])]
    return [(r["tmin"] - b[0]) / b[1], (r["tmax"] - b[2]) / b[3], (r["wind_max"] - b[4]) / 10,
            np.log1p(r["rain"]), (r["fog_hours"] - b[5]) / 5]
X = np.array([features(r) for _, r in d.iterrows()])
cols = ["z_tmin", "z_tmax", "wind_dev", "log_rain", "fog_dev"]
train = (d["date"] < TEST_START).to_numpy()
test = ((d["date"] >= TEST_START) & (d["date"] <= TEST_END)).to_numpy()

model = IsolationForest(n_estimators=300, random_state=0).fit(X[train])
score = -model.score_samples(X)                      # higher = more unusual
cut = np.quantile(score[train], 0.95)                # flag the most unusual 5% of normal history
d["if_score"], d["if_flag"] = score, score >= cut

t = d[test].copy()
print(f"Isolation Forest, cut at the 95th percentile of training days")
print(f"test window: {len(t)} place-days, {int(t.if_flag.sum())} flagged ({t.if_flag.mean():.1%})")

rules = pd.read_csv("data/backtest_flags.csv", parse_dates=["date"])
rule_days = set(zip(rules["location"], rules["date"]))
t["rule_flag"] = [(l, dt) in rule_days for l, dt in zip(t["location"], t["date"])]
both = int((t.if_flag & t.rule_flag).sum())
print(f"rules flagged {int(t.rule_flag.sum())} | both {both} | only IF {int((t.if_flag & ~t.rule_flag).sum())} | only rules {int((~t.if_flag & t.rule_flag).sum())}")

print("\nWhat the model keys on (mean feature value on flagged days):")
print(pd.DataFrame(X[test][t.if_flag.to_numpy()], columns=cols).mean().round(2).to_string())

print("\nKnown events from the news (rank = position among all test place-days, 1 = most unusual):")
t["rank"] = t["if_score"].rank(ascending=False).astype(int)
checks = [("Delhi", "2025-12-15"), ("Delhi", "2025-12-29"), ("Delhi", "2025-12-30"), ("Lucknow", "2025-12-20"),
          ("Agra", "2025-12-20"), ("Chennai", "2025-12-02"), ("Delhi", "2026-01-10")]
for loc, day in checks:
    r = t[(t.location == loc) & (t.date == day)]
    if len(r):
        r = r.iloc[0]
        print(f"  {loc:8s} {day}  IF flag={bool(r.if_flag)!s:5s} rank {r['rank']:4d}/{len(t)}  rule flag={bool(r.rule_flag)}")

print("\nStrongest place-days the model flagged but the rules did not:")
extra = t[t.if_flag & ~t.rule_flag].sort_values("if_score", ascending=False).head(12)
print(extra[["date", "location", "tmin", "tmax", "wind_max", "rain", "fog_hours"]].to_string(index=False))
d[test][["date", "location", "if_score", "if_flag"]].to_csv("data/iforest_test.csv", index=False)