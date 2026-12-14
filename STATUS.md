# Status

Single source of truth for where the project stands. Update this file when the state
changes; keep `DEVIATIONS.md` for *why* a number differs from the reference manual.

## Done

- Environment built on a Docker-less machine (native micromamba path, data disk).
- Package versions pinned (`env/versions.txt`), matching the reference build manual:
  python 3.11.18, pymeep 1.36.0 (`nompi_py311h17b0aba_100`), numpy 2.4.6, scipy 1.17.1.
- `pytest checks/test_lib.py` → 3 passed (FFT bookkeeping).
- Repository published (private) with README, LICENSE, CI workflows, audit script.
- CI: `unit` green; `image` builds and runs the checks inside the container.

## Verified

| check | status | number |
|---|---|---|
| `units` | pass | λ = 2.0131 (0.65% error) |
| `grating_k` | pass | k₁/k₀ = 0.667, ratio = 2.99 |
| `fresnel` | **fail** | R = 0.2006 (res 50) / 0.2011 (res 100) vs 0.17664 |
| `evanescent_decay` | **fail** | source sits inside the x-PML; α has the wrong sign |
| `convergence` | **fail** | inherits the `fresnel` bias (ΔR = 0.0005, bias 13.8%) |

**Confirmed on a second machine**: the same checks fail the same way there, so this is a
defect of the reference check code, not of this environment.

## Why this matters

`units` and `grating_k` passing proves the solver is sound. The failures are confined to
how the reflection and the evanescent decay are *measured*. Until they pass, no benchmark
score is interpretable — the project's own design rule.

## Open work

1. **Rewrite `measure_fresnel_vswr`.** Discriminating experiments so far:
   - continuous source, block into PML: VSWR 0.218 / flux 0.264 (methods disagree);
   - pulse source, block into PML, time-gated: **R = 0.2204 stable at res 50 and 100** —
     a converged result, so the remaining error is geometry, not discretization;
   - slab with a vacuum gap before the PML: under test.
   Next candidate: pulse + gate + vacuum gap, so neither the back surface nor the PML
   contributes to the measured reflection.
2. **Rewrite `check_evanescent_decay`**: move the source out of the PML, use DFT complex
   amplitudes, fit `log|a1(x)|` over a range clear of the grating near field.
3. Re-run the full self-check; update `DEVIATIONS.md` with before/after numbers.
4. Turn the CI `selfcheck` step into a hard gate; then flip the repository to public.

## Process

- Tolerances are never relaxed to make a check pass. A check reproduces its analytic
  value, or it is a bug.
- One change per commit; `./scripts/audit_repo.sh --staged` before every commit.
- Any deviation from `BUILD.md` gets a row in `DEVIATIONS.md` with numbers.
- Ground truth never enters the repository or the container.
