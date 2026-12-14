# Deviations and known issues

This file records (a) every deliberate difference from `BUILD.md`, the reference build
manual, and (b) open defects found while validating it. Tolerances are never relaxed to
make a check pass; a check either reproduces its analytic value or it is a bug.

## Environment delivery

| Reference | Here | Why |
|---|---|---|
| `docker build` on the target machine | `native/setup.sh` (micromamba on the data disk) | Target machine is an unprivileged container: no Docker daemon, no `CAP_SYS_ADMIN`, no nvidia-container-toolkit. The Dockerfile is kept and built in CI instead. |
| build-time micromamba download | fetched in the image build (`ARG MICROMAMBA_TAG`, official tarball) | A vendored 19 MB binary cannot be pushed reliably from this network and bloats every clone; the repository stays under 1 MB. |

Package versions are pinned by `env/versions.txt` and match the reference table:
python 3.11.18, pymeep 1.36.0 (`nompi_py311h17b0aba_100`), numpy 2.4.6, scipy 1.17.1.

## Open defects in the reference self-check code

### D1. `check_evanescent_decay`: source is placed inside the x-PML

Geometry in `BUILD.md` §3.16: `sx=6.0, dpml=1.5, src_x=-2.0`.

The x-PML occupies `[-3.0, -1.5]` and `[1.5, 3.0]`; the source at `x=-2.0` is **inside
the absorbing layer**. This is machine-independent: any MEEP build will produce a
distorted incident wave.

Measured (res=160, `until=400`, fit over `x ∈ [0.32, 0.68]`):

| `src_x` | `sx` | α measured | α expected | error |
|---|---|---|---|---|
| -2.0 (reference) | 6.0 | **-2.083** | 4.189 | 149.7% |
| -1.0 | 6.0 | +0.400 | 4.189 | 90.4% |
| -2.5 | 8.0 | +1.514 | 4.189 | 63.9% |

Moving the source out of the PML removes the sign error but does not reproduce
`√(k₁²−k₀²)`. A further issue is under test: the ratio `a1/a0` uses `a0`, which itself
forms a standing wave along x, so the ratio is modulated. Candidate fix: use DFT complex
amplitudes and fit `|a1(x)|` directly, over a range clear of the grating near field.

Status: **unresolved**.

### D2. `check_fresnel`: converged to the wrong value

Geometry in `BUILD.md` §3.9: cell 20×8, y-PML 2.0, finite line source (`src_sy=3.6`),
dielectric block spanning `x ∈ [0, 10]` while the x-PML starts at `x = 8` (the block
extends into the absorbing layer).

Measured, n₂ = 2.45, analytic R = 0.17664:

| method | R measured | error |
|---|---|---|
| VSWR, global max/min (reference) | 0.20062 (res=50), 0.20109 (res=100) | 13.6% |
| VSWR, narrower window | 0.10194 | 42% |
| VSWR, periodic-y plane wave (sy=2) | 0.21808 | 23% |
| vacuum-reference subtraction | 0.07771 | 56% |
| flux ratio `1 − F_with/F_vac` | 0.26403 | 49% |
| pulsed source, half-space, time-gated | **0.22033** (until 30/40, res 50 and 100) | 24.7% |
| pulsed source, slab + vacuum gap, gate before the back echo | 0.19622 (until 24) | 11.1% |

The reference method is fully converged (two resolutions differ by 0.0005) yet biased;
all variants are biased in the same direction (too much reflection). A refractive-index
sweep (n = 1.0, 1.5, 2.0, 2.45, 3.0) is **non-monotonic**, so the block is not behaving
as a half-space in this geometry.

Two additional facts from the diagnostics:

- The wavelength inside the dielectric measures `k = 7.552` vs the ideal `7.697`
  (n_eff = 2.404, 1.9% low) — normal numerical dispersion, which moves the *discrete*
  Fresnel value to ≈0.170, still below every measurement above.
- Energy budget: VSWR gives r = 0.467 and the flux ratio gives T = 0.736; together they
  leave ≈5% of the power unaccounted for, which means the field is not a two-wave
  superposition. Any estimator built on that assumption will be biased.

Status: **unresolved** — the measurement must be rebuilt, not tuned.

### D3. Confirmed on a second, independent machine

The same checks fail the same way on another machine (user report). This rules out this
environment as the cause: the reference build manual's acceptance code is defective.

## Rule

`pytest checks/test_lib.py` (FFT bookkeeping) passes and is kept as the guard against
measurement code lying. Any fix to D1/D2 must come with the before/after numbers above
updated, and must reproduce the analytic value without touching the tolerance.
