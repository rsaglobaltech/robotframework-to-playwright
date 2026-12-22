#!/usr/bin/env bash
# Analyze a project in isolation: sandbox/analyze.sh NAME [SUBDIR]. No network, read-only source, no host credentials.
set -eu
cd "$(dirname "$0")"
name=$1; sub=${2:-.}
mkdir -p "out/$name"
docker run --rm --network none --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges --memory 4g --cpus 2 \
  -e PYTHONDONTWRITEBYTECODE=1 \
  -v "$PWD/projects/$name:/src:ro" -v "$PWD/../skill/robotframework-to-playwright:/skill:ro" -v "$PWD/out/$name:/out" rf-sandbox \
  bash -c "time python /skill/scripts/discover.py '/src/$sub' --out /out && time python /skill/scripts/analyze_dependencies.py --work /out"
