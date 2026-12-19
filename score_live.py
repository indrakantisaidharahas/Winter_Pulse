"""Pure-Python scoring from baselines.json (no pandas, so it runs in Lambda). Mirrors score.py."""
def flags(b, o):
    out = []
    z = (o["tmin"] - b["tmin_med"]) / b["tmin_mad"]
    if z <= -2.5 and o["tmin"] <= b["tmin_med"] - 3:
        out.append(("cold drop", min(1.0, abs(z) / 5), f"night low {o['tmin']:.1f}°C vs usual {b['tmin_med']:.1f}°C"))
    z = (o["tmax"] - b["tmax_med"]) / b["tmax_mad"]
    if z >= 2.5 and o["tmax"] >= b["tmax_med"] + 4:
        out.append(("unusual warmth", min(1.0, z / 5), f"high {o['tmax']:.1f}°C vs usual {b['tmax_med']:.1f}°C"))
    if o["wind_max"] >= max(b["wind_q"], 25):
        out.append(("strong wind", min(1.0, o["wind_max"] / 60), f"gusty {o['wind_max']:.0f} km/h vs usual max {b['wind_med']:.0f}"))
    if o["rain"] >= max(b["rain_q"], 10):
        out.append(("heavy rain", min(1.0, o["rain"] / 60), f"{o['rain']:.0f} mm vs 95th percentile {b['rain_q']:.0f} mm"))
    if "vis_q" in b and o.get("vis_hours") is not None:
        if o["vis_hours"] >= max(b["vis_q"], 3) or o["dense_hours"] >= 2:
            out.append(("fog", min(1.0, (o["vis_hours"] + 2 * o["dense_hours"]) / 12),
                        f"{o['vis_hours']:.0f} morning hours under 1 km visibility (lowest {o['vis_min']:.0f} m) vs usual {b['vis_med']:.0f}"))
    return out

def merge_spells(rows):
    """rows: dicts with location, type, date (ISO str), severity, why. Consecutive days become one event."""
    import datetime
    rows = sorted(rows, key=lambda r: (r["location"], r["type"], r["date"]))
    events = []
    for r in rows:
        day = datetime.date.fromisoformat(r["date"])
        last = events[-1] if events else None
        if (last and last["location"] == r["location"] and last["type"] == r["type"]
                and (day - datetime.date.fromisoformat(last["end"])).days == 1):
            last["end"] = r["date"]
            if r["severity"] > last["severity"]:
                last["severity"], last["why"] = r["severity"], r["why"]
        else:
            events.append({"location": r["location"], "type": r["type"], "start": r["date"], "end": r["date"],
                           "severity": r["severity"], "why": r["why"]})
    return sorted(events, key=lambda e: -e["severity"])
