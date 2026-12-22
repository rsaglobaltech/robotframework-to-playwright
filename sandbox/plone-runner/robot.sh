#!/usr/bin/env bash
# Stands in for `python -m robot`: runs the original suites inside the Plone container, with Plone's own listener.
exec docker exec -e RFMIG_EVIDENCE -e RFMIG_ALLOWED_HOSTS -e ZSERVER_HOST=localhost -e LISTENER_HOST=localhost rf-plone \
  python -m robot --listener plone.app.robotframework.server.RobotListener "$@"
