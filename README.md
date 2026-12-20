# WinterPulse

WinterPulse flags **unusual** winter weather across 40 locations in India. It compares each 5-day forecast with that place's own multi-year normal for the same time of year, then shows what is unusual, where, how strongly and why, on a map.

**Live map:** https://yxqfhphbqmilrjd3owa22arsie0moxit.lambda-url.ap-south-1.on.aws/


## What it does

- Learns what is normal for each location and date: temperature from 5 years of hourly history (2021 to 2025), morning visibility from 4 winters (2022 to 2026).
- Scores the next 5 days for cold drops, unusual warmth, strong wind, heavy rain and fog (low morning visibility).
- Merges consecutive flagged days into one event, for example "Delhi fog, 22 to 24 Dec".
- Uses a quad-tree over India to find **regional events**: when at least half the places in a cell (and at least 2) show the same anomaly, they become one event, for example "Fog across Agra, Delhi, Kanpur, Lucknow".
- Explains every flag in plain language, such as "8 morning hours under 1 km visibility (lowest 140 m) vs usual 0".

"Unusual" always means relative to that place. A 6 C night is normal in Delhi and unusual in Chennai.

## AWS architecture

EventBridge (every 3 hours) -> Lambda -> DynamoDB. The Lambda fetches the forecast from Open-Meteo, scores it against `baselines.json`, builds the events and cells, and stores the result in DynamoDB. A Lambda function URL serves the map page and the latest data (read-only). Defined in `template.yaml` (AWS SAM).

## Backtest: 15 Nov 2025 to 15 Feb 2026

3,720 location-days scored, using baselines that exclude the year being tested.

- 498 flagged location-days (12.9%): 379 fog, 56 cold drop, 36 heavy rain, 18 unusual warmth, 9 strong wind.
- These become 45 regional events and 189 single-place events.

**Checked against news (found after the fact, the detector had no knowledge of them):**

- **Cyclone Ditwah, Chennai, 30 Nov to 3 Dec 2025:** flagged as heavy rain (142 mm on 2 Dec against a normal 95th percentile of 44 mm). News: https://www.deccanherald.com/india/tamil-nadu/cyclone-ditwah-aftermath-chennai-battered-with-heavy-rains-for-third-day-straight-3818674
- **North India fog, 18 to 23 Dec 2025:** one regional event across Agra, Delhi, Jaipur, Kanpur and Lucknow, a period of mass flight and train disruption. News: https://www.etvbharat.com/en/bharat/dense-fog-disrupts-flight-operations-in-north-india-enn25121901315
- **Delhi fog, 15 Dec and 29 to 31 Dec 2025:** both flagged. Visibility fell to 60 to 140 m on 29 Dec. News: https://www.businesstoday.in/amp/india/story/winter-fog-disrupts-delhi-airport-over-60-flights-cancelled-and-hundreds-delayed-506667-2025-12-15 and https://thelogicalindian.com/dense-fog-puts-delhi-on-red-alert-cancels-over-128-flights-as-visibility-drops-to-50-metres-and-air-turns-severe/

## What we tried and what we learned

- **First fog measure missed Delhi's worst days.** We began with a proxy from night humidity, dew point and wind. Checking against news showed it missed Delhi on 15 Dec and 29 to 30 Dec. We found that the forecast archive provides hourly visibility, rebuilt fog on that, and Delhi's worst days are now flagged.
- **Isolation Forest.** We trained an Isolation Forest on the combination of variables, relative to each place's normal, using only data before the test window. It agrees with the rules on the biggest events (Chennai's rain ranked 2nd of 3,720) but does not flag Delhi's fog days (rank 570 to 758), so it is not used for fog. It did flag some combined anomalies the rules missed, which we did not verify.
- **Forecast bias.** We tested whether the forecast source differs from the history source and found no difference: both returned identical values, so no correction was applied.

## Limitations

- **Not a clean held-out evaluation.** Some thresholds (fog rule, regional grouping) were adjusted while looking at the same winter used for the backtest. The news checks above are anecdotal, not a precision and recall measurement.
- Fog makes up 76% of flags. In places where winter fog is routine, such as Varanasi and Amritsar, many flags are real but frequent.
- Fog flags are limited to November to February, the months with visibility history.
- Reanalysis and forecast grids are about 25 km wide, so very local conditions can be missed.
- This compares a forecast with a normal. It does not predict weather and does not replace IMD warnings.
- The quad-tree is used for regional grouping and display. It does not affect single-place detection.

## Run it locally

    python3 -m venv .venv && source .venv/bin/activate
    pip install numpy pandas scikit-learn
    python3 fetch_history.py && python3 build_daily.py     # about 15 minutes
    python3 fetch_visibility.py
    python3 make_baselines.py
    python3 backtest.py 2025-11-15 2026-02-15 && python3 backtest_regions.py
    python3 run_live.py

## Deploy

    ./package.sh
    sam build && sam deploy --guided

## Credits

Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). Map tiles (c) OpenStreetMap contributors. Built for Winter Hacks. Developed with AI assistance (Claude by Anthropic) for planning, code and debugging.
