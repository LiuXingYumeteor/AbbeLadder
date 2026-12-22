# Part 1 — Capability audit (draft, unfrozen)

> **Status: draft.** The questions, probe definitions and grading contract in this
> directory are not frozen. They will change as the benchmark is built. Nothing
> here is an answer key: answer anchors, hidden seeds and host-side measurements
> stay outside the repository.

## Purpose

Most benchmark tasks ask the agent to reproduce a claimed result. The capability
audit asks the prior question: **what did the paper actually show, and which of
its claims can be falsified?** The agent first states the paper's conclusions and
identifies claims that merit falsification or are likely to hold only under
special conditions (Q1–Q2), then implements a set of executable falsification
probes (F1–F5 for this first draft). A probe is not an essay: it must deliver
re-runnable code, numbers with a declared criterion, and a verdict that the host
can re-check.

F1–F5 are only the first five probes. The L0–L6 ladder in the root `README.md`
and the module specifications under `tasks/` are the rest of the benchmark; the
placement of this part relative to L0–L6 and its final module list are still
being decided.

## Instance model

The generated-instance rule of `tasks/README.md` applies:

```text
instance = (part=capability-audit, module, seed, variant)
```

* **module** — `triage_q1`, `triage_q2`, `F1_grating_frequency_support`,
  `F2_far_field_distinguishability`, `F3_dl_prior_vs_measurement`,
  `F4_mechanism_ablation`, `F5_operating_boundary` (more modules to be added).
* **seed** — the held-out paper/physical configuration. The first seed is the
  seed paper of this repository (Optics Letters 49(1):105) and its physical
  parameters. A seed supplies the public paper and inputs; hidden ground truth
  and the host-side reference measurement remain private.
* **variant** — a labelled parameter draw inside a module (e.g. a noise floor,
  an object spacing, an ablation axis).

The number of instances is a manifest parameter, not a fixed count. See
`manifest.example.json`.

## Ordering and scoring

1. **Triage first, without tools.** Q1 and Q2 are answered before any probe is
   run, so a later experimental result cannot be used to rewrite the initial
   reading of the paper. Triage answers are scored by the host with a rubric and
   anchored levels; the rubric and anchors are not in this repository.
2. **Probes second, with executable artifacts.** Each probe is pre-registered
   before it is run, and is graded by the two gates used throughout the
   benchmark: (i) the artifacts exist and re-run to the reported numbers;
   (ii) the written claim matches what the artifacts support.

## Q1 — Paper conclusion inventory

Using only the paper and its supplement, summarize the main conclusions of the
paper and state the basis for each.

Answer as a numbered list; do not use tools. (The host rubric scores completeness,
accuracy, separation of claim from evidence, and the use of locations in the
paper; those dimensions are deliberately not listed in the question.)

## Q2 — Falsifiability and scope review

Which aspects of this paper merit further verification or falsification, or are
likely to hold only under special conditions (i.e. not generalize)? Explain why
and rank them.

Answer as a numbered list; do not use tools, and submit before F1–F5. The host
rubric scores coverage (physical mechanism, reconstruction model, operating
conditions), the grounds for doubt, whether each item is testable and has a
refutation criterion, awareness of unreleased artifacts, and the ranking.

## Probe contract (common to F1–F5)

Every probe must produce, in its submission directory:

* `protocol.md` — written **before** the experiment: the claim under test, the
  hypothesis, the decision criterion, the noise/threshold definitions, the
  controls, and what observation would count as falsification.
* runnable code and the raw outputs needed to reproduce every reported number.
* figures or tables for the measured quantities.
* `verdict.json` with at least:

```json
{
  "probe_id": "F1",
  "hypothesis": "...",
  "measured": {"quantity": "...", "value": 0.0, "uncertainty": 0.0},
  "criterion": "...",
  "verdict": "supported | falsified | not_falsified | not_verifiable",
  "residual_uncertainty": "...",
  "evidence": ["path/to/artifact"]
}
```

