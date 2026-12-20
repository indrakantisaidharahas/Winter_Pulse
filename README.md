# WinterPulse

WinterPulse flags **disruptive or unusual** winter weather across 40 locations in India. It scores each 5-day forecast, groups places that agree into regional events using a quad-tree, and explains every flag on a map.

**Live map:** https://yxqfhphbqmilrjd3owa22arsie0moxit.lambda-url.ap-south-1.on.aws/


## What it does

- **Cold drops, unusual warmth, strong wind, heavy rain:** compared with that place's own normal for the date (a 7-day window across 5 years of hourly history, 2021 to 2025). A 6 C night is normal in Delhi and unusual in Chennai.
- **Fog:** flagged when the early-morning visibility forecast is under 1 km for 3 or more hours, or under 200 m for 2 or more hours. This is an absolute disruption threshold, not "unusual for the place" (see Limitations).
- **Regional events:** a quad-tree over India groups places that show the same anomaly. For rain, wind and temperature, every cell is tested against a Poisson model of how often its places are flagged by chance, and the strongest cell wins (after the method in George et al., IBM Research, "Real-time spatio-temporal event detection on geotagged social media"). Fog regions use a simpler agreement rule (at least 2 places, at least half of those in a cell under about 800 km).
- Consecutive days merge into one event. Every flag has a plain-language reason.

## AWS architecture

EventBridge (every 3 hours) -> Lambda -> DynamoDB. The Lambda fetches the forecast from Open-Meteo, scores it against `baselines.json`, builds events and cells, and stores the result. A Lambda function URL serves the map page and the latest data, read-only. Defined in `template.yaml` (AWS SAM).

## Backtest: 15 Nov 2025 to 15 Feb 2026

3,720 location-days scored (each against baselines excluding the year being tested).

- 537 flagged location-days (13.7%): 418 fog, 56 cold drop, 36 heavy rain, 18 unusual warmth, 9 strong wind.
- These form 48 regional events (39 fog, 6 heavy rain, 2 strong wind, 1 unusual warmth) and 189 single-place events.
- Poisson base rates for rain, wind and temperature come from three earlier winters (2022-23 to 2024-25), so 2025-26 is held out for those types.

**Checked against news after the fact (the detector had no knowledge of these):**

- **Cyclone Ditwah, Chennai, 30 Nov to 3 Dec 2025:** flagged as heavy rain (142 mm on 2 Dec against a 95th percentile of 44 mm). https://www.deccanherald.com/india/tamil-nadu/cyclone-ditwah-aftermath-chennai-battered-with-heavy-rains-for-third-day-straight-3818674
- **North India fog, 18 to 23 Dec 2025:** one regional event across Agra, Delhi, Jaipur, Kanpur and Lucknow. https://www.etvbharat.com/en/bharat/dense-fog-disrupts-flight-operations-in-north-india-enn25121901315
- **Delhi fog, 28 to 31 Dec 2025:** one regional event across Agra, Delhi, Kanpur and Lucknow (visibility fell to 60 m on 29 Dec). https://thelogicalindian.com/dense-fog-puts-delhi-on-red-alert-cancels-over-128-flights-as-visibility-drops-to-50-metres-and-air-turns-severe/
- **Delhi, 15 Dec 2025,** the first big fog day, is also flagged. https://www.businesstoday.in/amp/india/story/winter-fog-disrupts-delhi-airport-over-60-flights-cancelled-and-hundreds-delayed-506667-2025-12-15

## What we tried and what we learned

- **First fog measure missed Delhi's worst days.** We began with a proxy from humidity, dew point and wind. Checking against news showed it missed Delhi on 15 Dec and 29 to 30 Dec. The forecast archive provides hourly visibility, so we rebuilt fog on that.
- **Fog cannot be defined relative to a local normal here.** Archived visibility before late 2025 is too coarse to show fog (for example, Delhi never goes below 460 m in winter 2023-24 and has 37 distinct values, against 60 m and 758 distinct values in 2025-26). An earlier version that used those years as a baseline produced meaningless p-values, so fog now uses an absolute threshold.
- **Isolation Forest.** We trained one on the combination of variables relative to each place's normal, using only data before the test window. It agrees on the largest events (Chennai's rain ranked 2nd of 3,720) but does not flag Delhi's fog days (rank 570 to 758), so it is not used in the product.
- **Forecast vs history bias.** We tested whether the forecast and history sources differ and found no difference (identical values), so no correction was applied.
- **Quad-tree size.** A first Poisson version let the country-wide cell win and grouped unrelated places (Mumbai, Bengaluru, Surat). Restricting regions to cells under about 800 km fixed this.

## Limitations

- Thresholds, including the fog rule and region size, were adjusted while looking at the same winter used for the backtest. The news checks are anecdotal, not a precision and recall measurement.
- Fog is 78% of flags. In north India in winter a fog flag mostly means "disruption likely", not "rare".
- Fog flags exist only for November to February (the visibility data we have).
- p-values assume independence between places and days, which is not true, so treat them as a ranking of strength.
- One weather system can be split across neighbouring cells (for example the 23 and 27 Jan rain over Punjab, Himachal and the Delhi area appears as several regional events).
- Grids are about 25 km wide, so very local conditions are missed. This compares a forecast with a normal. It does not predict weather and does not replace IMD warnings.

## Run it locally

    python3 -m venv .venv && source .venv/bin/activate
    pip install numpy pandas scikit-learn
    python3 fetch_history.py && python3 build_daily.py     # about 15 minutes
    python3 fetch_visibility.py
    python3 make_baselines.py
    python3 backtest.py 2025-11-15 2026-02-15
    python3 prior_rates.py && python3 backtest_regions.py
    python3 run_live.py

## Deploy

    ./package.sh
    sam build && sam deploy --guided

## Credits

Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). Map tiles (c) OpenStreetMap contributors. Built for Winter Hacks. Developed with AI assistance (Claude by Anthropic) for planning, code and debugging.
