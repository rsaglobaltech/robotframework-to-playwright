# Runs Plone's own test server and its Robot suites (Browser library) away from the host.
FROM python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends nodejs npm curl && rm -rf /var/lib/apt/lists/* \
 && npm install -g n && n 22 && hash -r
RUN pip install --no-cache-dir -c https://dist.plone.org/release/6.2.4/constraints.txt "Products.CMFPlone[test]" plone.app.robotframework robotframework \
 && pip install --no-cache-dir robotframework-browser
RUN rfbrowser init chromium --with-deps
ENV ZSERVER_HOST=0.0.0.0 LISTENER_HOST=0.0.0.0
WORKDIR /work
