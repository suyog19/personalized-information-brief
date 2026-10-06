#!/usr/bin/env bash
set -euo pipefail
# Disposable database only. No production defaults and no paid model calls.
docker run -d --name pib-runtime-postgres -e POSTGRES_PASSWORD=pib-local \
  -e POSTGRES_DB=pib -p 55432:5432 postgres:17
for attempt in $(seq 1 60); do
  if docker exec pib-runtime-postgres pg_isready -U postgres; then break; fi
  sleep 1
done
docker exec pib-runtime-postgres createdb -U postgres pib_runtime_tests
mkdir -p /tmp/pib-dapr
for binary in daprd placement scheduler; do
  url="https://github.com/dapr/dapr/releases/download/v1.18.4/${binary}_linux_amd64.tar.gz"
  curl --fail --location --retry 3 "$url" -o "/tmp/pib-dapr/${binary}.tar.gz"
  curl --fail --location --retry 3 "$url.sha256" -o "/tmp/pib-dapr/${binary}.tar.gz.sha256"
  (cd /tmp/pib-dapr && sha256sum --check "${binary}.tar.gz.sha256")
  tar -xzf "/tmp/pib-dapr/${binary}.tar.gz" -C /tmp/pib-dapr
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
for attempt in $(seq 1 60); do
  if curl --fail --silent http://localhost:3500/v1.0/healthz/outbound; then break; fi
  sleep 1
done
python - <<'PY'
import asyncio, os
from pathlib import Path
from pib.adapters.postgres.database import Database
asyncio.run(Database(os.environ['PIB_TEST_POSTGRES_DSN']).migrate_all(Path('migrations')))
PY
