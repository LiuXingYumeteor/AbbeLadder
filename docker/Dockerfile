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
# 构建期下载固定版本（官方 tarball 内路径为 bin/micromamba）。
# 不把 19MB 二进制放进 git：仓库保持 ~1MB，cloning 和 CI 都轻。
# 若目标网络访问 micro.mamba.pm 太慢，可预先下载后改用:
#   COPY docker/vendor/bin/micromamba /usr/local/bin/micromamba
ARG MICROMAMBA_TAG=latest
RUN curl -Ls -o /tmp/mm.tar.bz2 \
        "https://micro.mamba.pm/api/micromamba/linux-64/${MICROMAMBA_TAG}" \
 && mkdir -p /tmp/mm \
 && tar -xjf /tmp/mm.tar.bz2 -C /tmp/mm \
 && install -m 0755 /tmp/mm/bin/micromamba /usr/local/bin/micromamba \
 && rm -rf /tmp/mm /tmp/mm.tar.bz2 \
 && micromamba --version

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
COPY sim     /opt/abbeladder/sim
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

WORKDIR /workspace
CMD ["/bin/bash"]
