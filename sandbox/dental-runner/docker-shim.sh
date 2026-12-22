#!/bin/sh
# The Python helpers of the suites call `docker exec [-i] [-e NAME=value] backend COMMAND`. Here the backend is this container.
[ "$1" = exec ] || { echo "only docker exec is supported" >&2; exit 1; }
shift
while [ "$1" != backend ]; do
  case "$1" in -i) shift ;; -e) export "$2"; shift 2 ;; *) echo "unknown option: $1" >&2; exit 1 ;; esac
done
shift
cd /code && exec "$@"
