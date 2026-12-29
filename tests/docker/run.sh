#!/usr/bin/env bash
# Usage: tests/docker/run.sh   (from anywhere; needs Docker)
# Builds and tests two images at the same time:
#   linux   bash 5, zsh and PowerShell 7
#   bash32  bash 3.2, the version macOS ships, with Terminal.app's 256 colors
set -euo pipefail
cd "$(dirname "$0")/../.."
logs="$(mktemp -d)"
trap 'rm -rf "$logs"' EXIT

check() {  # name, base image, extra docker run arguments...
  local name="$1" base="$2"; shift 2
  docker build -q -f tests/docker/Dockerfile --build-arg BASE="$base" -t "termi-anime-test:$name" . &&
    docker run --rm --init --network none "$@" "termi-anime-test:$name"
}

check linux mcr.microsoft.com/powershell:latest >"$logs/linux" 2>&1 & linux=$!
check bash32 bash:3.2 -e TERM_PROGRAM=Apple_Terminal >"$logs/bash32" 2>&1 & bash32=$!
status=0
wait "$linux" || status=1
wait "$bash32" || status=1
for name in linux bash32; do echo "=== $name"; cat "$logs/$name"; done
exit "$status"
