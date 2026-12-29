#!/bin/sh
set -eu
cd "$(dirname "$0")"
. ./.env
base=http://127.0.0.1:9090

# Docker can publish a port before the proxy accepts requests.
# Retry only read-only checks. Never resubmit a render on a transport error.
attempt=0
until curl -fsS --max-time 3 "$base/confirm" >/dev/null &&
      curl -fsS --max-time 3 "$base/ops" -H "Authorization: Bearer $OPS" >/dev/null
do
  attempt=$((attempt+1))
  if [ "$attempt" -ge 20 ]; then
    echo "Proxy or API not ready. Check edge and api logs." >&2
    exit 1
  fi
  sleep 2
done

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
