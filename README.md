# WinterPulse

WinterPulse flags **unusual** winter weather across 40 locations in India. Instead of just showing today's temperature, it compares each 5-day forecast with that place's own 5-year normal for the same time of year, and shows what is unusual, where, and how strongly.

**Live map:** PASTE_LAMBDA_URL_HERE
**Demo video:** PASTE_YOUTUBE_LINK_HERE

## What it does

- Learns what is normal for each location and date from 5 years of hourly history (2021 onward).
- Scores the next 5 days for: cold drops, unusual warmth, strong wind, heavy rain and fog likelihood.
- Merges consecutive flagged days into one event, for example "Lucknow fog, Dec 17 to 23".
- Groups locations into quad-tree cells over India and draws them on a map, with a plain-language reason for each flag.

"Unusual" always means relative to that place. A 6 C night is normal in Delhi and unusual in Chennai.

## How it works

1. `fetch_history.py` and `build_daily.py` download hourly history and turn it into daily values.
2. `make_baselines.py` computes each location's median and spread for every day of the year, using a window of 7 days either side across all years.
3. `score.py` and `score_live.py` flag a day when it is far outside that normal (robust z-score for temperature, 95th and 97.5th percentiles for rain and wind).
4. `quadtree.py` splits India into cells, subdividing any cell with more than 3 places.
5. `run_live.py` fetches the forecast, scores it and merges spells.

## AWS architecture

EventBridge (every 3 hours) triggers a Lambda function. It fetches forecasts, scores them against `baselines.json` and writes the result to DynamoDB. A Lambda function URL serves the map page and the latest data as read-only. Defined in `template.yaml` (AWS SAM).

## Results (backtest, 15 Nov 2025 to 15 Feb 2026)

Scored 3,720 location-days against baselines built from the other years only.

- 304 flagged location-days (7.9%), merging into 175 events.
- Flagged Chennai heavy rain on 30 Nov to 3 Dec 2025, which matches news reports of the Cyclone Ditwah rain there. The detector had no knowledge of the event.
- A fixed rule of "night low under 5 C" flags 520 location-days, against 56 for the anomaly score's cold drops. The anomaly score is more selective, but selective does not prove correct.

## Limitations

- **Fog is a proxy**, built from night-time humidity, dew point and wind. The history has no visibility data. Fog flags are 61% of all flags in the backtest and are not yet validated against observed disruption.
- **Forecast vs history bias:** the forecast and the history come from different models. Mountain places such as Leh and Manali sit several degrees colder in the forecast than their historical normal, so their cold flags may be partly model disagreement. Not yet corrected.
- This is a statistical comparison with a normal, not a machine-learning forecast. It does not predict weather and does not replace IMD warnings.
- The quad-tree currently groups places for display only; it does not affect detection.

## Run it locally

    python3 -m venv .venv && source .venv/bin/activate
    pip install numpy pandas
    python3 fetch_history.py       # about 15 minutes, needs internet
    python3 build_daily.py
    python3 make_baselines.py
    python3 backtest.py 2025-11-15 2026-02-15
    python3 run_live.py

## Deploy

    ./package.sh
    sam build && sam deploy --guided

## Data and credits

Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). Map tiles (c) OpenStreetMap contributors.
Built for Winter Hacks. Developed with AI assistance (Claude by Anthropic) for planning, code and debugging.
