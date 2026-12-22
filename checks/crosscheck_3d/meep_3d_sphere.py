"""MEEP 3D half of the cross-solver check (CPU).  Writes results/meep_3d_sphere.json.

Run inside the AbbeLadder environment:  docker run --rm -v "$PWD/checks:/opt/abbeladder/checks" abbeladder:latest python /opt/abbeladder/checks/crosscheck_3d/meep_3d_sphere.py
Scene: 1x1x1 um cell, 10 nm uniform grid (1e6 cells), PML 0.08 um, n=2.0 sphere r=0.15 um
at the origin, point Ez source at (-0.3,0,0), Gaussian pulse centred at 0.7 um, point
monitor at (0.3,0,0).  The source peaks at t~7 and ends at t~12.5 (fwidth=0.9), so the
run must last until>=16 or the DFT spectrum is truncated.
"""
import json
import pathlib
import time

import meep as mp
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
LAM = np.linspace(0.45, 1.1, 40)
FREQS = (1.0 / LAM).tolist()


def run(with_sphere):
    geom = [mp.Sphere(radius=0.15, material=mp.Medium(index=2.0))] if with_sphere else []
    src = [mp.Source(mp.GaussianSource(frequency=1 / 0.7, fwidth=0.9), component=mp.Ez,
                     center=mp.Vector3(-0.3, 0, 0), size=mp.Vector3(0, 0, 0))]
    sim = mp.Simulation(cell_size=mp.Vector3(1, 1, 1), resolution=100, geometry=geom,
                        boundary_layers=[mp.PML(0.08)], sources=src)
    dft = sim.add_dft_fields([mp.Ez], FREQS, center=mp.Vector3(0.3, 0, 0), size=mp.Vector3(0, 0, 0))
    t0 = time.time()
    sim.run(until=16.0)
    wall = time.time() - t0
    vals = np.array([complex(np.asarray(sim.get_dft_array(dft, mp.Ez, i)).ravel()[0])
                     for i in range(len(FREQS))])
    return vals, wall


def main():
    out = {"lam_um": LAM.tolist()}
    for key, with_sphere in (("vac", False), ("sphere", True)):
        v, wall = run(with_sphere)
        out[key] = {"E_re": v.real.tolist(), "E_im": v.imag.tolist(), "wall_s": wall}
        print(f"{key}: wall {wall:.1f} s, |E| at 0.7 um = {abs(v[np.argmin(abs(LAM - 0.7))]):.4f}")
    (HERE / "results/meep_3d_sphere.json").write_text(json.dumps(out))


if __name__ == "__main__":
    main()
