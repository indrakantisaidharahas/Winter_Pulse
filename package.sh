#!/bin/bash
# Run after make_baselines.py. Copies only what Lambda needs into app/.
set -e
rm -rf app && mkdir app
cp lambda_function.py run_live.py agg_pure.py score_live.py quadtree.py locations.py map.html baselines.json app/
[ -f rates.json ] && cp rates.json app/
echo "app/ ready: $(du -sh app | cut -f1)"
