#!/usr/bin/env bash
# 构建 AbbeLadder 镜像
#   ./docker/build.sh                # -> abbeladder:latest
#   ./docker/build.sh abbeladder:v1  # 自定义 tag
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TAG="${1:-abbeladder:latest}"
LOG_DIR="$ROOT/runs/_build"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/build-$(date +%Y%m%d-%H%M%S).log"

echo "[build] context=$ROOT tag=$TAG log=$LOG"
docker build \
  -f "$ROOT/docker/Dockerfile" \
  -t "$TAG" \
  "$ROOT" 2>&1 | tee "$LOG"

echo "[build] done -> $TAG"
docker images "$TAG" --format '{{.Repository}}:{{.Tag}}  {{.Size}}'
