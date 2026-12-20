"""python3 run_live.py  ->  output/latest.json  (forecast for the next 5 days, scored against normal)"""
import datetime, json, os, time, urllib.parse, urllib.request
from agg_pure import daily_from_hourly
from locations import LOCATIONS
from quadtree import build, build_tree, regional_events
from score_live import flags, merge_spells

VARS = "temperature_2m,relative_humidity_2m,dew_point_2m,wind_speed_10m,precipitation,visibility"

def _get(params):
    url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(
        {**params, "hourly": VARS, "forecast_days": 5, "timezone": "Asia/Kolkata"})
    req = urllib.request.Request(url, headers={"User-Agent": "WinterPulse/0.1 (student project)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def fetch_forecast(locations, batch=10):
    out = {}
    for i in range(0, len(locations), batch):
        part = locations[i:i + batch]
        try:   # several places per request, so 40 locations is only 4 calls
            data = _get({"latitude": ",".join(str(l[1]) for l in part), "longitude": ",".join(str(l[2]) for l in part)})
            data = data if isinstance(data, list) else [data]
            for loc, d in zip(part, data):
                out[loc[0]] = d["hourly"]
        except Exception as err:
            print("batch failed, trying one by one:", err)
            for name, lat, lon in part:
                out[name] = _get({"latitude": lat, "longitude": lon})["hourly"]
                time.sleep(1)
        time.sleep(1)
    return out

def _rates():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rates.json")
    return json.load(open(path)) if os.path.exists(path) else None

def all_events(rows, points):
    regions, left = regional_events(rows, build_tree(points), rates=_rates())
    local = merge_spells(left)
    for e in local:
        e.update({"scope": "place", "places": [e["location"]], "title": e["location"]})
    return sorted(regions + local, key=lambda e: -e["severity"])

def run(baselines, forecast):
    rows, worst = [], {}
    for name, lat, lon in LOCATIONS:
        if name not in forecast or name not in baselines:
            continue
        for r in daily_from_hourly(forecast[name]):
            b = baselines[name].get(str(r["date"].timetuple().tm_yday))
            if not b:
                continue
            for kind, sev, why in flags(b, r):
                rows.append({"location": name, "type": kind, "date": r["date"].isoformat(),
                             "severity": round(sev, 2), "why": why})
                worst[name] = max(worst.get(name, 0), sev)
    points = [{"name": n, "lat": la, "lon": lo, "severity": round(worst.get(n, 0), 2),
               "types": sorted({r["type"] for r in rows if r["location"] == n})} for n, la, lo in LOCATIONS]
    return {"generated": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5.5))).isoformat(timespec="minutes"),
            "attribution": "Weather data by Open-Meteo.com (CC BY 4.0)",
            "events": all_events(rows, points), "cells": build(points),
            "places": {n: {"lat": la, "lon": lo} for n, la, lo in LOCATIONS}}

if __name__ == "__main__":
    result = run(json.load(open("baselines.json")), fetch_forecast(LOCATIONS))
    os.makedirs("output", exist_ok=True)
    json.dump(result, open("output/latest.json", "w"), ensure_ascii=False, indent=1)
    print(len(result["events"]), "events,", len(result["cells"]), "map cells")
    for e in result["events"][:10]:
        print(f'{e["severity"]:.2f}  {e["location"]:14s} {e["type"]:15s} {e["start"]}..{e["end"]}  {e["why"]}')
