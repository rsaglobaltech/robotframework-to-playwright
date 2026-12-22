#!/usr/bin/env bash
# Start Plone's test server in a container. The project and the skill are read-only; only the evidence folder can be written.
set -eu
cd "$(dirname "$0")/.."
docker rm -f rf-plone >/dev/null 2>&1 || true
docker run -d --name rf-plone --memory 4g --cpus 4 --security-opt no-new-privileges -p 127.0.0.1:55001:55001 -p 127.0.0.1:55002:55002 \
  -e ZSERVER_PORT=55001 -e LISTENER_PORT=55002 -e PYTHONDONTWRITEBYTECODE=1 \
  -v "$PWD/projects/cmfplone:$PWD/projects/cmfplone:ro" -v "$(dirname "$PWD")/skill:$(dirname "$PWD")/skill:ro" \
  -v "$PWD/plone-run/migration/evidence:$PWD/plone-run/migration/evidence" \
  rf-plone-runner robot-server Products.CMFPlone.testing.PRODUCTS_CMFPLONE_ROBOT_TESTING -v >/dev/null
for _ in $(seq 1 60); do curl -s -o /dev/null http://localhost:55001/ && exit 0; sleep 1; done
docker logs rf-plone | tail; exit 1
