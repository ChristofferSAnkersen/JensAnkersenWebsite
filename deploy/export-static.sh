#!/usr/bin/env bash
# Build the site, run it locally, and export it as static files for Azure Static Web Apps.
# Usage: deploy/export-static.sh [out-dir]   (default: static-out)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$(realpath -m "${1:-$ROOT/static-out}")"
PUBLISH="$(mktemp -d)"
PORT=5080

dotnet publish "$ROOT/JensAnkersen" --configuration Release --output "$PUBLISH"

ASPNETCORE_ENVIRONMENT=Production ASPNETCORE_URLS="http://127.0.0.1:$PORT" \
  dotnet "$PUBLISH/JensAnkersen.dll" --contentRoot "$PUBLISH" &
APP_PID=$!
trap 'kill $APP_PID 2>/dev/null || true; rm -rf "$PUBLISH"' EXIT

for _ in $(seq 1 60); do
  curl -sf -o /dev/null "http://127.0.0.1:$PORT/" && break
  sleep 1
done

rm -rf "$OUT"
mkdir -p "$OUT"
cp -r "$PUBLISH/wwwroot/." "$OUT/"
cp "$ROOT/deploy/staticwebapp.config.json" "$OUT/"
python3 -I "$ROOT/deploy/export_static.py" "http://127.0.0.1:$PORT" "$OUT"
find "$OUT" \( -name "*.br" -o -name "*.gz" \) -delete  # Static Web Apps compresses on its own
