#!/bin/sh
set -eu
cd "$(dirname "$0")"
. ./.env
base=http://127.0.0.1:9090

# A running proxy may still be waiting for the API process.
curl -fsS --retry 8 --retry-delay 2 --retry-connrefused --max-time 5 \
  "$base/ops" -H "Authorization: Bearer $OPS" >/dev/null

reply=$(curl -fsS --max-time 15 -X POST "$base/api/generate" \
  -H "Authorization: Bearer $ALICE" \
  -H "Idempotency-Key: smoke-$(openssl rand -hex 8)")
id=$(printf '%s' "$reply" | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')
for _ in $(seq 1 55); do
  reply=$(curl -fsS --max-time 5 "$base/api/jobs/$id" -H "Authorization: Bearer $ALICE")
  state=$(printf '%s' "$reply" | python3 -c 'import json,sys; print(json.load(sys.stdin)["state"])')
  echo "$id $state"
  case "$state" in
    done) exit 0 ;;
    failed) exit 1 ;;
  esac
  sleep 2
done
echo "Job $id timed out" >&2
exit 1
