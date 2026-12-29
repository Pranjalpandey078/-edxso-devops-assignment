#!/bin/sh
set -eu
set -a
. ./.env
set +a
unset PROBE
export SECONDS_PER_JOB=30
temp=$(mktemp -d)
trap 'kill ${api:-} ${worker:-} 2>/dev/null || true' EXIT
for SLOTS in 10 25; do
    export SLOTS DB="$temp/$SLOTS.db"
    python app.py >"$temp/api$SLOTS" &
    api=$!
    sleep 1
    python worker.py >"$temp/worker$SLOTS" &
    worker=$!
    sleep 1
    locust -f tests/locustfile.py --headless -u 50 -r 50 -t 6s --host http://127.0.0.1:8080 >"$temp/out$SLOTS" 2>&1 &
    testpid=$!
    python tests/sample.py "$SLOTS"
    wait "$testpid"
    grep '^CREATE ' "$temp/out$SLOTS" > "evidence/http$SLOTS.txt"
    kill "$api" "$worker"
    wait "$api" || true
    wait "$worker" || true
    unset api worker
done
