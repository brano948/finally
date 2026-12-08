#!/usr/bin/env bash
# Stop and remove the container; the finally-data volume is kept.
podman rm -f finally >/dev/null 2>&1 || true
echo "FinAlly stopped (data volume kept)"
