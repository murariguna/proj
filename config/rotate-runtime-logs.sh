#!/bin/sh
set -eu

PROJECT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
STATE="/var/tmp/uav-runtime-logrotate.state"
TMP_CONFIG="$(mktemp)"

trap 'rm -f "$TMP_CONFIG"' EXIT

sed "s|@PROJECT@|$PROJECT|g" \
    "$PROJECT/config/runtime-logrotate.conf" > "$TMP_CONFIG"

/usr/sbin/logrotate \
    -s "$STATE" \
    "$TMP_CONFIG"