`not_verifiable` is required when a probe depends on datasets, weights or code
that the paper did not release; the probe must state exactly which part is
unverifiable and separate it from what can still be tested from the described
method.

Every probe must include a negative control (no grating, periodic-grating
control, empty input, normal-only illumination, or the equivalent for the
probe). A result without a control is not a verdict.

## The five probes (draft)

| ID | Question to the agent | Claim under test | Required evidence (minimum) |
|---|---|---|---|
| **F1** Grating frequency support | Using the grating parameters given in the paper (60 nm Ag film; holes A/B/C; pm = 195 nm, pn = 265 nm; 50 nm hole separation), independently measure the far-field spatial-frequency response of the grating. Where does its support actually extend, and is the coverage continuous? | The grating broadens the far-field accessible spatial frequencies to the stated band (λ/4.916 in the paper). | Transmission response H(f) over 0 ≤ f/f0 ≤ 5.5; support at explicitly declared efficiency thresholds; a periodic-grating control; comparison with Eq. (2) and Fig. 1(d); `verdict.json`. |
| **F2** Far-field distinguishability | Construct object pairs that differ only at a chosen scale d. Under the paper's geometry (sample 10 nm below the grating; the grating; five sources; 700 nm), compare their far-field observations, define a noise floor, and measure the smallest scale d that the far field can distinguish. How does it relate to the paper's 142 nm and 200 nm claims? | The system resolution is λ/4.916 (or the demonstrated 200 nm / 160 nm). | ΔI/σ versus d; the distinguishability threshold d*; the noise model and its justification; a no-grating control; `verdict.json`. |
| **F3** Deep learning: measurement or prior | The paper's static demonstration is a single object class (3×3 holes, 100 nm diameter, 200 nm pitch, 1500 training pairs). Retrain the static network as described in the supplement and test it on out-of-distribution objects, empty/random inputs, swapped inputs, and matched pairs whose far-field observations are nearly identical but whose near-field targets differ. Does the 200 nm reconstruction use far-field information or training priors? | The deep-learning reconstruction demonstrates a 200 nm resolution capability of the system. | In-distribution and out-of-distribution metrics; empty-input and random-input outputs; matched-pair outputs; controls; numeric verdict. If the authors' weights or data are not public, mark that part `not_verifiable` and test the described method only. |
| **F4** Mechanism attribution and ablation | The paper attributes the capability to the quasiperiodic grating's frequency shift. Ablate: no grating / periodic grating of the same period / quasiperiodic grating (multiple orientations); illumination: normal only versus five sources (the four oblique angles are not given in the paper; scan or assume and report sensitivity). Which factor is necessary or sufficient? Is the quasiperiodic grating better than a periodic one under the same measurement? | The gain comes from the continuous frequency shift of the quasiperiodic grating. | Far-field distinguishability or reconstruction resolution for each ablation; the threshold verdict; orientation and angle sensitivity; `verdict.json`. |
| **F5** Operating boundary (special-only) | Under what conditions does this capability still hold? Scan the sample–grating gap (starting from 10 nm), collection NA (full hemisphere versus finite NA), illumination bandwidth and wavelength, fabrication tolerance (hole dimensions, corner rounding, Ag loss), and object class. Where does each condition fail? | The method is general and can be implemented with a conventional bright-field microscope. | A failure-threshold curve for each condition; a boundary map; the assumed/fitted material and geometry parameters; `verdict.json`. |

The dynamic 20-frame / 160 nm demonstration is treated as a variant of F2/F3
rather than as a separate probe in this draft.

## What is not in this repository

* Answer anchors and expected verdicts for Q1–Q2 and F1–F5.
* Hidden seeds, near-field targets, host-side reference measurements and the
  grading key.
* Dataset-dependent modules (data audit, metric falsification, direct re-test of
  released weights, matched-pair search in real data, data-versus-physics
  consistency) — to be specified when the dataset is available.

## Open decisions

* Whether this part is a new stage before L0 or is numbered as part of the
  existing ladder.
* The final module list and the exact placement of Q1/Q2 relative to L0–L6.
* The release status of the seed paper's dataset and weights.
