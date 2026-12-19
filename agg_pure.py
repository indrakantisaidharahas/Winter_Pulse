"""Pure-Python hourly -> daily (no pandas, so it runs in Lambda). Same rules as agg.py."""
import datetime

def daily_from_hourly(h):
    days = {}
    for i, t in enumerate(h["time"]):
        d = days.setdefault(t[:10], {"T": [], "W": [], "P": [], "fog": 0})
        hour = int(t[11:13])
        temp, rh, dew, wind, rain = (h[k][i] for k in ("temperature_2m", "relative_humidity_2m", "dew_point_2m",
                                                       "wind_speed_10m", "precipitation"))
        if None in (temp, rh, dew, wind, rain):
            continue
        d["T"].append(temp); d["W"].append(wind); d["P"].append(rain)
        if (hour >= 22 or hour <= 7) and rh >= 95 and temp - dew <= 1.5 and wind <= 8:
            d["fog"] += 1
    return [{"date": datetime.date.fromisoformat(k), "tmin": min(v["T"]), "tmax": max(v["T"]),
             "wind_max": max(v["W"]), "rain": sum(v["P"]), "fog_hours": v["fog"]}
            for k, v in sorted(days.items()) if v["T"]]
