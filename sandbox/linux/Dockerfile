# The complete test suite on Linux, with real browsers.
FROM python:3.13-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends chromium chromium-driver git procps && rm -rf /var/lib/apt/lists/*
COPY --from=node:26.15.1-bookworm-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:26.15.1-bookworm-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx && pip install --no-cache-dir uv
WORKDIR /repo
COPY pyproject.toml uv.lock ./
ENV UV_PROJECT_ENVIRONMENT=/opt/venv PYTHONDONTWRITEBYTECODE=1
RUN uv sync --frozen --no-install-project && /opt/venv/bin/rfbrowser init chromium --with-deps
