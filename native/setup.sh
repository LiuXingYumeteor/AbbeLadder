#!/usr/bin/env bash
# AbbeLadder 原生环境引导（无 Docker 机器专用）
#
# 本机是无特权容器：没有 docker daemon，CapEff 缺 CAP_SYS_ADMIN，
# 装不了 nvidia-container-toolkit，因此 docker/build.sh + start.sh 走不通。
# 这里用 micromamba 直接在数据盘建出与 Dockerfile 等价的环境。
#
#   ./native/setup.sh            # 建 conda 环境（幂等，已存在则跳过）
#   ./native/setup.sh --force    # 删掉重建
#
# 等价关系：
#   Dockerfile 的 apt 层      -> 宿主已有 gcc/g++/make（grcwa 编译用）
#   Dockerfile 的 conda 层    -> env/environment.yml -> $PREFIX
#   Dockerfile 的 pip 层      -> requirements-{core,agent,optics}.txt
#   COPY checks/ sim/ harness -> 直接放在项目根，PYTHONPATH 指过去
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PREFIX="${PREFIX:-/root/autodl-tmp/abbeladder-env}"
MAMBA_ROOT="${MAMBA_ROOT:-/root/autodl-tmp/.mamba}"
MM="$ROOT/docker/vendor/bin/micromamba"

export MAMBA_ROOT_PREFIX="$MAMBA_ROOT"
export MAMBA_NO_LOW_SPEED_LIMIT=1
export TMPDIR="${TMPDIR:-/root/autodl-tmp/tmp}"
export PIP_CACHE_DIR="${PIP_CACHE_DIR:-/root/autodl-tmp/.pipcache}"
mkdir -p "$TMPDIR" "$PIP_CACHE_DIR" "$MAMBA_ROOT"

if [ "${1:-}" = "--force" ] && [ -d "$PREFIX" ]; then
  echo "[setup] removing $PREFIX"
  rm -rf "$PREFIX"
fi

if [ ! -x "$PREFIX/bin/python" ]; then
  cp "$ROOT/docker/condarc" "$MAMBA_ROOT/.condarc"
  echo "[setup] creating conda env -> $PREFIX"
  "$MM" create -y -p "$PREFIX" -f "$ROOT/env/environment.yml"
  "$MM" clean -t -y || true
else
  echo "[setup] conda env already present: $PREFIX"
fi

export PATH="$PREFIX/bin:$PATH"
export CONDA_PREFIX="$PREFIX"
mkdir -p "$PREFIX/etc"
cp "$ROOT/docker/pip.conf" "$PREFIX/etc/pip.conf"
python -m pip config list 2>/dev/null || true

echo "[setup] pip: core"
python -m pip install --no-cache-dir -r "$ROOT/env/requirements-core.txt"

echo "[setup] pip: agent"
python -m pip install --no-cache-dir -r "$ROOT/env/requirements-agent.txt"

echo "[setup] pip: optics (non-fatal)"
python -m pip install --no-cache-dir -r "$ROOT/env/requirements-optics.txt" \
  || echo "[warn] optics extras failed to install (non-fatal)"

echo "[setup] smoke"
python - <<'PY'
import sys, meep, numpy
print(f"[setup] python={sys.version.split()[0]} meep={meep.__version__} numpy={numpy.__version__}")
try:
    import torch
    print(f"[setup] torch={torch.__version__} cuda_available={torch.cuda.is_available()}")
except Exception as e:  # noqa: BLE001
    print(f"[setup][warn] torch import failed: {e}")
PY

echo "[setup] done -> $PREFIX"
echo "        source $ROOT/native/env.sh   # 之后每个 shell 都先跑这一句"
