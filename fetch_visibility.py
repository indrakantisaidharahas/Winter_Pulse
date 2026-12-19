"""python3 fetch_visibility.py
Hourly visibility for Nov-Feb of recent winters (Open-Meteo historical forecast archive), then
data/vis_daily.csv: per place and day, hours before 10:00 with visibility under 1000 m and under 200 m.
Safe to stop and re-run."""
import datetime, json, os, time, urllib.parse, urllib.request
import pandas as pd
from locations import LOCATIONS

OUT = "data/vis"; os.makedirs(OUT, exist_ok=True)
today = datetime.date.today()
WINTERS = [(f"{y}-11-01", f"{y+1}-02-28") for y in (2022, 2023, 2024, 2025)] + [(f"{today.year}-11-01", (today - datetime.timedelta(days=1)).isoformat())]
WINTERS = [(a, min(b, (today - datetime.timedelta(days=1)).isoformat())) for a, b in WINTERS if a < today.isoformat()]

def get(url):
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "WinterPulse/0.1 (student project)"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except Exception as err:
            print("   retry:", err); time.sleep(15 * (i + 1))
    return None

for a, b in WINTERS:
    for i in range(0, len(LOCATIONS), 10):
        batch = LOCATIONS[i:i + 10]
        path = f"{OUT}/{a}_{i}.json"
        if os.path.exists(path):
            continue
        q = urllib.parse.urlencode({"latitude": ",".join(str(l[1]) for l in batch), "longitude": ",".join(str(l[2]) for l in batch),
                                    "start_date": a, "end_date": b, "hourly": "visibility", "timezone": "Asia/Kolkata"})
        data = get("https://historical-forecast-api.open-meteo.com/v1/forecast?" + q)
        if data is None:
            print("no data for", a, "batch", i, "(skipping)"); continue
        data = data if isinstance(data, list) else [data]
        json.dump({l[0]: d["hourly"] for l, d in zip(batch, data)}, open(path, "w"))
        print("saved", path); time.sleep(2)

rows = []
for f in os.listdir(OUT):
    for name, h in json.load(open(f"{OUT}/{f}")).items():
        df = pd.DataFrame({"time": pd.to_datetime(h["time"]), "vis": h["visibility"]}).dropna()
        m = df[df["time"].dt.hour <= 9].copy()
        m["date"] = m["time"].dt.date
        g = m.groupby("date")["vis"]
        out = pd.DataFrame({"vis_hours": g.apply(lambda s: int((s < 1000).sum())),
                            "dense_hours": g.apply(lambda s: int((s < 200).sum())), "vis_min": g.min().round(0)}).reset_index()
        out["location"] = name; rows.append(out)
res = pd.concat(rows).sort_values(["location", "date"]).drop_duplicates(["location", "date"])
res.to_csv("data/vis_daily.csv", index=False)
print(len(res), "place-days; years covered:", sorted({str(d)[:4] for d in res["date"]}))
print(res[(res.location == "Delhi") & res.date.astype(str).isin(["2025-12-15", "2025-12-29"])].to_string(index=False))