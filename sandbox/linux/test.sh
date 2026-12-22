#!/usr/bin/env bash
# Run the complete test suite on Linux: sandbox/linux/test.sh [pytest arguments]. The repository is copied, never written.
set -eu
cd "$(dirname "$0")/../.."
docker build -q -t rf-linux -f sandbox/linux/Dockerfile . >/dev/null
docker run --rm --init --shm-size 1g --memory 6g --cpus 6 -v "$PWD:/src:ro" rf-linux bash -c '
  cd /src && git -c safe.directory=/src ls-files -co --exclude-standard -z | tar c --null -T - | tar x -C /repo && cd /repo
  # Chromium as root needs --no-sandbox; the container is the sandbox.
  printf "#!/bin/sh\nexec /usr/lib/chromium/chromium --no-sandbox --disable-dev-shm-usage \"\$@\"\n" > /usr/bin/chromium
  ln -sf /usr/bin/chromium /usr/bin/google-chrome
  mkdir -p .cache/pw-modules && cp skill/robotframework-to-playwright/assets/playwright-template/package.json .cache/pw-modules/
  (cd .cache/pw-modules && npm install --no-audit --no-fund >/dev/null && npx playwright install --with-deps chromium >/dev/null 2>&1)
  /opt/venv/bin/python -m pytest -q "$@"' _ "$@"
