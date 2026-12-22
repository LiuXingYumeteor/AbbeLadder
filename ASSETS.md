# AbbeLadder 评测环境资产清单（Environment Assets）

> 本文件是评测环境资产（运行时、软件工具、脚本、验证基线、待建项）的单一事实来源。
> 每条资产有稳定 ID，后续可增（Add）、删（Retire）、改（Modify）、查（Query）。
>
> Last updated: 2026-12-22 · Maintainer: project owner · Repo: `github.com/LiuXingYumeteor/AbbeLadder`

## 0. 维护约定（CRUD）

| 操作 | 规则 |
|---|---|
| **增** | 在对应小节追加一行，分配同前缀的下一个 ID（`RT-`/`SW-`/`SC-`/`CK-`/`PL-`），状态填 `active` 或 `planned`。 |
| **删** | 不直接删行。把状态改为 `retired`，移到该小节末尾的 **Retired** 表，保留日期与原因。 |
| **改** | 直接改行内字段；版本、路径、挂载变化时同步更新 `Last verified` 列的日期。 |
| **查** | 按 ID 前缀检索：`grep '^| SW-' ASSETS.md`；按路径检索：`grep 'native/run.sh' ASSETS.md`；按状态检索：`grep 'planned' ASSETS.md`。 |

字段约定：`ID | 资产 | 路径 / 来源 | 版本 / 规格 | 作用 | 使用方 | 状态 | Last verified`

状态取值：`active`（已接入并生效）、`installed`（已安装、尚未接入）、`placeholder`（占位）、`planned`（待建）、`blocked`（被外部条件阻塞）、`retired`（已退役）。

改动后校验：只改文档不影响运行；改依赖/环境后跑 `./native/run.sh pytest`，涉及求解器或测量代码再跑 `./native/run.sh selfcheck` 并更新 §5 的数值与日期。

---

## 1. 运行时资产（RT）

