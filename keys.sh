#!/bin/sh
set -eu
umask 077
for key in ALICE BOB OPS PROBE; do
    if ! grep -q "^$key=" .env 2>/dev/null; then
        value=$(openssl rand -hex 24)
        printf '%s=%s\n' "$key" "$value" >> .env
    fi
done
