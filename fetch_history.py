"""python3 fetch_history.py     Safe to stop and re-run: finished files are skipped."""
import datetime, json, os, time, urllib.parse, urllib.request
from locations import LOCATIONS

OUT = "data/raw"
VARS = "temperature_2m,relative_humidity_2m,dew_point_2m,wind_speed_10m,precipitation"
END = datetime.date.today() - datetime.timedelta(days=7)   # the archive lags a few days
START_YEAR = 2021

def get(url, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "WinterPulse/0.1 (student project)"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as err:
            wait = 15 * (i + 1)
            print(f"   retry in {wait}s ({err})")
            time.sleep(wait)
    raise SystemExit("Giving up. Wait a few minutes and re-run.")

os.makedirs(OUT, exist_ok=True)
for name, lat, lon in LOCATIONS:
    for year in range(START_YEAR, END.year + 1):
        path = f"{OUT}/{name}_{year}.json"
        if os.path.exists(path):
            continue
        end = min(datetime.date(year, 12, 31), END)
        q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "start_date": f"{year}-01-01",
                                    "end_date": end.isoformat(), "hourly": VARS, "timezone": "Asia/Kolkata"})
        data = get("https://archive-api.open-meteo.com/v1/archive?" + q)
        json.dump(data["hourly"], open(path, "w"))
        print("saved", path)
        time.sleep(1.5)       # be polite to the free API
print("done")