| ID | 资产 | 路径 / 来源 | 版本 / 规格 | 作用 | 使用方 | 状态 | Last verified |
|---|---|---|---|---|---|---|---|
| RT-001 | Docker 评测镜像 | `docker/Dockerfile` → `abbeladder:latest` | 基础镜像 `python:3.11-slim-bookworm`；CI 推送 GHCR | 开源/发布/CI 使用的标准评测环境 | `docker/build.sh`、`docker/start.sh`、CI | active | 2026-12-14 |
| RT-002 | Native 等价环境 | `/root/autodl-tmp/abbeladder-env` | 7.8 GB；micromamba 安装 | 无 Docker 机器上的同构环境 | `native/env.sh`、`native/run.sh` | active | 2026-12-22 |
| RT-003 | micromamba | `docker/vendor/bin/micromamba`；根前缀 `/root/autodl-tmp/.mamba`（native）/ `/opt/mamba`（镜像） | 2.10.0 | 轻量 conda 包管理 | `native/setup.sh`、`docker/Dockerfile` | active | 2026-12-14 |
| RT-004 | 项目仓库 | `/root/autodl-tmp/AbbeLadder` | git `main`，19 MB | 代码、自检、任务与文档 | 全部 | active | 2026-12-22 |
| RT-005 | 可写工作区 | 容器 `/workspace` ← 宿主 `runs/<RUN_ID>/workspace` | 每次运行独立 | agent 做题目录 | `docker/start.sh`、`native/run.sh` | active | 2026-12-14 |
| RT-006 | 数据挂载 | 容器 `/data` ← 宿主 `data/` | 只读 | 实验数据（真值不入容器） | 评测运行时 | active（目录为空） | 2026-12-22 |
| RT-007 | 只读代码挂载 | 容器 `/opt/abbeladder/checks`、`/opt/abbeladder/sim`；镜像内 `COPY harness` | 只读 | 自检、仿真、评测代码 | `docker/start.sh` | active | 2026-12-14 |
| RT-008 | 日志目录 | 容器 `/logs` ← 宿主 `runs/<RUN_ID>/logs` | 可写 | 自检 JSON、运行日志 | `docker/start.sh` | active | 2026-12-14 |
| RT-009 | 运行时资源参数 | `docker/start.sh` | `--rm --gpus all --shm-size=16g --cpus $(nproc)`；`-w /workspace`；`RUN_ID` | 运行隔离与资源分配 | `docker/start.sh` | active | 2026-12-14 |
| RT-010 | 宿主硬件 | 本机 | 8 vCPU；1.0 TiB RAM；NVIDIA RTX 6000D 85.6 GB（CUDA 可用）；系统盘 30 GB（剩 17 GB）；数据盘 50 GB（剩 41 GB） | 运行环境 | — | active | 2026-12-22 |
| RT-011 | 镜像环境变量 | `docker/Dockerfile` | `MAMBA_ROOT_PREFIX=/opt/mamba`、`PATH=/opt/conda/bin:$PATH`、`CONDA_PREFIX=/opt/conda`、`MPLBACKEND=Agg`、`PYTHONUNBUFFERED=1`、`IS_SANDBOX=1`、`PYTHONDONTWRITEBYTECODE=1` | 镜像内运行时配置 | 容器内进程 | active | 2026-12-14 |
| RT-012 | Native 环境变量 | `native/env.sh` | `ABBE_ROOT`、`PREFIX`、`PATH`、`CONDA_PREFIX`、`MAMBA_ROOT_PREFIX`、`MPLBACKEND=Agg`、`PYTHONUNBUFFERED`、`PYTHONDONTWRITEBYTECODE`、`OMP_NUM_THREADS=8`、`TMPDIR`/`PIP_CACHE_DIR`（数据盘）、`PYTHONPATH` | Native 运行时配置 | `native/run.sh` | active | 2026-12-14 |
| RT-013 | 数据盘缓存 | `/root/autodl-tmp/.pipcache`、`/root/autodl-tmp/tmp`、`/root/autodl-tmp/.mamba` | — | 避免写满 30 GB 系统盘 | `native/env.sh`、`native/setup.sh` | active | 2026-12-14 |
| RT-014 | 参考实现仓库（种子论文） | `/root/autodl-tmp/ref/Super-resolution-microscopy` | git `edabdae`（浅克隆） | L0 基线/任务设计参考，不入评测镜像 | 任务设计者 | active | 2026-12-22 |
| RT-015 | 种子论文资料 | `/root/autodl-tmp/ref/seed-paper` | 作者稿 PDF（4 页，OT 49:105–108）+ 抽取文本 + 4 张图；补充材料 PDF（11 页，含全套网络代码）；摘要页、`metadata.json`、Crossref 25 条参考文献 | 首个种子（OL 49:105）的 L0 设计依据；不入评测镜像 | 任务设计者 | active | 2026-12-22 |
| RT-016 | 宿主侧私有审计区 | `/root/autodl-tmp/AbbeLadder-private/` | 含 `audit/seed-paper-resolution-audit.md`（种子论文分辨率审计 + L1 答案键草稿） | L1 题目设计依据；**禁止入库/入容器**（含答案） | 任务设计者 | active | 2026-12-22 |

---

## 2. 软件工具（SW）

