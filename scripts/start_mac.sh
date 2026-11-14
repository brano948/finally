#!/usr/bin/env bash
# Build (if needed) and run the FinAlly container. Flags: --build, --open
set -euo pipefail
cd "$(dirname "$0")/.."

engine=docker
command -v docker >/dev/null || engine=podman

build=false; open=false
for arg in "$@"; do
  case "$arg" in
    --build) build=true ;;
    --open) open=true ;;
    *) echo "Unknown flag: $arg" >&2; exit 1 ;;
  esac
done

if $build || [ -z "$($engine images -q finally)" ]; then
  $engine build -t finally .
fi

$engine rm -f finally >/dev/null 2>&1 || true
$engine run -d --name finally -v finally-data:/app/db -p "127.0.0.1:${APP_PORT:-8000}:8000" --env-file .env finally >/dev/null

echo "FinAlly is running at http://127.0.0.1:${APP_PORT:-8000}"
if $open; then
  (open http://127.0.0.1:${APP_PORT:-8000} 2>/dev/null || xdg-open http://127.0.0.1:${APP_PORT:-8000} 2>/dev/null) || true
fi
