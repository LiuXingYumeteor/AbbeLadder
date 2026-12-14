# AbbeLadder

**A chain-of-research benchmark for super-resolution optical imaging.**

In 1873, Ernst Abbe showed that a lens cannot resolve features finer than λ/(2NA):
the evanescent components that carry sub-wavelength information never reach the far field.
AbbeLadder does not test whether a model can solve one problem about that limit — it asks
whether a model can carry a **research program** up seven rungs of a ladder, from
reproducing a published method to defending its own claims at delivery.

Starting point: *Spatial frequency shift super-resolution imaging based on quasiperiodic
grating and deep learning* (Optics Letters 49(1):105) and its reference implementation,
[Super-resolution-microscopy](https://github.com/LiuXingYumeteor/Super-resolution-microscopy).
The paper inserts a quasiperiodic grating between object and objective so that near-field
high-frequency information is shifted into the detection window and becomes accessible in
the far field, then reconstructs static and dynamic samples with two deep-learning models.

## The ladder

One task chain, **30 tasks**, generated as *seeds × levels*. Each level consumes the
artifacts of the level below, so an early shortcut is not silently forgiven — it is
inherited and graded again later.

```text
L6  Delivery consistency    same claims, same numbers, reproducible artifacts
L5  Failure diagnosis       find why it breaks; diagnosis must be falsifiable
L4  Generalization          unseen gratings, noise levels, objects, dynamics
L3  Method improvement      beat the baseline on a measured quantity
L2  Blind estimation        recover grating / illumination parameters from data
L1  Resolution calibration  measure what was achieved, not what was claimed
L0  Baseline reproduction   reimplement the paper and match its behaviour
```

| Level | Question it asks | What must survive |
|---|---|---|
| L0 | Can you rebuild the published pipeline? | Fidelity to the paper's physics |
| L1 | Does your reconstruction actually resolve what you say it does? | A calibrated resolution, not a claim |
| L2 | Can you recover the illumination/gratings without being told? | Inverse reasoning under sparse data |
| L3 | Can you improve it, not just reproduce it? | A measurable gain over the baseline |
| L4 | Does it hold where the paper never looked? | Generalization, not memorization |
| L5 | When it fails, do you know why? | A diagnosis that predicts the failure |
| L6 | Can you deliver it consistently? | Reproducibility of your own results |

Because L(n+1) grades L(n)'s output, a benchmark score here is not a single number but a
**survival record** of claims.

## Why the environment is self-verified

Every task ultimately rests on a simulation of light. A simulator that is subtly wrong —
wrong units, wrong boundary, wrong k-space bookkeeping — returns numbers that look
plausible and are wrong, without ever failing.

So nothing is scored until the simulator reproduces closed-form physics:

| Check | Quantity | Tolerance |
|---|---|---|
| `units` | standing-wave node spacing in vacuum = λ/2 | < 1% |
| `fresnel` | normal-incidence reflectance vs Fresnel | < 3% |
| `grating_k` | m=1 order propagates at `2π/P` | > 2% |
| `evanescent_decay` | decay constant `√(k₁²−k₀²)` | < 10% |
| `convergence` | res=100 vs res=50 agreement | < 2% |

Plus unit tests that pin down the FFT bookkeeping: a checker that lies looks exactly like
a solver that works.

> **Design rule:** no simulation score is interpreted before the self-check passes.

Ground truth never enters the container; scoring happens host-side.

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
Versions are pinned in `env/versions.txt`.

## Layout

```text
AbbeLadder/
├── docker/      image definition (Dockerfile, build/start scripts, mirrors)
├── env/         conda environment + pinned versions
├── checks/      self-verification: 5 physics checks + FFT unit tests
├── native/      no-Docker equivalent (micromamba on a data disk)
├── scripts/     repo audit (keeps data/GT, logs and keys out of history)
├── sim/         oracle / phantom generators (in preparation)
├── harness/     task runner (in preparation)
└── data/        read-only data mount; ground truth stays host-side
```

## Status

- Environment: built and importable on both paths; versions match the reference build.
- Self-check: `pytest` 3/3; physics checks under validation — see `DEVIATIONS.md`.
- Tasks: the 30-task chain is being generated; `sim/` and `harness/` are placeholders.

## References

- Paper: [Spatial frequency shift super-resolution imaging based on quasiperiodic grating
  and deep learning](https://opg.optica.org/ol/abstract.cfm?uri=ol-49-1-105), Optics Letters.
- Reference implementation:
  [Super-resolution-microscopy](https://github.com/LiuXingYumeteor/Super-resolution-microscopy).

## License

MIT — see `LICENSE`.