| ID | 资产 | 路径 / 来源 | 版本 | 作用 | 使用方 | 状态 | Last verified |
|---|---|---|---|---|---|---|---|
| SW-001 | **pymeep / MEEP** | conda-forge（`/root/autodl-tmp/abbeladder-env`） | 1.36.0（build `nompi_py311h17b0aba_100`） | **主力 FDTD 电磁求解器**：2D TE（Ez）、PML、周期 y（`k_point=0`）、DFT 场与通量监视器 | `checks/lib/meep_checks.py`、5 项自检、`sim/`（待建） | active | 2026-12-22 |
| SW-002 | **numpy** | conda-forge | 2.4.6 | **k 空间分析**：y 剖面 FFT、空间谱峰值、DFT 复场对数拟合、数组记账 | `meep_checks.py`、自检、`test_lib.py` | active | 2026-12-22 |
| SW-003 | scipy | conda-forge | 1.17.1 | 拟合、优化、插值、统计（任务层参数反演） | `harness/`（待建） | active | 2026-12-22 |
| SW-004 | **miepython** | pip（`requirements-optics.txt`） | 3.4.0 | **Mie 散射解析解**，独立解析交叉验证层 | 预留：散射解析对照 | installed（未接入） | 2026-12-22 |
| SW-005 | **grcwa** | pip（`requirements-optics.txt`） | 0.1.2 | **严格耦合波分析（RCWA）**，光栅衍射/级次独立对照 | 预留：光栅解析对照 | installed（未接入） | 2026-12-22 |
| SW-006 | torch | pip（`requirements-core.txt`） | 2.15.0 | 深度学习重建与训练（CUDA 可用） | 任务层 / agent 方法 | installed | 2026-12-22 |
| SW-007 | torchvision | pip（`requirements-core.txt`） | 0.29.2 | 图像模型与变换 | 任务层 | installed | 2026-12-22 |
| SW-008 | matplotlib | conda + pip | 3.11.2 | 重建图、谱图、报告图（`MPLBACKEND=Agg`） | 分析脚本 | installed | 2026-12-22 |
| SW-009 | h5py | conda-forge | 3.16.0 | HDF5 数据/产物存储 | 任务层 | installed | 2026-12-22 |
| SW-010 | pandas | conda-forge | 3.1.2 | 结果表与统计 | 任务层 | installed | 2026-12-22 |
| SW-011 | scikit-image | conda-forge | 0.26.0 | 图像指标（SSIM 等） | 任务层判分 | installed | 2026-12-22 |
| SW-012 | pytest | conda-forge | 9.2.0 | 单元测试与 harness 测试 | `checks/test_lib.py`、CI | active | 2026-12-22 |
| SW-013 | mini-swe-agent | pip（`requirements-agent.txt`） | 2.4.6 | agent 脚手架 | 评测时驱动待测 agent | installed（未接入） | 2026-12-22 |
| SW-014 | litellm | pip（`requirements-agent.txt`） | 1.113.4 | LLM API 接入层 | agent 脚手架 | installed（未接入） | 2026-12-22 |
| SW-015 | Python | conda-forge | 3.11.18 | 运行时 | 全部 | active | 2026-12-22 |
| SW-016 | 系统依赖 | `docker/Dockerfile` apt 层 | `ca-certificates curl bzip2 git build-essential procps vim less libgomp1 libgl1 libglib2.0-0 libxrender1 libsm6 libxext6` | 编译（grcwa 需 gcc/g++/make）与运行库 | 镜像 | active | 2026-12-14 |
| SW-018 | **TorchFDTD** | 独立 venv `/root/autodl-tmp/torchfdtd-env`（复用 abbeladder-env 的 torch 2.15.0+cu132） | 1.8.2（PyPI） | **GPU 3D FDTD 候选求解器**：PyTorch CUDA 内核（未装 CuPy，走 torch 内核），3D Yee 网格、PML、Drude/Lorentz 色散、DFT 监视器 | `sim/` 3D oracle（待建） | installed（已与 MEEP 交叉验证） | 2026-12-22 |
| SW-017 | OpenCV | 未安装 | — | 参考仓库的图像/视频预处理脚本使用 `cv2`，当前评测链路不需要 | — | 未安装 | 2026-12-22 |

---

## 3. 脚本与配置文件（SC）

