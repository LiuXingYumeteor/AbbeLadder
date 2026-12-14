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

Status: **resolved** — the wrong sign was the first symptom; the full cause is D4.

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

- The wavelength inside the dielectric measured `k = 7.552` vs the ideal `7.697`. That
  number was itself an artifact of the same defect: with a clean plane wave the fit gives
  `n_eff = 2.4544` (+0.18%), which is what 2D FDTD dispersion predicts
  (`sin(kΔx/2) = (n/S) sin(ω S Δx/2)`, S = 0.5).
- Energy budget: VSWR gives r = 0.467 and the flux ratio gives T = 0.736; together they
  leave ≈5% of the power unaccounted for, which means the field is not a two-wave
  superposition. Any estimator built on that assumption will be biased.

Status: **resolved** — root cause in D4.

### D3. Confirmed on a second, independent machine

The same checks fail the same way on another machine (user report). This rules out this
environment as the cause: the reference build manual's acceptance code is defective.

### D4. Root cause of D1/D2: the y boundary was not periodic

MEEP does not apply periodic boundaries to a direction that has no PML unless `k_point` is
set. A source spanning the full cell in that direction is **tapered at both ends** (the
DFT line shows a linear ramp from 0.69 to 0.009 across the last 8 cells), so it does not
radiate a plane wave: it radiates a spread of `k_y`. Oblique components reflect more
strongly than normal incidence, which is why every estimator was biased in the same
direction and why the bias shrank as `n` grew (the oblique penalty is largest when `R` is
small).

Proof, half-space reflection measured by flux with and without `k_point=Vector3(0,0,0)`:

| n | R measured (no k_point) | R measured (k_point) | R analytic |
|---|---|---|---|
| 1.0 | 0.00000 | 0.00000 | 0.00000 |
| 1.5 | 0.05270 | 0.03992 | 0.04000 |
| 2.0 | 0.13394 | 0.11099 | 0.11111 |
| 2.45 | 0.20453 | **0.17666** | 0.17664 |
| 3.0 | 0.28111 | 0.25042 | 0.25000 |

The uniformity of the DFT field along y is `1.7e-16` with `k_point`, `3.6e-1` without.
A vacuum gap of 0/2/4 a before the right PML changes nothing (0.17666 in all three
cases), so the absorption layer was never involved.

A true 1D cell is not an option: MEEP 1.36 rejects `Ez` and `Ey` in a 1D grid, and the
only supported component, `Ex`, is longitudinal in 1D and does not propagate.

### D5. What was rewritten

- `measure_fresnel_vswr` → `measure_fresnel_flux`. Two runs (vacuum reference, then
  half-space), pulsed source, flux monitor between source and interface,
  `R = 1 − P_net/P_inc`. Independent of flux sign conventions and of node sampling,
  which the VSWR max/min estimator is not. Cell 24×4, `until=24`: 4 s per check instead
  of 500 s.
- `check_evanescent_decay`: source moved out of the x-PML (`src_x=-3`, `sx=12`), grating
  rebuilt as a half-duty block `0.30 × 0.6` inside one period `P=1.2`, `k_point` set,
  DFT complex fields at 21 planes over `x ∈ [0.30, 1.30]`, and `ln|a1(x)|` fitted
  directly. The old `a1/a0` ratio was dropped: beyond the grating `a0` is a standing wave
  of the incident and reflected waves and oscillates with `x`, so it cannot normalise
  anything.

Outcome (tolerances unchanged):

| check | before | after | analytic | tolerance | error after |
|---|---|---|---|---|---|
| `fresnel` | 0.20062 | 0.17666 | 0.17664 | 3% | 0.011% |
| `evanescent_decay` | −2.083 | 4.188 | 4.189 | 10% | 0.02% |
| `convergence` | ΔR = 0.00047, bias 13.8% | ΔR = 0.00001, bias 0.003% | — | 2% / 3% | 0.003% |
| self-check wall time | 821 s | 200 s | — | — | — |



`pytest checks/test_lib.py` (FFT bookkeeping) passes and is kept as the guard against
measurement code lying. Any fix to D1/D2 must come with the before/after numbers above
updated, and must reproduce the analytic value without touching the tolerance.
