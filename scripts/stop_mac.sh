#!/usr/bin/env bash
# Stop and remove the FinAlly container; the finally-data volume is kept.
engine=docker
command -v docker >/dev/null || engine=podman
$engine rm -f finally >/dev/null 2>&1 || true
echo "FinAlly stopped (volume finally-data kept)"
