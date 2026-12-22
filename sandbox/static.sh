#!/usr/bin/env bash
# Commands after the analysis that run no test: manifest, sync, report. Usage: sandbox/static.sh NAME
set -eu
cd "$(dirname "$0")"
docker run --rm --network none --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges --memory 4g --cpus 2 \
  -e PYTHONDONTWRITEBYTECODE=1 -v "$PWD/projects/$1:/src:ro" -v "$PWD/../skill/robotframework-to-playwright:/skill:ro" -v "$PWD/out/$1:/out" rf-sandbox \
  bash -c 'S=/skill/scripts; time python $S/manifest.py init --work /out --target /out/playwright; time python $S/manifest.py next --work /out; time python $S/generate_report.py --work /out'
