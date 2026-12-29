#!/bin/sh
set -eu
cd "$(dirname "$0")"
export TAG=secure
# Build from current sources. The original image predates Redis.
sh start.sh
