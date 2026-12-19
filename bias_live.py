"""python3 bias_live.py
Real bias test: the live forecast service vs the archive your baselines come from, for the same recent days."""
import datetime, json, time, urllib.parse, urllib.request
import statistics as st
from agg_pure import daily_from_hourly
from locations import LOCATIONS

VARS = "temperature_2m,relative_humidity_2m,dew_point_2m,wind_speed_10m,precipitation"
UA = {"User-Agent": "WinterPulse/0.1 (student project)"}
today = datetime.date.today()
start, end = today - datetime.timedelta(days=21), today - datetime.timedelta(days=8)

def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                d = json.load(r); return d if isinstance(d, list) else [d]
        except Exception as err:
            print("retry:", err); time.sleep(15 * (i + 1))
    raise SystemExit("API did not answer")

res = {}
for i in range(0, len(LOCATIONS), 10):
    batch = LOCATIONS[i:i + 10]
    p = {"latitude": ",".join(str(l[1]) for l in batch), "longitude": ",".join(str(l[2]) for l in batch), "hourly": VARS, "timezone": "Asia/Kolkata"}
    live = get("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode({**p, "past_days": 21, "forecast_days": 1}))
    arch = get("https://archive-api.open-meteo.com/v1/archive?" + urllib.parse.urlencode({**p, "start_date": start.isoformat(), "end_date": end.isoformat()}))
    for l, a, b in zip(batch, live, arch):
        A = {d["date"]: d for d in daily_from_hourly(a["hourly"])}
        B = {d["date"]: d for d in daily_from_hourly(b["hourly"])}
        days = [d for d in B if d in A]
        if len(days) >= 5:
            res[l[0]] = (st.mean(A[d]["tmin"] - B[d]["tmin"] for d in days), st.mean(A[d]["tmax"] - B[d]["tmax"] for d in days), len(days))
    time.sleep(2)
print(f"live forecast service minus archive, {start} to {end}")
print(f'{"place":14s} {"tmin":>6s} {"tmax":>6s} {"days":>5s}')
for n, (a, b, k) in sorted(res.items(), key=lambda kv: kv[1][0]):
    print(f"{n:14s} {a:+6.1f} {b:+6.1f} {k:5d}")