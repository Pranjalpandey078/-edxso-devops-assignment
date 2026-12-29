#!/bin/sh
set -eu
unset ALICE BOB OPS
cd "$(dirname "$0")"
docker image inspect frame:secure >/dev/null
export TAG=secure
test -f .env || sh keys.sh
docker compose config -q
docker compose up -d --no-build --force-recreate
docker compose ps
curl -fsS --retry 8 --retry-connrefused http://127.0.0.1:9090/confirm >/dev/null
sh smoke.sh > evidence/latest-smoke.txt
cat evidence/latest-smoke.txt
