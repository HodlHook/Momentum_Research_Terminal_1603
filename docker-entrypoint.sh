#!/bin/sh
set -eu

mkdir -p /app/data /app/reports/ui_live /app/hl-screener/hl_out

if [ ! -f /app/data/.qualla-seeded ]; then
    cp -a /app/seed-data/. /app/data/
    touch /app/data/.qualla-seeded
fi

exec python -m qualla.cli ui --host 0.0.0.0 --port "${PORT:-10000}"
