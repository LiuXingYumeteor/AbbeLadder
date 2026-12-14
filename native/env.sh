# AbbeLadder 原生环境激活（无 Docker 机器专用）
#   source native/env.sh
#
# 对应 docker/start.sh 容器里那一层环境变量：
#   MPLBACKEND=Agg   无 X 环境画图
#   PYTHONPATH       /opt/abbeladder 等价物（checks/ 在项目根）
#   TMPDIR           不写系统盘

ABBE_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/.." && pwd)"
export ABBE_ROOT
export PREFIX="${PREFIX:-/root/autodl-tmp/abbeladder-env}"
export PATH="$PREFIX/bin:$PATH"
export CONDA_PREFIX="$PREFIX"
export MAMBA_ROOT_PREFIX="${MAMBA_ROOT_PREFIX:-/root/autodl-tmp/.mamba}"

export MPLBACKEND=Agg
export PYTHONUNBUFFERED=1
export PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-8}"

export TMPDIR="${TMPDIR:-/root/autodl-tmp/tmp}"
export PIP_CACHE_DIR="${PIP_CACHE_DIR:-/root/autodl-tmp/.pipcache}"
mkdir -p "$TMPDIR" "$PIP_CACHE_DIR"

export PYTHONPATH="$ABBE_ROOT${PYTHONPATH:+:$PYTHONPATH}"
