# 3D cross-solver validation: MEEP vs TorchFDTD

Two independent FDTD implementations on the same 3D scene. If they disagree, the
oracle that will generate AbbeLadder's data cannot be trusted; if they agree, the
solver is validated against a second code before any task number is interpreted.

**Scene.** 1 × 1 × 1 µm cell, uniform 10 nm Yee grid (100 × 100 × 100 = 10⁶ cells),
8-cell PML, an n = 2.0 sphere of radius 0.15 µm at the origin, a point `Ez` source at
(-0.3, 0, 0) driven by a Gaussian pulse centred at λ = 0.7 µm, and a point monitor at
(0.3, 0, 0). The compared quantity is the transfer function
`H(λ) = E_sphere(λ) / E_vacuum(λ)` at the monitor, which removes the source spectrum.

| | MEEP 1.36 (CPU) | TorchFDTD 1.8.2 (GPU) |
|---|---|---|
| grid | uniform, 10 nm | uniform, 10 nm |
| interfaces | subpixel (MEEP default) | subpixel + Yee material sampling |
| source | `GaussianSource(f=1/0.7, fwidth=0.9)`, `until=16` | `pulse_cycles=3`, 4000 steps (76 fs) |
| device | 1 process (`nompi` build) | RTX 6000D, PyTorch CUDA kernels (no CuPy) |
| wall time, vacuum | 68.4 s | 2.18 s |
| wall time, sphere | 91.7 s | 2.69 s |

![Transfer function comparison](figures/transfer_function.png)

In the **core band 0.55–0.95 µm** (where both source spectra still radiate), the
transfer function agrees to **0.07 % median, 1.8 % max**, with a phase difference
**≤ 0.69°**. The 0.45 µm point (89 %) is the band edge, where the Gaussian source
spectrum is near zero and the ratio is noise-dominated; it is not a solver error.
Outside the core band the runs still agree at the 1–3 % level (0.5 µm: 2.5 %, 1.0 µm:
1.6 %).

![Wall time](figures/timing.png)

## Files

| file | purpose |
|---|---|
| `meep_3d_sphere.py` | MEEP half (CPU): vacuum + sphere runs → `results/meep_3d_sphere.json` |
| `torchfdtd_3d_sphere.py` | TorchFDTD half (GPU): same scene → `results/torchfdtd_3d_sphere.json` |
| `compare.py` | builds `results/summary.json` from the two raw files |
| `make_figures.py` | renders `figures/transfer_function.png` and `figures/timing.png` |
| `test_crosscheck.py` | pytest: stored agreement numbers and raw-vs-summary consistency |
| `results/summary.json` | the numbers quoted above, per wavelength |

## Reproducing

```bash
# MEEP half (about 3 min on one CPU process)
docker run --rm -v "$PWD/checks:/opt/abbeladder/checks" abbeladder:latest python /opt/abbeladder/checks/crosscheck_3d/meep_3d_sphere.py

# TorchFDTD half (about 5 s on the GPU; separate venv, not the pinned env)
/root/autodl-tmp/torchfdtd-env/bin/python checks/crosscheck_3d/torchfdtd_3d_sphere.py

# comparison + figures (numpy + matplotlib only)
python checks/crosscheck_3d/compare.py
python checks/crosscheck_3d/make_figures.py
```

## Two timing rules found while building this

- **MEEP `GaussianSource` does not peak at t = 0.** With `fwidth = 0.9` the pulse
  peaks at t ≈ 6.95 and ends at t ≈ 12.5; running `until = 5` or `8` truncates the
  source and distorts the DFT spectrum. Run until at least the source cutoff plus
  the propagation time.
- **TorchFDTD's `pulse_cycles = 3` pulse is centred at 4σ = 12 cycles (≈ 28 fs)** and
  ends near 56 fs; 1000 steps (19 fs at this mesh) truncate it. 4000 steps are enough.

Both rules are encoded in the two run scripts.
