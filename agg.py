"""Hourly weather -> one row per day. Same logic as build_daily.py, so live and history match."""
import pandas as pd

def daily_from_hourly(h):
    h = pd.DataFrame(h)
    h["time"] = pd.to_datetime(h["time"])
    h["spread"] = h["temperature_2m"] - h["dew_point_2m"]
    h["date"] = h["time"].dt.date
    night = h[(h["time"].dt.hour >= 22) | (h["time"].dt.hour <= 7)]
    d = h.groupby("date").agg(tmin=("temperature_2m", "min"), tmax=("temperature_2m", "max"),
                              wind_max=("wind_speed_10m", "max"), rain=("precipitation", "sum"))
    foggy = (night["relative_humidity_2m"] >= 95) & (night["spread"] <= 1.5) & (night["wind_speed_10m"] <= 8)
    d["fog_hours"] = night.assign(f=foggy).groupby("date")["f"].sum()
    return d.fillna(0).reset_index()
