"""Anomaly scoring against each location's own normal for the same time of year."""
import numpy as np
import pandas as pd

WINDOW = 7            # days either side of the date, taken from every other year
MIN_SAMPLES = 40

def load(path="data/daily.csv"):
    df = pd.read_csv(path, parse_dates=["date"])
    df["doy"] = df["date"].dt.dayofyear
    df["year"] = df["date"].dt.year
    return df

def window(hist, loc, date, exclude_year=None):
    d = hist[hist["location"] == loc]
    gap = (d["doy"] - date.dayofyear).abs()
    d = d[np.minimum(gap, 365 - gap) <= WINDOW]
    return d[d["year"] != exclude_year] if exclude_year else d

def score(w, obs):
    """w: same-season history, obs: dict tmin, tmax, wind_max, rain, fog_hours. Returns a list of flags."""
    flags = []
    if len(w) < MIN_SAMPLES:
        return flags
    med = w["tmin"].median()
    mad = max(1.4826 * (w["tmin"] - med).abs().median(), 1.0)       # floor so calm places don't flag everything
    z = (obs["tmin"] - med) / mad
    if z <= -2.5 and obs["tmin"] <= med - 3:
        flags.append(("cold drop", min(1.0, abs(z) / 5), f"night low {obs['tmin']:.1f}°C vs usual {med:.1f}°C"))
    zmax = (obs["tmax"] - w["tmax"].median()) / max(1.4826 * (w["tmax"] - w["tmax"].median()).abs().median(), 1.0)
    if zmax >= 2.5 and obs["tmax"] >= w["tmax"].median() + 4:
        flags.append(("unusual warmth", min(1.0, zmax / 5), f"high {obs['tmax']:.1f}°C vs usual {w['tmax'].median():.1f}°C"))
    q = w["wind_max"].quantile(0.975)
    if obs["wind_max"] >= max(q, 25):
        flags.append(("strong wind", min(1.0, obs["wind_max"] / 60), f"gusty {obs['wind_max']:.0f} km/h vs usual max {w['wind_max'].median():.0f}"))
    q = w["rain"].quantile(0.95)
    if obs["rain"] >= max(q, 10):
        flags.append(("heavy rain", min(1.0, obs["rain"] / 60), f"{obs['rain']:.0f} mm vs 95th percentile {q:.0f} mm"))
    q = w["fog_hours"].quantile(0.95)
    if obs["fog_hours"] >= max(q, 6, w["fog_hours"].median() + 4):
        fsev = min(1.0, (obs["fog_hours"] - w["fog_hours"].median()) / 10)
        flags.append(("fog likelihood", fsev, f"{obs['fog_hours']:.0f} foggy-looking night hours vs usual {w['fog_hours'].median():.0f}"))
    return flags
