#!/usr/bin/env bash
# 启动 AbbeLadder 容器
#
#   ./docker/start.sh shell            # 交互式开发环境
#   ./docker/start.sh selfcheck        # 跑环境自检（解析验签），返回码即结果
#   ./docker/start.sh run -- <cmd...>  # 在容器里跑任意命令
#
# 约定：
#   /workspace  可写，每次运行独立目录
#   /data       只读，实验数据（挂载自宿主机 data/）
#   /opt/abbeladder  只读，harness + 自检
# 数据走挂载，不打进镜像；GT 不入容器（判分在宿主侧做）。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE="${IMAGE:-abbeladder:latest}"
MODE="${1:-shell}"
shift || true

RUN_ID="${RUN_ID:-$(date +%Y%m%d-%H%M%S)-$$}"
RUN_DIR="$ROOT/runs/$RUN_ID"
mkdir -p "$RUN_DIR/workspace" "$RUN_DIR/logs"

DATA_MOUNT=()
if [ -d "$ROOT/data" ]; then
  DATA_MOUNT=(-v "$ROOT/data:/data:ro")
fi

common_args=(
  --rm
  --gpus all
  --shm-size=16g
  --cpus "$(nproc)"
  "${DATA_MOUNT[@]}"
  -v "$ROOT/checks:/opt/abbeladder/checks:ro"
  -v "$ROOT/sim:/opt/abbeladder/sim:ro"
  -v "$RUN_DIR/workspace:/workspace"
  -v "$RUN_DIR/logs:/logs"
  -w /workspace
  -e RUN_ID="$RUN_ID"
  "$IMAGE"
)

case "$MODE" in
  shell)
    echo "[start] interactive  run_id=$RUN_ID  dir=$RUN_DIR"
    exec docker run -it "${common_args[@]}" /bin/bash
    ;;
  selfcheck)
    echo "[start] selfcheck    run_id=$RUN_ID"
    docker run "${common_args[@]}" \
      python /opt/abbeladder/checks/selfcheck/run_all.py --json /logs/selfcheck.json
    ;;
  run)
    [ "${1:-}" = "--" ] && shift
    if [ $# -eq 0 ]; then echo "usage: start.sh run -- <cmd...>" >&2; exit 2; fi
    docker run "${common_args[@]}" "$@"
    ;;
  *)
    echo "unknown mode: $MODE" >&2
    exit 2
    ;;
esac
