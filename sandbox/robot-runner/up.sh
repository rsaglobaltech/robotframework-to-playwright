#!/bin/bash
# Start the runner next to Harbor. Watch it at http://localhost:6080/vnc.html
set -eu
S="$(cd "$(dirname "$0")/.." && pwd)"; K="$(cd "$S/../skill" && pwd)"
docker rm -f rf-robot >/dev/null 2>&1 || true
docker run -d --name rf-robot --network harbor-sandbox_harbor --shm-size 1g -p 127.0.0.1:6080:6080 -e DISPLAY=:1 -e PYTHONDONTWRITEBYTECODE=1 \
  -v "${S}/projects/harbor:${S}/projects/harbor:ro" -v "${K}:${K}:ro" -v "${S}/harbor-run:${S}/harbor-run" rf-robot-runner >/dev/null
sleep 3; docker exec rf-robot touch /tmp/show
