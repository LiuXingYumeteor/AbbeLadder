"""Compare the MEEP and TorchFDTD 3D sphere runs and write results/summary.json.

Both solvers simulate the same scene (see the two run scripts):
  cell 1 x 1 x 1 um, 10 nm Yee grid (1e6 cells), PML 8 cells, n=2.0 sphere r=0.15 um
  at the origin, point Ez source at (-0.3, 0, 0), pulse centred at 0.7 um,
  point monitor at (0.3, 0, 0).  The compared quantity is the transfer function
  H(lam) = E_sphere(lam) / E_vacuum(lam) at the monitor.
"""
import json
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
C0 = 299792458.0
CORE = (0.55, 0.95)  # um; the part of the band where both sources still radiate


def load():
    meep = json.loads((HERE / "results/meep_3d_sphere.json").read_text())
    tfd = json.loads((HERE / "results/torchfdtd_3d_sphere.json").read_text())
    lam = np.asarray(meep["lam_um"], float)
    f_hz = C0 / (lam * 1e-6)

    def h(rec):
        e_vac = np.asarray(rec["vac"]["E_re"]) + 1j * np.asarray(rec["vac"]["E_im"])
        e_sph = np.asarray(rec["sphere"]["E_re"]) + 1j * np.asarray(rec["sphere"]["E_im"])
        return e_sph / e_vac

    h_meep = h(meep)
    f_t = np.asarray(tfd["vac"]["f_hz"], float)
    h_t = h(tfd)
    h_t = np.interp(f_hz, f_t, h_t.real) + 1j * np.interp(f_hz, f_t, h_t.imag)
    return lam, h_meep, h_t, meep, tfd


def main():
    lam, h_meep, h_t, meep, tfd = load()
    rel = np.abs(h_t - h_meep) / np.abs(h_meep)
    ph = np.degrees(np.angle(h_meep / h_t))
    core = (lam >= CORE[0]) & (lam <= CORE[1])
    worst = int(np.argmax(rel))
    summary = {
        "scene": "3D 1x1x1 um, 10 nm Yee grid (1e6 cells), PML 8 cells, sphere r=0.15 um n=2.0, "
                 "point Ez source at (-0.3,0,0), point monitor at (0.3,0,0), H = E_sphere/E_vac",
        "core_band_um": list(CORE),
        "meep": {"version": "1.36.0 (nompi, single process)", "until": 16.0,
                 "wall_s": {"vac": meep["vac"]["wall_s"], "sphere": meep["sphere"]["wall_s"]}},
        "torchfdtd": {"version": "1.8.2", "backend": "cuda, torch kernels (no CuPy)",
                      "steps": 4000, "dt_fs": tfd["vac"]["summary"]["dt_fs"],
                      "wall_s": {"vac": tfd["vac"]["wall_s"], "sphere": tfd["sphere"]["wall_s"]}},
        "agreement": {
            "core_median_rel": float(np.median(rel[core])),
            "core_max_rel": float(rel[core].max()),
            "core_max_abs_phase_deg": float(np.abs(ph[core]).max()),
            "worst": {"lam_um": float(lam[worst]), "rel": float(rel[worst]),
                      "note": "band edge: the Gaussian source spectrum is near zero there"},
        },
        "speedup_vac": float(meep["vac"]["wall_s"] / tfd["vac"]["wall_s"]),
        "speedup_sphere": float(meep["sphere"]["wall_s"] / tfd["sphere"]["wall_s"]),
        "per_wavelength": {"lam_um": lam.tolist(), "abs_H_meep": np.abs(h_meep).tolist(),
                           "abs_H_torchfdtd": np.abs(h_t).tolist(), "rel": rel.tolist(),
                           "phase_deg": ph.tolist()},
    }
    (HERE / "results/summary.json").write_text(json.dumps(summary, indent=1))
    print("core band %.2f-%.2f um: median rel %.3f%%  max rel %.3f%%  max |phase| %.2f deg"
          % (CORE[0], CORE[1], 100 * summary["agreement"]["core_median_rel"],
             100 * summary["agreement"]["core_max_rel"], summary["agreement"]["core_max_abs_phase_deg"]))
    print("speedup vac x%.1f  sphere x%.1f" % (summary["speedup_vac"], summary["speedup_sphere"]))


if __name__ == "__main__":
    main()
