"""Pure-Python hourly -> daily (no pandas, so it runs in Lambda)."""
import datetime

def daily_from_hourly(h):
    days, vis = {}, h.get("visibility")
    for i, t in enumerate(h["time"]):
        d = days.setdefault(t[:10], {"T": [], "W": [], "P": [], "fog": 0, "vh": 0, "dh": 0, "vmin": None, "vn": 0})
        hour = int(t[11:13])
        temp, rh, dew, wind, rain = (h[k][i] for k in ("temperature_2m", "relative_humidity_2m", "dew_point_2m",
                                                       "wind_speed_10m", "precipitation"))
        if None not in (temp, rh, dew, wind, rain):
            d["T"].append(temp); d["W"].append(wind); d["P"].append(rain)
            if (hour >= 22 or hour <= 7) and rh >= 95 and temp - dew <= 1.5 and wind <= 8:
                d["fog"] += 1
        v = vis[i] if vis else None
        if v is not None and hour <= 9:          # morning hours, same rule as fetch_visibility.py
            d["vn"] += 1; d["vh"] += v < 1000; d["dh"] += v < 200
            d["vmin"] = v if d["vmin"] is None else min(d["vmin"], v)
    out = []
    for k, v in sorted(days.items()):
        if not v["T"]:
            continue
        has = v["vn"] >= 6
        out.append({"date": datetime.date.fromisoformat(k), "tmin": min(v["T"]), "tmax": max(v["T"]),
                    "wind_max": max(v["W"]), "rain": sum(v["P"]), "fog_hours": v["fog"],
                    "vis_hours": v["vh"] if has else None, "dense_hours": v["dh"] if has else None,
                    "vis_min": v["vmin"] if has else None})
    return out
