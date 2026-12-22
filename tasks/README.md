# Tasks

Task instances are **generated**, not enumerated. A task is a 4-tuple

```
instance = (level, module, seed, variant)
```

* **level** — L1…L6 (the construct under test; see the root `README.md`). The
  capability audit is a separate part before the ladder (`capability-audit/README.md`,
  draft/unfrozen).
* **module** — one measurement construct inside a level, e.g. L1's two-point dip ladder,
  stripe-edge FWHM, PSF/MTF cutoff, dynamic pair, claim ledger (L1 has five; see
  `L1/README.md`).
* **seed** — a held-out physical configuration: phantom geometry, grating parameters,
  illumination, noise and sampling. Seeds live host-side under
  `data/seeds/<seed>/public` (what the agent may see) and `data/seeds/<seed>/private`
  (hidden ground truth, never mounted into the container).
* **variant** — a labelled parameter draw inside a module (search axis, SNR, ladder
  step, …). Optional; a module with no variants yields one instance per seed.

## How many instances

The suite size is a **manifest parameter**, not a constant in the specification. The
manifest lists levels, modules and seeds (and optionally a sampling rule); the
generator expands it into instance directories. Adding a seed adds one instance per
module for that seed; adding a module adds one instance per seed. The same generator
and the same grader serve every instance.

`L1/manifest.example.json` is the worked example:

| manifest | seeds × modules | L1 instances |
|---|---|---|
| pilot (`seeds = ["pilot"]`) | 1 × 5 | 5 — used to bring the generator, grader and reference solver up |
| pool example | 5 × 5 | 25 — the default hidden pool; evaluation samples from it |

Nothing in the harness may hard-code the number of instances.

## Layout

```text
tasks/
├── README.md                  this file
├── <level>/
│   ├── README.md              level/module specification (public, no answers)
│   └── manifest.example.json  example instance manifest
├── capability-audit/          Part 1 draft (unfrozen): Q1–Q2 triage + F1–F5 probes
│   ├── README.md
│   └── manifest.example.json
└── generate.py                (planned) expands a manifest into instance directories
```

An instance directory (materialised by `generate.py`, host-side) has the shape

```text
instances/<level>/<module>/<seed>[-<variant>]/
├── public/    mounted read-only into the task workspace
└── private/   host-side only: hidden target, answer key, reference measurement
```

## Rules

* The seed paper, its figures and the published claims are public. Measurements on
  the hidden targets, the answer keys and the reference measurement are not.
* No answers, thresholds or ground truth in this directory.
* One module specification per file; one manifest per task pool.
