#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
if ! command -v docker >/dev/null 2>&1; then
  echo "final launch gate requires Docker with the Compose plugin" >&2
  exit 127
fi
cleanup() { docker compose -f ops/launch-gate/docker-compose.yml down -v --remove-orphans; }
trap cleanup EXIT
docker compose -f ops/launch-gate/docker-compose.yml up -d mongo clamav minio minio-init
docker compose -f ops/launch-gate/docker-compose.yml run --rm backend-gate
docker compose -f ops/launch-gate/docker-compose.yml run --rm frontend-gate
docker compose -f ops/launch-gate/docker-compose.yml run --rm backend-gate \
  python scripts/backup_restore_drill.py --uri mongodb://mongo:27017 --database labelos_restore_drill