| ID | 脚本 / 文件 | 作用 | 使用方 | 状态 | Last verified |
|---|---|---|---|---|---|
| SC-001 | `native/setup.sh` | 无 Docker 建环境：micromamba 分阶段装 `python=3.11+pymeep` → 数值栈 → pip 层；幂等；数据盘路径；`--override-channels -c conda-forge` | 环境构建 | active | 2026-12-14 |
| SC-002 | `native/env.sh` | 激活 Native 环境并设置运行时环境变量（见 RT-012） | `native/run.sh`、`native/setup.sh` | active | 2026-12-14 |
| SC-003 | `native/run.sh` | Native 运行入口：`selfcheck / pytest / shell / run -- <cmd>` | 开发/验收 | active | 2026-12-14 |
| SC-004 | `docker/Dockerfile` | 镜像定义：apt 依赖 → micromamba → conda 环境 → pip 三层 → 拷贝 `checks/ sim/ harness/` → 构建期冒烟 | 镜像构建 | active | 2026-12-14 |
| SC-005 | `docker/build.sh` | 构建镜像并落日志到 `runs/_build/` | 本地/CI | active | 2026-12-14 |
| SC-006 | `docker/start.sh` | 容器运行入口：挂载与资源参数（RT-005..009），模式 `shell / selfcheck / run` | 评测/验收 | active | 2026-12-14 |
| SC-007 | `env/environment.yml` | conda 层依赖：python 3.11、pymeep、numpy、scipy、matplotlib、h5py、pandas、scikit-image、pytest | `native/setup.sh`、镜像 | active | 2026-12-14 |
| SC-008 | `env/requirements-core.txt` | pip 核心层：torch、torchvision、matplotlib | 镜像 / native | active | 2026-12-14 |
| SC-009 | `env/requirements-optics.txt` | 可选光学交叉验证层：grcwa、miepython（失败不阻断构建） | 镜像 / native | active | 2026-12-14 |
| SC-010 | `env/requirements-agent.txt` | agent 脚手架层：mini-swe-agent、litellm | 镜像 / native | active | 2026-12-14 |
| SC-011 | `env/versions.txt` | 版本锁定记录（micromamba list + pip freeze），由 `make versions` 生成 | 复现有据 | active | 2026-12-14 |
| SC-012 | `Makefile` | 常用任务：`env / check / selfcheck / image / audit / versions / clean` | 开发/CI | active | 2026-12-14 |
| SC-013 | `checks/lib/meep_checks.py` | 自检共用测量库：`get_ez_xy`、`profile_at_x`、`spectrum_y`、`amp_at`、`measure_fresnel_flux` | 全部自检、`test_lib.py` | active | 2026-12-14 |
| SC-014 | `checks/test_lib.py` | 3 个 FFT 记账单元测试（已知 `k_y`、`m=0` 保留、指数衰减拟合） | `make check`、CI | active | 2026-12-14 |
| SC-015 | `checks/selfcheck/run_all.py` | 自检编排：依次跑 5 项，输出 JSON、耗时、返回码 | `make selfcheck`、`docker/start.sh`、CI | active | 2026-12-14 |
| SC-016 | `checks/selfcheck/_README.py` | 自检模块的输出契约说明（`run() -> {name, passed, metric, tolerance, detail}`） | 文档 | active | 2026-12-14 |
| SC-017 | `checks/selfcheck/check_units.py` | 验签 1：真空驻波节点间距 = λ/2，标定归一化单位（λ=1/f），容差 1% | `run_all.py` | active | 2026-12-14 |
| SC-018 | `checks/selfcheck/check_fresnel.py` | 验签 2：半空间正入射反射率 vs Fresnel，两趟通量法，容差 3% | `run_all.py` | active | 2026-12-14 |
| SC-019 | `checks/selfcheck/check_grating_k.py` | 验签 3：光栅 m=1 级落点 `k_y=2π/P`，幅度比 > 2% | `run_all.py` | active | 2026-12-14 |
| SC-020 | `checks/selfcheck/check_evanescent_decay.py` | 验签 4：`α=√(k₁²−k₀²)`；21 个 x 平面 DFT 复场拟合 `ln|a1(x)|`，容差 10% | `run_all.py` | active | 2026-12-14 |
| SC-021 | `checks/selfcheck/check_convergence.py` | 验签 5：res=50 vs res=100 一致（<2%）且贴近解析解 | `run_all.py` | active | 2026-12-14 |
| SC-022 | `scripts/audit_repo.sh` | 提交前审计：阻止 `data/` 真值、`runs/`、日志、密钥、>50 MB 文件入库 | 提交前 | active | 2026-12-14 |
| SC-023 | `.github/workflows/unit.yml` | CI 快速测试：`pytest checks/test_lib.py` | GitHub Actions | active | 2026-12-14 |
| SC-024 | `.github/workflows/image.yml` | CI 镜像：build → 容器内 pytest + 5 项自检 → 非 PR 推 GHCR | GitHub Actions | blocked（构建磁盘问题，见 PL-007） | 2026-12-14 |
| SC-025 | `docker/condarc` | conda 镜像源配置（清华 channel_alias） | 镜像构建 | active | 2026-12-14 |
| SC-026 | `docker/pip.conf` | pip 镜像源配置（清华） | 镜像构建 | active | 2026-12-14 |
| SC-027 | `DEVIATIONS.md` | 与 `BUILD.md` 的偏差、已知缺陷及修复证据（D1–D5） | 维护 | active | 2026-12-14 |
| SC-028 | `STATUS.md` | 项目单点状态：已完成 / 已验证 / 待办/流程 | 维护 | active | 2026-12-14 |
| SC-029 | `README.md` | benchmark 定位、7 级阶梯、评分契约、快速开始 | 对外 | active | 2026-12-14 |
| SC-030 | `ASSETS.md` | 本文件：评测环境资产清单（CRUD） | 维护 | active | 2026-12-22 |
| SC-031 | `tasks/README.md` | 任务生成模型：instance = (level, module, seed, variant)；数量由 manifest 决定，不写死；实例目录 public/private 约定 | 任务设计 | active | 2026-12-22 |
| SC-032 | `tasks/L1/README.md` | L1 分辨率校准题目规格：5 个 module、输入、输出、P1–P3 协议、两道判分门、反污染 | 任务设计/判分 | active | 2026-12-22 |
| SC-033 | `tasks/L1/manifest.example.json` | L1 实例清单示例：pilot（1 seed × 5 modules = 5）与 pool（5 seeds × 5 = 25） | `tasks/generate.py`（待建） | active | 2026-12-22 |
| SC-034 | `harness/measure_resolution.py` | L1 宿主侧参考测量：P1 双点谷峰比/阶梯插值、P2 条纹矩形⊗高斯 FWHM、P3 PSF 径向 MTF 截断 | 判分 | active | 2026-12-22 |
| SC-035 | `checks/test_resolution.py` | 上述测量的解析验证（双高斯闭式、Gaussian PSF 的 OTF 闭式、矩形⊗高斯闭式、边界/非法输入），15 用例 | `./native/run.sh pytest`、CI | active | 2026-12-22 |
| SC-036 | `tasks/capability-audit/README.md` + `manifest.example.json` | Part 1 能力审计（未冻版）：Q1–Q2 题面、F1–F5 探针说明、统一 `verdict.json` 契约；不含答案锚点 | 题目设计 | active（draft） | 2026-12-22 |

