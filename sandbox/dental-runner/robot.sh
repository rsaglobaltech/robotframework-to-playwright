#!/usr/bin/env bash
# Stands in for `python -m robot`: runs the original suites inside the application's container.
# Robot 7 imports `Variables    variables` as a Python module, so the folder of the suites must be in PYTHONPATH.
root=$(cd "$(dirname "$0")/../projects/dental-appointment/robot" && pwd)
exec docker exec -e RFMIG_EVIDENCE -e RFMIG_ALLOWED_HOSTS -e PYTHONPATH="$root" rf-dental /robot/bin/python -m robot "$@"
