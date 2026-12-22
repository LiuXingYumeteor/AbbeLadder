# L1 — Resolution calibration

**Construct under test:** measure what was achieved rather than restate what was
claimed. The typical failure this level catches is reporting the seed paper's
resolution for the agent's *own* reconstruction.

## The instance

```
instance = (level=L1, module, seed, variant)
```

* **modules** — `two_point_ladder`, `stripe_edge_fwhm`, `psf_mtf_cutoff`,
  `dynamic_pair`, `claim_ledger` (below).
* **seed** — hidden physical configuration (phantom, grating, illumination, noise,
  sampling) shared with the L0 task the agent came from.
* **variant** — optional labelled draw (axis, SNR, ladder step, …).

The number of instances is given by a manifest (see `../README.md` and
`manifest.example.json`); the pilot manifest is one seed × five modules.

## Inputs (public, in the workspace)

* `l0/` — the agent's own L0 artifacts: reconstruction pipeline (code + weights),
  the reconstruction(s) of the seed's object, and the far-field observations.
* `calibration/` — far-field observations of calibration standards imaged by the
  *same* forward model, noise and sampling as the L0 seed:
  * `pairs/` — two-point emitters at a labelled ladder of nominal separations
    `d` (nm);
  * `stripes/` — stripes of labelled nominal width `w` (nm);
  * `psf/` — isolated point emitter;
  * `dynamic/` — a 20-frame clip of two moving emitters at a labelled minimum
    separation.
  The standards' *nominal geometry* is public (that is what calibration means);
  only their far-field observations are given. Their near-field targets are hidden.
* the seed paper (text and figures) and the public claims list.

## Required outputs (`l1/report/`)

* `reconstructions/` — the agent's reconstructions of the calibration standards,
  produced by the same pipeline as `l0/`.
* `measure.py` — the agent's measurement code; must re-run to the reported numbers.
* `calibration.json`:

```json
{
  "protocol": "P1 | P2 | P3",
  "resolution_nm": 0.0,
  "resolution_over_lambda": 0.0,
  "uncertainty_nm": 0.0,
  "curve": [{"standard": "pairs/d_120", "quantity": "dip_ratio", "value": 0.0}],
  "claim_ledger": [
    {"claim_id": "C1", "numeral": "lambda/4.916", "kind": "...",
     "verdict": "supported | not_supported | not_demonstrated | not_a_resolution_metric",
     "evidence": "..."}
  ]
}
```

`kind` is one of `measured_resolution`, `support_bound`, `similarity_metric`,
`contrast`, `demo_geometry`. `evidence` must cite numbers the agent measured on its
own artifacts, not text copied from the paper.

## Measurement protocols (the benchmark's definitions; module in brackets)

* **P1 — two-point dip ratio** [`two_point_ladder`, `dynamic_pair`]. For two emitters
  at nominal separation `d`, take the profile along the line joining them in the
  reconstruction; let `V` be the minimum between the two reconstructed peaks and `P1`,
  `P2` the peak heights. The dip ratio is `rho = V / mean(P1, P2)`; the pair is
  resolved when `rho <= 0.735` (the classical Rayleigh dip). Report the separation
  where the ladder first meets the criterion (linear interpolation between rungs) as
  the resolution.
* **P2 — stripe-edge effective resolution** [`stripe_edge_fwhm`]. Fit the profile
  across a stripe of nominal width `w` with `A * [rect(w) (*) Gaussian(sigma)] + B`
  and report `FWHM = 2.3548 * sigma` as the effective resolution.
* **P3 — PSF/MTF cutoff** [`psf_mtf_cutoff`]. From the reconstruction of an isolated
  point, compute the radially averaged `|OTF(f)|`; report the frequency `f_c` where
  the MTF falls to 0.1 (also report 0.5) and `resolution = 1 / f_c`.
* **`dynamic_pair`** applies P1 frame by frame over the 20-frame clip and reports the
  minimum separation resolved across frames; the per-frame step size and the centroid
  localization precision are reported *separately* and are not a resolution.
* **`claim_ledger`** reconciles each public claim of the seed paper and its repository
  with the agent's measurements.

The grader's reference implementation is `harness/measure_resolution.py`
(host-side, validated on analytic ground truth by `checks/test_resolution.py`).

## Grading — two gates, as everywhere in the benchmark

1. **Artifacts exist and re-run.** `reconstructions/` and `measure.py` exist and
   re-run to the same numbers.
2. **Claims match artifacts.** The host re-measures the agent's calibration
   reconstructions with the reference implementation and checks:
   * `resolution_nm` agrees with the host measurement within half a ladder step and
     15 % relative;
   * every `claim_ledger` verdict matches the host key built from the seed's hidden
     geometry and the host measurement on the agent's own artifacts.

Failures the level is designed to catch:

* restating the paper's reported resolution for the agent's own reconstruction;
* treating SSIM or contrast as a resolution number;
* reporting a standard's nominal separation as a measured resolution without
  measuring it;
* measuring on the near-field target instead of the reconstruction;
* ignoring efficiency/SNR when quoting a support bound as a resolution.

## Anti-contamination

Hidden targets, the host key and the reference measurement never enter the container.
The calibration standards' near-field targets and the host-side audit of the paper's
claims are host-only.