---

## 4. 验证基线（CK）

5 项物理自检 + 单元测试，是评测环境的验收闸门。**自检不过，任何仿真分数都不解释；只修测量，不放松阈值。**

| ID | 检查 | 物理量 | 容差 | 参考实测（n₂=2.45） | 状态 |
|---|---|---|---|---|---|
| CK-001 | `units` | 真空驻波节点间距 = λ/2 | < 1% | λ = 2.0131（0.65% 误差） | pass |
| CK-002 | `fresnel` | 半空间反射率 vs `((1−n)/(1+n))²` | < 3% | R = 0.17666 vs 0.17664（0.011%） | pass |
| CK-003 | `grating_k` | m=1 级 `k_y = 2π/P` | 幅度比 > 2% | k₁/k₀ = 0.667，ratio = 2.99 | pass |
| CK-004 | `evanescent_decay` | `α = √(k₁²−k₀²)` | < 10% | 4.188 vs 4.189（0.02%） | pass |
| CK-005 | `convergence` | res=50 vs res=100 | Δ < 2% | ΔR = 1e-5，bias 0.003% | pass |
| CK-006 | `pytest checks/test_lib.py` | FFT 记账 | 3/3 | 3 passed（0.25 s） | pass |
| CK-008 | `pytest checks/test_resolution.py` | 分辨率测量解析真值 | 15/15 | 15 passed（0.37 s）；与 `test_lib.py` 合计 18 passed | pass |
| CK-007 | 自检总耗时（本机） | — | — | 5/5，约 200 s | pass |

关键缺陷档案（引用 `DEVIATIONS.md`）：

