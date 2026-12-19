"""python3 build_daily.py   Turns the hourly files into one daily table: data/daily.csv"""
import glob, json, os
import pandas as pd

frames = []
for path in glob.glob("data/raw/*.json"):
    name = os.path.basename(path).rsplit("_", 1)[0]
    h = pd.DataFrame(json.load(open(path)))
    h["time"] = pd.to_datetime(h["time"])
    h["spread"] = h["temperature_2m"] - h["dew_point_2m"]       # small spread = air near saturation
    h["date"] = h["time"].dt.date
    night = h[(h["time"].dt.hour >= 22) | (h["time"].dt.hour <= 7)]
    d = h.groupby("date").agg(tmin=("temperature_2m", "min"), tmax=("temperature_2m", "max"),
                              tmean=("temperature_2m", "mean"), wind_max=("wind_speed_10m", "max"),
                              rain=("precipitation", "sum"))
    d["fog_hours"] = night.assign(f=(night["relative_humidity_2m"] >= 95) & (night["spread"] <= 1.5)
                                  & (night["wind_speed_10m"] <= 8)).groupby("date")["f"].sum()
    d["location"] = name
    frames.append(d.reset_index())
out = pd.concat(frames).sort_values(["location", "date"])
out.to_csv("data/daily.csv", index=False)
print(out.groupby("location").size().describe())
print(out.head())
