"""python3 make_baselines.py   ->  baselines.json  (normal values for every location and day of year)"""
import json
import numpy as np
from score import load, WINDOW

hist = load()
out = {}
for loc, d in hist.groupby("location"):
    doy = d["doy"].to_numpy()
    out[loc] = {}
    for day in range(1, 367):
        gap = np.abs(doy - day)
        w = d[np.minimum(gap, 365 - gap) <= WINDOW]
        if len(w) < 40:
            continue
        mad = lambda s: max(1.4826 * float((s - s.median()).abs().median()), 1.0)
        out[loc][str(day)] = {
            "tmin_med": float(w["tmin"].median()), "tmin_mad": mad(w["tmin"]),
            "tmax_med": float(w["tmax"].median()), "tmax_mad": mad(w["tmax"]),
            "wind_q": float(w["wind_max"].quantile(0.975)), "wind_med": float(w["wind_max"].median()),
            "rain_q": float(w["rain"].quantile(0.95)),
            "fog_q": float(w["fog_hours"].quantile(0.95)), "fog_med": float(w["fog_hours"].median())}
        vh = w["vis_hours"].dropna()
        if len(vh) >= 30:
            out[loc][str(day)]["vis_q"] = float(vh.quantile(0.95))
            out[loc][str(day)]["vis_med"] = float(vh.median())
json.dump(out, open("baselines.json", "w"), separators=(",", ":"))
print("locations:", len(out), "| days per location:", len(next(iter(out.values()))))