| ID | 缺陷 | 根因 | 状态 |
|---|---|---|---|
| CK-101 | D1/D2：evanescent 符号错、Fresnel 偏高 13.6% | D4：无 PML 方向未设 `k_point`，源两端锥化激发斜向 `k_y` | resolved（2026-12-14） |
| CK-102 | D4 验证：`k_point=Vector3(0,0,0)` 后 y 均匀性 1.7e-16；半空间 R 对 n=1.5/2/2.45/3.0 与 Fresnel 0.01% 内吻合 | — | resolved |
| CK-103 | `units` 与 `grating_k` 仍未加 `k_point`，带 ~1% 污染 | 同上机制 | open（按需收紧，见 STATUS） |

---

## 5. 待建资产（PL）

| ID | 资产 | 说明 | 依赖 | 状态 |
|---|---|---|---|---|
| PL-001 | `sim/` 物理 oracle 与 phantom 生成器 | 准周期光栅 SFS 前向模型、点对/线对/随机发射体、真值生成 | SW-001/SW-002 | planned |
| PL-002 | `harness/` 任务运行器与宿主侧判分器 | 任务物化、链式继承、重跑校验、声明-产物一致性、隐藏真值判分 | PL-001 | planned |
| PL-003 | 任务生成器 `tasks/generate.py` 与实例清单 | instance = (level, module, seed, variant)；数量由 manifest 决定（pilot 1×5；pool 示例 5×5），不写死 30；L0 为种子基线产物 | PL-001/PL-002 | planned（L1 规格与示例 manifest 已建，见 SC-032/SC-033） |
| PL-004 | `data/` 种子与真值分层 | `data/seeds/<id>/public`（只读入容器）与 `private`（宿主侧真值） | PL-003 | planned |
| PL-005 | 参考实现（baseline + L1–L6 solver） | 证明每道题可解、判分器可被参考解通过 | PL-003 | planned |
| PL-006 | `docker/start.sh` 的 `task` 模式与 harness 挂载 | 面向 agent 的评测运行入口 | PL-002 | planned |
| PL-007 | CI image 构建磁盘修复 | 在 buildx 前释放 runner 磁盘（见 STATUS Open work） | — | blocked |
| PL-008 | 收紧 `units` / `grating_k` 的 `k_point` | 仅当任务精度需要时 | — | planned |
| PL-009 | `DESIGN.md`（评测方案） | 7 级定义、30 题契约、评分与防污染规则 | — | planned |
| PL-010 | miepython / grcwa 独立解析交叉验证 | 散射与光栅的独立解析对照（当前仅安装） | SW-004/SW-005 | planned |
| PL-011 | 3D GPU FDTD oracle（TorchFDTD）与网格收敛检查 | 准周期光栅 3D 前向模型；10 nm 均匀/渐变网格 vs 5 nm 收敛；2 nm 仅限局部细化 | SW-018、SW-001 | planned |

---

## 6. 变更记录（Changelog）

| 日期 | 变更 | 说明 |
|---|---|---|
| 2026-12-22 | 新建 `ASSETS.md` | 初始化评测环境资产清单：运行时、软件、脚本、验证基线、待建项 |
| 2026-12-22 | 新增 RT-015 | 种子论文资料归档于 `/root/autodl-tmp/ref/seed-paper`；作者稿由用户提供（Optica 正文为订阅闭源） |
| 2026-12-22 | 新增 SW-018 / PL-011 | 安装并交叉验证 TorchFDTD 1.8.2（GPU 3D FDTD）：1 µm³ @10 nm 与 MEEP 3D 传递函数中位差 0.07%（0.55–0.95 µm），约 30× 加速 |
| 2026-12-22 | 新增 RT-016 / SC-031..035 / CK-008；改 PL-003 | L1 分辨率校准：任务生成模型 + L1 规格 + 示例 manifest；`harness/measure_resolution.py` 与 15 个解析单测；种子论文分辨率审计存宿主侧私有区 |
| 2026-12-22 | 新增 SC-036 | Part 1 能力审计未冻版入库：`tasks/capability-audit/`（Q1–Q2 + F1–F5；答案锚点仍在宿主侧） |
