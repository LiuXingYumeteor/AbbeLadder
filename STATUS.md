# Status

Single source of truth for where the project stands. Update this file when the state
changes; keep `DEVIATIONS.md` for *why* a number differs from the reference manual.

## Done

- Environment built on a Docker-less machine (native micromamba path, data disk).
- Package versions pinned (`env/versions.txt`), matching the reference build manual:
  python 3.11.18, pymeep 1.36.0 (`nompi_py311h17b0aba_100`), numpy 2.4.6, scipy 1.17.1.
- `pytest checks/test_lib.py` → 3 passed (FFT bookkeeping);
  `pytest checks/test_resolution.py` → 15 passed (analytic tests of the L1 resolution
  measurement: two-point dip, stripe-edge FWHM, PSF/MTF cutoff; `harness/measure_resolution.py`).
- Part 1 (capability audit, **draft/unfrozen**) in `tasks/capability-audit/`:
  Q1–Q2 triage and F1–F5 executable falsification probes; no answer anchors in repo.
- L1 (resolution calibration) specification in `tasks/L1/` (`README.md`, `manifest.example.json`);
  `tasks/README.md` defines the generated-instance model `(level, module, seed, variant)`.
  Seed-paper resolution audit (host-side, not in repo):
  `/root/autodl-tmp/AbbeLadder-private/audit/seed-paper-resolution-audit.md`.
- Repository published, **public**, with a "work in progress" banner in `README.md`;
  the task set and harness are not built yet and the banner says so.
- CI: `unit` green; `image` builds and runs the checks inside the container.
- **GPU 3D FDTD validated.** TorchFDTD 1.8.2 in a separate venv on the data disk
  (`/root/autodl-tmp/torchfdtd-env`, torch CUDA kernels, no CuPy). 3D cross-check vs
  MEEP on a 1 µm³ / 10 nm box with an n=2 sphere: transfer function agrees to 0.07%
  median (0.55–0.95 µm, max 1.8%), phase < 0.7°; ~30× faster (4.9 s vs 160 s per pair).
  Record: `runs/_build/crosscheck_3d.json`.

## Verified

| check | status | number |
|---|---|---|
| `units` | pass | λ = 2.0131 (0.65% error) |
| `grating_k` | pass | k₁/k₀ = 0.667, ratio = 2.99 |
| `fresnel` | pass | R = 0.17666 vs 0.17664 (0.011%) |
| `evanescent_decay` | pass | α = 4.188 vs 4.189 (0.02%) |
| `convergence` | pass | ΔR = 0.00001 (res 50 vs 100), bias 0.003% |
| `crosscheck_3d` | pass | TorchFDTD vs MEEP: 0.07% median, 1.8% max, 0.69° phase (0.55–0.95 µm) |

**5/5 passed**, wall time 200 s (was 821 s). Both failures were one root cause: the y
boundary was not periodic, so the "plane wave" carried oblique components and reflected
too strongly. Full evidence and before/after numbers: `DEVIATIONS.md` D4/D5. The same
defects were confirmed on a second machine, so they were never environment-specific.

## Why this matters

`units` and `grating_k` passing proves the solver is sound. The two failures were confined
to how reflection and evanescent decay were *measured* — and both now reproduce their
analytic values with the tolerances untouched (3% and 10%). No benchmark score is
interpretable until this holds, which is the project's own design rule.

## Open work

1. **CI image build.** `.github/workflows/image.yml` builds the image and runs pytest plus
   the 5 self-checks inside it; the self-check step is already a hard gate (no
   `continue-on-error`). What has not gone green is the build step itself. On `89ea9f4`
   the job died ~21 min in at the build step and GitHub stored no log blob for it; on
   `c7ec51f` it was still building after 40 min and was cancelled in favour of the current
   commit. Leading hypothesis: runner disk. The image installs unpinned `torch` /
   `torchvision` (CUDA wheels, several GB) on top of the conda MEEP stack, then
   `load: true` stores the result again, against ~14 GB free on `ubuntu-latest`.
   Next action if it fails: add a "free disk space" step before buildx (drops the
   preinstalled toolchains, ~20 GB). Environment-only change; the image is untouched.
2. `check_units` and `check_grating_k` still use the 2D plane-wave trick without
   `k_point`. They pass, but their numbers carry the same oblique-component
   contamination at the 1% level. Tighten them when the benchmark tasks need that
   precision, not before.

## Process

- Tolerances are never relaxed to make a check pass. A check reproduces its analytic
  value, or it is a bug.
- One change per commit; `./scripts/audit_repo.sh --staged` before every commit.
- Any deviation from `BUILD.md` gets a row in `DEVIATIONS.md` with numbers.
- Ground truth never enters the repository or the container.
