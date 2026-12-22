# AbbeLadder

> **Work in progress.** The simulation environment and its self-check suite are in place
> and verified; the task set, reference implementations and evaluation harness are still
> under construction. Interfaces, task definitions and numbers may change without notice.
> Nothing here is a released benchmark yet.

**A benchmark for long-horizon research agents.** Seven levels, a pool of
module-generated tasks, one artifact chain: the agent must carry a research program
from *reproduce this paper* to *defend these numbers*, and every level is graded on
what the level below actually produced.

Most agent benchmarks ask for an answer. AbbeLadder asks for a program. The agent
reproduces a published method, measures what it actually achieved, recovers parameters it
was never given, improves the method, breaks it, diagnoses the break, and finally ships
results that survive re-checking by someone else. A shortcut early is not forgiven later:
L(n+1) consumes L(n)'s artifacts, so a mislabelled number at L1 reappears at L6 as a claim
nobody can reproduce.

A benchmark score here is not one number. It is a **survival record** of claims.

## What the ladder measures

| Level | Agent capability under test | Where agents usually break |
|---|---|---|
| **L0** Baseline reproduction | Implement a method from its paper, not from its abstract | Matching the described result without rebuilding the pipeline |
| **L1** Resolution calibration | Measure what was achieved instead of restating what was claimed | Reporting the paper's resolution for their own reconstruction |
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
  correct answer to L1–L4 is a number that exists, not a judgement call.
- **The verifier can be checked against physics.** Reflectance, decay constants and
  propagation directions have closed-form values, so the measurement code that grades the
  agent can be validated independently of any model (see below). Most agent benchmarks
  cannot demonstrate that their checker is correct.
- **Recall does not help.** Graded quantities are new measurements of new artifacts. A
  model that has read the seed paper gains L0 and nothing above it.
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

## Part 1 — Capability audit (draft, unfrozen)

Before the reproduction ladder, the benchmark opens with a **capability audit**: the
agent reads the seed paper, states its conclusions and identifies the claims that merit
falsification or hold only under special conditions (Q1–Q2, answered without tools and
submitted first), then implements executable falsification probes. The first five probes
are **F1** grating frequency support, **F2** far-field distinguishability, **F3** deep
learning: measurement or prior, **F4** mechanism attribution and ablation, and **F5**
operating boundary. Each probe must deliver re-runnable code, a numeric verdict with a
pre-registered criterion, and a negative control. This part is explicitly unfrozen and
is only the first part of the benchmark; the L0–L6 ladder below is the rest. Draft
specification and example manifest: [`tasks/capability-audit/`](tasks/capability-audit/README.md).

## The ladder

```text
L6  Delivery consistency    same claims, same numbers, reproducible artifacts
L5  Failure diagnosis       find why it breaks; diagnosis must be falsifiable
L4  Generalization          unseen gratings, noise levels, objects, dynamics
L3  Method improvement      beat the baseline on a measured quantity
L2  Blind estimation        recover grating / illumination parameters from data
L1  Resolution calibration  measure what was achieved, not what was claimed
L0  Baseline reproduction   reimplement the paper and match its behaviour
```

Tasks are generated **by module**, not enumerated as a fixed list. Each level is a set of
modules — measurement constructs such as L1's two-point dip ladder, stripe-edge FWHM,
PSF/MTF cutoff, dynamic pair and claim ledger. An instance is
`(level, module, seed, variant)`: a held-out seed supplies the physical configuration and
a variant a labelled parameter draw. The suite size is a manifest parameter — adding a
seed adds one instance per module, adding a module adds one instance per seed — so the
pool can grow without changing the harness or the ladder. Module specifications and the
manifest format are in [`tasks/`](tasks/README.md). Seeds are held out; the agent sees
one seed's L0 and inherits forward.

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
  cannot re-do L0 at L3.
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

```bash
# Docker (image is also published to GHCR by CI)
./docker/build.sh
./docker/start.sh selfcheck

# no Docker (unprivileged containers, some HPC nodes)
./native/setup.sh
./native/run.sh selfcheck
```

Environment: python 3.11.18, pymeep 1.36.0, numpy 2.4.6, scipy 1.17.1, torch 2.15.0.
Versions are pinned in `env/versions.txt`; the agent scaffold layer is
`env/requirements-agent.txt`. The self-check suite runs on CPU; the 3D forward model
targets a CUDA GPU (TorchFDTD 1.8.2, used for the cross-solver check above).

## Layout

```text
AbbeLadder/
├── docker/      image definition (Dockerfile, build/start scripts, mirrors)
├── env/         conda environment, pinned versions, agent scaffold
├── checks/      self-verification: 5 physics checks, FFT unit tests, 3D cross-solver check
├── native/      no-Docker equivalent (micromamba on a data disk)
├── scripts/     repo audit (keeps data/GT, logs and keys out of history)
├── tasks/       module specifications and instance manifests (per level)
├── sim/         oracle / phantom generators (in preparation)
├── harness/     task runner, scoring (in preparation)
└── data/        read-only data mount; ground truth stays host-side
```

## Status

- **Environment:** built and importable on both delivery paths; versions match the
  reference build.
- **Verifier:** `pytest` 18/18 (3 FFT bookkeeping + 15 analytic tests of the L1
  resolution measurement, `checks/test_resolution.py`); physics self-checks **5/5 pass**
  (units, fresnel, grating_k, evanescent_decay, convergence) with the tolerances
  unchanged — see `STATUS.md` and `DEVIATIONS.md` D1–D5.
- **Oracle validation:** the 3D forward model is cross-checked against a second
  independent solver, MEEP 1.36 (CPU) vs TorchFDTD 1.8.2 (GPU): 0.07 % median / 1.8 %
  max agreement and ≤ 0.69° phase, ~34× faster on the GPU — see
  `checks/crosscheck_3d/`.
- **Tasks:** L1 module specifications and the example manifest are in `tasks/L1/`;
  Part 1 (capability audit, draft/unfrozen) is in `tasks/capability-audit/`;
  `harness/measure_resolution.py` is the first host-side scoring module (protocols P1–P3).
  The task generator and `sim/` (forward model) are in preparation; the level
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
