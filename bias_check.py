"""python3 bias_check.py
Compares Open-Meteo's archived past FORECASTS with the history (reanalysis) for the same days.
A place whose forecast runs consistently colder or warmer than its history will give false flags."""
import glob, json, os, time, urllib.parse, urllib.request
import statistics as st
from agg_pure import daily_from_hourly
from locations import LOCATIONS

START, END = "2025-11-15", "2026-02-15"
VARS = "temperature_2m,relative_humidity_2m,dew_point_2m,wind_speed_10m,precipitation"

def forecast_days(batch):
    q = urllib.parse.urlencode({"latitude": ",".join(str(l[1]) for l in batch), "longitude": ",".join(str(l[2]) for l in batch),
                                "start_date": START, "end_date": END, "hourly": VARS, "timezone": "Asia/Kolkata"})
    req = urllib.request.Request("https://historical-forecast-api.open-meteo.com/v1/forecast?" + q,
                                 headers={"User-Agent": "WinterPulse/0.1 (student project)"})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                data = json.load(r)
            return data if isinstance(data, list) else [data]
        except Exception as err:
            print("retry", err); time.sleep(15 * (i + 1))
    raise SystemExit("Open-Meteo did not answer. Try again in a few minutes.")

def archive_days(name):
    hourly = {}
    for path in sorted(glob.glob(f"data/raw/{name}_*.json")):
        h = json.load(open(path))
        for k, v in h.items():
            hourly.setdefault(k, []).extend(v)
    return {d["date"].isoformat(): d for d in daily_from_hourly(hourly)}

result = {}
for i in range(0, len(LOCATIONS), 10):
    batch = LOCATIONS[i:i + 10]
    for (name, _, _), data in zip(batch, forecast_days(batch)):
        fc = {d["date"].isoformat(): d for d in daily_from_hourly(data["hourly"])}
        ar = archive_days(name)
        days = [d for d in fc if d in ar and START <= d <= END]
        tmin = [fc[d]["tmin"] - ar[d]["tmin"] for d in days]
        tmax = [fc[d]["tmax"] - ar[d]["tmax"] for d in days]
        if len(days) > 20:
            result[name] = {"tmin": round(st.mean(tmin), 2), "tmax": round(st.mean(tmax), 2),
                            "tmin_sd": round(st.pstdev(tmin), 2), "days": len(days)}
    time.sleep(2)
json.dump(result, open("bias.json", "w"), indent=1)
print("forecast minus history, mean over", START, "to", END)
print(f'{"place":14s} {"tmin":>6s} {"tmax":>6s} {"sd(tmin)":>9s}')
for n, b in sorted(result.items(), key=lambda kv: kv[1]["tmin"]):
    print(f'{n:14s} {b["tmin"]:+6.1f} {b["tmax"]:+6.1f} {b["tmin_sd"]:9.1f}')