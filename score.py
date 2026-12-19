"""Anomaly scoring against each location's own normal for the same time of year."""
import os
import numpy as np
import pandas as pd

WINDOW = 7
MIN_SAMPLES = 40

def load(path="data/daily.csv"):
    df = pd.read_csv(path, parse_dates=["date"])
    if os.path.exists("data/vis_daily.csv"):
        df = df.merge(pd.read_csv("data/vis_daily.csv", parse_dates=["date"]), on=["location", "date"], how="left")
    else:
        for c in ("vis_hours", "dense_hours", "vis_min"):
            df[c] = np.nan
    df["doy"] = df["date"].dt.dayofyear
    df["year"] = df["date"].dt.year
    return df

def window(hist, loc, date, exclude_year=None):
    d = hist[hist["location"] == loc]
    gap = (d["doy"] - date.dayofyear).abs()
    d = d[np.minimum(gap, 365 - gap) <= WINDOW]
    return d[d["year"] != exclude_year] if exclude_year else d

def score(w, obs):
    flags = []
    if len(w) < MIN_SAMPLES:
        return flags
    med = w["tmin"].median()
    mad = max(1.4826 * (w["tmin"] - med).abs().median(), 1.0)
    z = (obs["tmin"] - med) / mad
    if z <= -2.5 and obs["tmin"] <= med - 3:
        flags.append(("cold drop", min(1.0, abs(z) / 5), f"night low {obs['tmin']:.1f}°C vs usual {med:.1f}°C"))
    tm = w["tmax"].median()
    zmax = (obs["tmax"] - tm) / max(1.4826 * (w["tmax"] - tm).abs().median(), 1.0)
    if zmax >= 2.5 and obs["tmax"] >= tm + 4:
        flags.append(("unusual warmth", min(1.0, zmax / 5), f"high {obs['tmax']:.1f}°C vs usual {tm:.1f}°C"))
    q = w["wind_max"].quantile(0.975)
    if obs["wind_max"] >= max(q, 25):
        flags.append(("strong wind", min(1.0, obs["wind_max"] / 60), f"gusty {obs['wind_max']:.0f} km/h vs usual max {w['wind_max'].median():.0f}"))
    q = w["rain"].quantile(0.95)
    if obs["rain"] >= max(q, 10):
        flags.append(("heavy rain", min(1.0, obs["rain"] / 60), f"{obs['rain']:.0f} mm vs 95th percentile {q:.0f} mm"))
    vh = w["vis_hours"].dropna()
    if len(vh) >= 30 and pd.notna(obs.get("vis_hours")):
        q = vh.quantile(0.95)
        if obs["vis_hours"] >= max(q, 3) or obs["dense_hours"] >= 2:
            sev = min(1.0, (obs["vis_hours"] + 2 * obs["dense_hours"]) / 12)
            flags.append(("fog", sev, f"{obs['vis_hours']:.0f} morning hours under 1 km visibility (lowest {obs['vis_min']:.0f} m) vs usual {vh.median():.0f}"))
    return flags
