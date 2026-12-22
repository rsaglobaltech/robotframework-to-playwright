#!/usr/bin/env bash
# Run one exam: evals/run.sh robotframework-to-playwright | no-skill. These are billed model runs.
set -u
cd "$(dirname "$0")/.."
export EVAL_ROOT="$PWD" EVAL_SKILL="$PWD/skill/robotframework-to-playwright" PATH="$PWD/.venv/bin:$PATH"
export npm_config_cache="$PWD/.cache/npm" APP_PASSWORD=demo-pass-123 APP_ADMIN_PASSWORD=admin-pass-456
python fixtures/app/server.py --port 8123 >/dev/null & A=$!
python fixtures/holdout/app/shop.py --port 8200 >/dev/null & B=$!
trap 'kill $A $B' EXIT
npx specgate eval "$1" --runs "${2:-1}"
