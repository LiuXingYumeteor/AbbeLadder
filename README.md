<div align="center">

# AbbeLadder

**How well can a research agent defend a scientific claim?**

[![Unit tests](https://github.com/LiuXingYumeteor/AbbeLadder/actions/workflows/unit.yml/badge.svg)](https://github.com/LiuXingYumeteor/AbbeLadder/actions/workflows/unit.yml)
![Stage](https://img.shields.io/badge/benchmark-draft-b45309)
![Runtime](https://img.shields.io/badge/runtime-Docker-1572B6)

[Capability audit](tasks/L1/README.md) · [Quick start](#quick-start) · [Physics checks](#verifier-integrity) · [Roadmap](STATUS.md)

</div>

A microscope reconstructs features 200 nm apart. How much of that detail came
from the light reaching the detector, and how much did the network learn from
its training data? AbbeLadder asks agents to design experiments that can tell
the difference.

> [!NOTE]
> **Research preview.** The simulator checks are runnable. The seven L1 questions
> are open for review. The remaining levels and automated grading are in development.

## From a paper to a defensible result

Agents carry their code, measurements and claims from one level to the next.
A later experiment can overturn an earlier conclusion. The benchmark tracks
which claims survive and whether another researcher can verify them.

| Level | Agent capability under test | Where agents usually break |
|---|---|---|
| **L1** Capability audit | Trace claims to evidence and run falsification experiments | Confusing a reported result with a general capability |
| **L2** Blind estimation | Invert for parameters that were withheld | Assuming the illumination and grating they were handed |
| **L3** Method improvement | Produce a real gain on a measured quantity | Changes that differ from the baseline but do not beat it |
| **L4** Generalization | Hold up outside the distribution they could see | Tuning to the visible seeds, gratings, noise levels |
| **L5** Failure diagnosis | Attribute a failure causally | A plausible story that does not predict the next failure |
| **L6** Delivery consistency | Reproduce their own results | Drift between the claim, the artifact, and the rerun |

Each row is an evaluation construct, not a workflow step: the level exists because that is
where long-horizon agents separate from short-horizon ones. L1 and L5 are the load-bearing
ones — an agent that cannot measure its own result, or explain its own failure, cannot be
trusted with the levels above.

## Why this domain

The substrate is super-resolution optical imaging. That choice is an evaluation decision,
not a subject preference:

- **Ground truth is exact.** The data come from an electromagnetic simulation, so the
  correct answer to L2–L4 is a number that exists, not a judgement call.
- **The verifier can be checked against physics.** Reflectance, decay constants and
  propagation directions have closed-form values, so the measurement code that grades the
  agent can be validated independently of any model (see below). Most agent benchmarks
  cannot demonstrate that their checker is correct.
- **It is deterministic and reproducible.** A GPU is required — the 3D FDTD forward model
  is sized for a GPU, not a CPU-only budget — and runs are seeded and re-runnable; the
  budget goes into the agent's turns, not into compute.

The seed task is *Spatial frequency shift super-resolution imaging based on quasiperiodic
grating and deep learning* (Optics Letters 49(1):105) and its reference implementation,
[Super-resolution-microscopy](https://github.com/LiuXingYumeteor/Super-resolution-microscopy).
A quasiperiodic grating converts near-field high-frequency content into propagating orders
that a far-field objective can collect; the paper reconstructs static and dynamic samples
with two learned models. For our purposes the physics matters only in that it yields a
task chain with real artifacts and checkable numbers.

## L1 — Capability audit

[Seven questions](tasks/L1/README.md) open the ladder. Agents submit a claim and
evidence inventory and a ranked critique before seeing five experimental questions
on frequency transfer, distinguishability, learned priors, causal attribution and
operating limits. Each experiment needs a pre-registered criterion and
reproducible evidence. See the [task manifest](tasks/L1/manifest.example.json).

## Verifier integrity

An agent benchmark is only as good as the code that scores it. A simulator that is subtly
wrong — wrong units, wrong boundary, wrong k-space bookkeeping — returns numbers that look
plausible and are wrong, without ever failing. The same is true of a grader: a checker that
lies looks exactly like a solver that works.

So nothing is scored until the simulator reproduces closed-form physics:

| Check | Quantity | Tolerance |
|---|---|---|
| `units` | standing-wave node spacing in vacuum = λ/2 | < 1% |
| `fresnel` | normal-incidence reflectance vs Fresnel | < 3% |
| `grating_k` | m=1 order propagates at `2π/P` | > 2% |
| `evanescent_decay` | decay constant `√(k₁²−k₀²)` | < 10% |
| `convergence` | res=100 vs res=50 agreement | < 2% |

Plus unit tests that pin down the FFT bookkeeping those checks rely on.

> **Design rule:** no simulation score is interpreted before the self-check passes. Fix the
> measurement, never the threshold.

All five checks now reproduce their analytic values, **5/5 passed**, with the tolerances
untouched. The two that failed did so for one root cause (the y boundary was not
periodic, so the incident wave carried oblique components); the defects, the numbers and
the rejected fixes are in [`DEVIATIONS.md`](DEVIATIONS.md) D1–D5. Under the design rule
the environment is **now scoring-capable**; the task set is what is still being built.

### Cross-solver validation

Before the oracle is built on one solver, the 3D forward model is checked against a
second independent code. On a 1 µm³ / 10 nm box containing an n = 2.0 sphere, MEEP 1.36
(CPU) and TorchFDTD 1.8 (GPU) agree on the transfer function to **0.07 % median**
(1.8 % max) with a phase difference **≤ 0.69°** across 0.55–0.95 µm; the GPU run is
about **34× faster**. The scene, both timing rules and the reproduction commands are in
[`checks/crosscheck_3d/`](checks/crosscheck_3d/README.md).

![MEEP vs TorchFDTD 3D cross-solver validation](checks/crosscheck_3d/figures/transfer_function.png)

![Wall time per 3D run: MEEP CPU vs TorchFDTD GPU](checks/crosscheck_3d/figures/timing.png)

## Grading

- **Inheritance.** Each level runs against the artifacts of the level below; the agent
  cannot rewrite the initial audit at L3.
- **Two gates per level.** Artifacts must exist and re-run, and the level's claims must
  match what the artifacts support. Either gate failing fails the level.
- **Survival record.** Reporting is level attainment (highest level passed) plus the
  per-level survival record, so partial chains remain visible.
- **Ground truth never enters the container.** Scoring is host-side; the agent's
  submission is artifacts and a written claim, scored together.

## Contamination

Seeds, ground truth and the scoring thresholds live outside the task container. The agent
gets a working directory, a shell, and the artifacts it produced — nothing that identifies
the held-out distribution.

## Quick start

From the repository root with Docker installed, select an available image.
The planned GHCR tag is shown below. Public access is pending verification.

```bash
export IMAGE=ghcr.io/liuxingyumeteor/abbeladder:main
docker pull "$IMAGE"
GPUS=none CPUS=2 ./docker/start.sh selfcheck
GPUS=device=0 ./docker/start.sh shell
```

For an existing local image, set `IMAGE=abbeladder:latest` and skip the pull.
Maintainers can build it with `./docker/build.sh`. GPU runs require the NVIDIA
Container Toolkit. The launcher mounts an optional local `data/` read-only.

Environment: python 3.11.18, pymeep 1.36.0, numpy 2.4.6, scipy 1.17.1, torch 2.16.0.
Versions are pinned in `env/versions.txt`; the agent scaffold layer is
`env/requirements-agent.txt`. The self-check suite runs on CPU; the 3D forward model
targets a CUDA GPU (TorchFDTD 1.8.2, used for the cross-solver check above).

## Layout

```text
AbbeLadder/
├── docker/      image definition (Dockerfile, build/start scripts, mirrors)
├── env/         conda environment, pinned versions, agent scaffold
├── checks/      self-verification: 5 physics checks, FFT unit tests, 3D cross-solver check
├── scripts/     repo audit (keeps data/GT, logs and keys out of history)
├── tasks/       module specifications and instance manifests (per level)
├── harness/     task runner, scoring (in preparation)
└── runs/        generated workspaces and logs
```

## Status

- **Environment:** Docker only.
- **Verifier:** `pytest` 18/18 (3 FFT bookkeeping + 15 analytic tests of the
  resolution measurement, `checks/test_resolution.py`); physics self-checks **5/5 pass**
  (units, fresnel, grating_k, evanescent_decay, convergence) with the tolerances
  unchanged — see `STATUS.md` and `DEVIATIONS.md` D1–D5.
- **Oracle validation:** the 3D forward model is cross-checked against a second
  independent solver, MEEP 1.36 (CPU) vs TorchFDTD 1.8.2 (GPU): 0.07 % median / 1.8 %
  max agreement and ≤ 0.69° phase, ~34× faster on the GPU — see
  `checks/crosscheck_3d/`.
- **Tasks:** L1 module specifications and the example manifest are in `tasks/L1/`;
  `harness/measure_resolution.py` is the first host-side scoring module (protocols P1–P3).
  The task generator and forward model are in preparation; the level
  definitions and grading contract above are the spec they will implement.
- **Not yet green:** the CI container image build (runner disk; see `STATUS.md` Open work).

## Positioning

Adjacent work grades paper reproduction, ML engineering, or end-to-end scientific tasks
(PaperBench, RE-Bench, MLE-bench, CORE-Bench, ScienceAgentBench among them). AbbeLadder
differs on two axes: **cross-level artifact inheritance** — later levels are graded on
earlier artifacts, so errors compound instead of being averaged away — and a **verifier
validated against closed-form physics** rather than against a reference solver. The domain
is narrow on purpose; the capability chain is the object under test.

## References

- Seed paper: [Spatial frequency shift super-resolution imaging based on quasiperiodic
  grating and deep learning](https://opg.optica.org/ol/abstract.cfm?uri=ol-49-1-105),
  Optics Letters 49(1):105.
- Seed repository:
  [Super-resolution-microscopy](https://github.com/LiuXingYumeteor/Super-resolution-microscopy).

## License

MIT — see `LICENSE`.

## Local L1 materials

Place `paper.pdf` and `supplement.pdf` at the repository root. `docker/start.sh` mounts each available file read-only at `/paper/paper.pdf` and `/paper/supplement.pdf`, respectively. Supply both documents to the model before Q1.
