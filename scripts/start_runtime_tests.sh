#!/usr/bin/env bash
set -euo pipefail
# Disposable database only. No production defaults and no paid model calls.
container="${PIB_TEST_POSTGRES_CONTAINER:-pib-runtime-postgres}"
publish=55432:5432
if [[ -n "${GITHUB_ENV:-}" ]]; then
  publish=127.0.0.1::5432
fi
docker run -d --name "$container" --label pib.task=runtime-tests \
  -e POSTGRES_PASSWORD=pib-local \
  -e POSTGRES_DB=pib -p "$publish" postgres:17
if [[ -n "${GITHUB_ENV:-}" ]]; then
  # Docker reserves the port and reports the binding for this container.
  binding=$(docker port "$container" 5432/tcp)
  if [[ ! "$binding" =~ ^127\.0\.0\.1:([0-9]+)$ ]]; then
    echo "Expected a loopback port for the disposable PostgreSQL container" >&2
    exit 1
  fi
  port="${BASH_REMATCH[1]}"
  export PIB_TEST_POSTGRES_DSN="postgresql://postgres:pib-local@127.0.0.1:$port/pib_runtime_tests"
  export PIB_DAPR_POSTGRES_DSN="host=127.0.0.1 port=$port user=postgres password=pib-local dbname=pib sslmode=disable"
  printf '%s\n' "PIB_TEST_POSTGRES_DSN=$PIB_TEST_POSTGRES_DSN" \
    "PIB_DAPR_POSTGRES_DSN=$PIB_DAPR_POSTGRES_DSN" >> "$GITHUB_ENV"
fi
# pg_isready can briefly succeed while the initial PostgreSQL cluster is
# still restarting. Check the actual SQL connection and retry createdb.
ready=0
for attempt in $(seq 1 60); do
  if docker exec "$container" psql -U postgres -d pib -Atqc 'SELECT 1' \
    2>/dev/null | grep -qx 1; then
    ready=1
    break
  fi
  sleep 1
done
if [ "$ready" != 1 ]; then
  echo "PostgreSQL did not accept SQL within 60 attempts" >&2
  exit 1
fi
created=0
for attempt in $(seq 1 15); do
  if docker exec "$container" createdb -U postgres pib_runtime_tests; then
    created=1
    break
  fi
  # A lost acknowledgement may mean the database was actually created.
  if docker exec "$container" psql -U postgres -d pib -Atqc \
    "SELECT 1 FROM pg_database WHERE datname='pib_runtime_tests'" \
    2>/dev/null | grep -qx 1; then
    created=1
    break
  fi
  sleep 1
done
if [ "$created" != 1 ]; then
  echo "PostgreSQL test database setup failed" >&2
  exit 1
fi
# Mirror DEV's authenticated application role with this cluster's public TEST
# password. Migrations/bootstrap own its grants; never grant privileged membership.
docker exec "$container" psql -U postgres -d pib_runtime_tests -v ON_ERROR_STOP=1 \
  -c "CREATE ROLE pii_app LOGIN PASSWORD 'pib-local' NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS"
# CI migrations retain their existing postgres owner. Keep the DEV role name
# present for negative membership checks, without giving it rights or members.
docker exec "$container" psql -U postgres -d pib_runtime_tests -v ON_ERROR_STOP=1 \
  -c 'CREATE ROLE pii_migrator NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS'
mkdir -p /tmp/pib-dapr
for binary in daprd placement scheduler; do
  archive="${binary}_linux_amd64.tar.gz"
  bash scripts/download_runtime_asset.sh "$archive" "/tmp/pib-dapr/$archive"
  bash scripts/download_runtime_asset.sh "$archive.sha256" "/tmp/pib-dapr/$archive.sha256"
  (cd /tmp/pib-dapr && sha256sum --check "$archive.sha256")
  tar -xzf "/tmp/pib-dapr/$archive" -C /tmp/pib-dapr
done
nohup /tmp/pib-dapr/placement --port 50006 >/tmp/pib-dapr/placement.log 2>&1 &
nohup /tmp/pib-dapr/scheduler --port 50007 \
  --etcd-data-dir /tmp/pib-dapr/scheduler-data --metrics-port 59091 --healthz-port 58081 \
  >/tmp/pib-dapr/scheduler.log 2>&1 &
nohup /tmp/pib-dapr/daprd --app-id pii-runtime --dapr-http-port 3500 \
  --dapr-grpc-port 50001 --resources-path "$PWD/infra/dapr/components" \
  --placement-host-address 127.0.0.1:50006 --scheduler-host-address 127.0.0.1:50007 \
  --metrics-port 59090 >/tmp/pib-dapr/sidecar.log 2>&1 &
echo "$!" >/tmp/pib-dapr/current-sidecar.pid
python scripts/wait_for_dapr.py
python - <<'PY'
import asyncio, os
from pathlib import Path
from pib.adapters.postgres.database import Database
asyncio.run(Database(os.environ['PIB_TEST_POSTGRES_DSN']).migrate_all(Path('migrations')))
PY
