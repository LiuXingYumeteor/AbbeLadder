# AbbeLadder 实验环境
#
# 单镜像：conda(python3.11 + MEEP) + torch(CUDA 自带) + mini-swe-agent + harness
# 构建上下文 = 项目根目录：  docker build -f docker/Dockerfile -t abbeladder:latest .
FROM python:3.11-slim-bookworm

ARG DEBIAN_FRONTEND=noninteractive

LABEL org.opencontainers.image.title="abbeladder" \
      org.opencontainers.image.description="AbbeLadder super-resolution imaging benchmark environment"

# ------------------------------------------------------------------ 系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates curl bzip2 git build-essential procps vim less \
        libgomp1 libgl1 libglib2.0-0 libxrender1 libsm6 libxext6 \
    && rm -rf /var/lib/apt/lists/*

COPY docker/pip.conf /etc/pip.conf

# ------------------------------------------------------------------ micromamba
COPY --from=mambaorg/micromamba:2.10.0 /bin/micromamba /usr/local/bin/micromamba
RUN chmod +x /usr/local/bin/micromamba && micromamba --version

# conda 走清华镜像（anaconda.org 实测慢约 9 倍）
COPY docker/condarc /root/.condarc

ENV MAMBA_ROOT_PREFIX=/opt/mamba

# ------------------------------------------------------------------ conda 环境（MEEP 主力求解器）
COPY env/environment.yml /tmp/environment.yml
RUN micromamba create -y -p /opt/conda -f /tmp/environment.yml \
    && micromamba clean -t -y

ENV PATH=/opt/conda/bin:$PATH \
    CONDA_PREFIX=/opt/conda \
    MPLBACKEND=Agg \
    PYTHONUNBUFFERED=1 \
    IS_SANDBOX=1 \
    PYTHONDONTWRITEBYTECODE=1

# ------------------------------------------------------------------ python 栈
# 分两层：核心栈 / agent 栈。任一层失败都能立刻定位。
COPY env/requirements-core.txt /tmp/requirements-core.txt
RUN pip install --no-cache-dir -r /tmp/requirements-core.txt

COPY env/requirements-agent.txt /tmp/requirements-agent.txt
RUN pip install --no-cache-dir -r /tmp/requirements-agent.txt

COPY env/requirements-optics.txt /tmp/requirements-optics.txt
RUN pip install --no-cache-dir -r /tmp/requirements-optics.txt || \
    echo "[warn] optics extras failed to install (non-fatal)"

# ------------------------------------------------------------------ harness
COPY checks  /opt/abbeladder/checks
COPY harness /opt/abbeladder/harness

# ------------------------------------------------------------------ 构建期冒烟
RUN python - <<'PY'
import sys
import meep
import numpy
print(f"[build] python={sys.version.split()[0]} meep={meep.__version__} numpy={numpy.__version__}")
try:
    import torch
    print(f"[build] torch={torch.__version__} cuda_available={torch.cuda.is_available()}")
except Exception as e:  # noqa: BLE001
    print(f"[build][warn] torch import failed: {e}")
PY

ENV PYTHONPATH=/opt/abbeladder
WORKDIR /workspace
CMD ["/bin/bash"]
