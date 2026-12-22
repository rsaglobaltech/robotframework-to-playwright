#!/usr/bin/env bash
# Start the application on http://localhost, reachable only from this computer. The project and the skill are read-only.
# The application sends real mail through Gmail, so its network has no way out; only a proxy connects it with this computer.
set -eu
cd "$(dirname "$0")/.."
docker rm -f rf-dental-web rf-dental rf-dental-db >/dev/null 2>&1 || true
docker network rm rf-dental >/dev/null 2>&1 || true
docker network create --internal rf-dental >/dev/null
mkdir -p dental-run/migration/evidence dental-run/migration-bug/evidence
docker run -d --name rf-dental-db --network rf-dental --network-alias db --memory 1g -e POSTGRES_PASSWORD=postgres postgres:13.1 >/dev/null
for _ in $(seq 1 30); do docker exec rf-dental-db pg_isready -q -h 127.0.0.1 -U postgres && break; sleep 1; done
docker run -d --name rf-dental --init --network rf-dental --memory 4g --cpus 4 --shm-size 1g --security-opt no-new-privileges \
  --add-host smtp.gmail.com:127.0.0.1 -e SSL_CERT_FILE=/etc/fake-smtp.crt \
  -e SECRET_KEY=for-tests-only -e DEBUG=True -e STATIC_ROOT=static -e POSTGRES_NAME=postgres -e POSTGRES_USERNAME=postgres -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_SERVICE_HOST=db -e ADMIN_USER=admin -e ADMIN_PASSWORD=admin -e PYTHONDONTWRITEBYTECODE=1 \
  -v "$PWD/projects/dental-appointment:$PWD/projects/dental-appointment:ro" -v "$(dirname "$PWD")/skill:$(dirname "$PWD")/skill:ro" \
  -v "$PWD/dental-run/migration/evidence:$PWD/dental-run/migration/evidence" \
  -v "$PWD/dental-run/migration-bug/evidence:$PWD/dental-run/migration-bug/evidence" rf-dental-runner >/dev/null
docker create --name rf-dental-web -p 127.0.0.1:80:80 --memory 128m rf-dental-runner nginx -c /etc/nginx/proxy.conf -g "daemon off;" >/dev/null
docker network connect rf-dental rf-dental-web && docker start rf-dental-web >/dev/null
for _ in $(seq 1 60); do [ "$(curl -s -o /dev/null -w '%{http_code}' http://localhost/api/user/all/)" = 403 ] && exit 0; sleep 1; done
docker logs rf-dental 2>&1 | tail -20; exit 1
