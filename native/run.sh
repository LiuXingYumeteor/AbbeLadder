#!/usr/bin/env bash
# AbbeLadder 原生运行入口（等价于 docker/start.sh，无 Docker 机器专用）
#
#   ./native/run.sh selfcheck        # 跑 5 项环境自检，返回码即结果
#   ./native/run.sh pytest           # 检查器单元测试（FFT 记账 + 分辨率测量）
#   ./native/run.sh shell            # 进入环境（bash）
#   ./native/run.sh run -- <cmd...>  # 在环境里跑任意命令
#
# 约定与容器版一致：
#   $ABBE_ROOT/runs/<RUN_ID>/workspace  可写工作区
#   $ABBE_ROOT/runs/<RUN_ID>/logs       日志
#   $ABBE_ROOT/data                     只读数据（bind 挂载的等价物）
#   checks/ sim/ 直接来自项目根（等价于 /opt/abbeladder 只读挂载）
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck disable=SC1091
source "$ROOT/native/env.sh"

MODE="${1:-shell}"
shift || true

RUN_ID="${RUN_ID:-$(date +%Y%m%d-%H%M%S)-$$}"
RUN_DIR="$ROOT/runs/$RUN_ID"
mkdir -p "$RUN_DIR/workspace" "$RUN_DIR/logs"
export RUN_ID

case "$MODE" in
  shell)
    echo "[run] interactive  run_id=$RUN_ID  dir=$RUN_DIR"
    cd "$RUN_DIR/workspace"
    exec "${SHELL:-/bin/bash}"
    ;;
  selfcheck)
    echo "[run] selfcheck    run_id=$RUN_ID"
    cd "$ROOT"
    exec python checks/selfcheck/run_all.py --json "$RUN_DIR/logs/selfcheck.json"
    ;;
  pytest)
    echo "[run] pytest       run_id=$RUN_ID"
    cd "$ROOT"
    exec python -m pytest checks/test_lib.py checks/test_resolution.py -q
    ;;
  run)
    [ "${1:-}" = "--" ] && shift
    if [ $# -eq 0 ]; then echo "usage: run.sh run -- <cmd...>" >&2; exit 2; fi
    cd "$RUN_DIR/workspace"
    exec "$@"
    ;;
  *)
    echo "unknown mode: $MODE" >&2
    exit 2
    ;;
esac
