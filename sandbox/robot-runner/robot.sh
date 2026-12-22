#!/bin/bash
# Robot Framework inside the rf-robot container, for the --robot option of the skill's scripts. Paths are the same inside and outside.
exec docker exec -w "$PWD" -e RFMIG_EVIDENCE -e RFMIG_ALLOWED_HOSTS rf-robot python -m robot "$@"
