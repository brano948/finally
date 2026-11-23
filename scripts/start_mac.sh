#!/usr/bin/env bash
# Build (if needed) and run FinAlly. Flags: --build (force rebuild), --open (open browser).
set -euo pipefail
cd "$(dirname "$0")/.."

BUILD=0; OPEN=0
for arg in "$@"; do
  case "$arg" in --build) BUILD=1 ;; --open) OPEN=1 ;; esac
done

[ -f .env ] || { echo "Missing .env: copy .env.example to .env first" >&2; exit 1; }

if [ "$BUILD" = 1 ] || ! podman image exists finally; then
  podman build -t finally .
fi

podman rm -f finally >/dev/null 2>&1 || true
podman run -d --name finally -p 127.0.0.1:8000:8000 -v finally-data:/app/db --env-file .env finally >/dev/null
echo "FinAlly is running at http://localhost:8000"
if [ "$OPEN" = 1 ]; then (open http://localhost:8000 || xdg-open http://localhost:8000) >/dev/null 2>&1 || true; fi
