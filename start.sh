#!/bin/sh
set -eu
unset ALICE BOB OPS
cd "$(dirname "$0")"
if ! docker info >/dev/null 2>&1; then
    echo "Start Docker Desktop, wait for it to finish starting, then run sh start.sh again."
    exit 1
fi
test -f .env || sh keys.sh
docker compose config -q
docker compose build api && docker compose up -d --no-build --force-recreate
curl -fsS --retry 8 --retry-connrefused http://127.0.0.1:9090/confirm >/dev/null
sh smoke.sh
echo 'Studio: http://127.0.0.1:9090/  (use ALICE from .env)'
echo 'Monitor: http://127.0.0.1:9090/dashboard  (use OPS from .env)'
