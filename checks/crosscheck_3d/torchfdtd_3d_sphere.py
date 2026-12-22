"""TorchFDTD 3D half of the cross-solver check (GPU).  Writes results/torchfdtd_3d_sphere.json.

Needs the separate TorchFDTD venv:  /root/autodl-tmp/torchfdtd-env/bin/python checks/crosscheck_3d/torchfdtd_3d_sphere.py
Same scene as meep_3d_sphere.py.  Subpixel interfaces need Yee material sampling.
The pulse of pulse_cycles=3 is centred at 4*sigma = 12 cycles (~28 fs) and ends near
56 fs, so 4000 steps (76 fs at dt=0.0191 fs) are needed; 1000 steps truncate it.
"""
import json
import pathlib
import time

import numpy as np
from torchfdtd import Project, Region, Structure, Source, Monitor, Simulation, models as M

HERE = pathlib.Path(__file__).resolve().parent
C0 = 299792458.0
LAM = np.linspace(0.45, 1.1, 40)
# TorchFDTD requires strictly increasing custom frequencies -> descending wavelength
FREQS_HZ = [C0 / (l * 1e-6) for l in LAM[::-1]]


def build(with_sphere):
    return Project(
        name=f"cmp3d_{'sphere' if with_sphere else 'vac'}",
        region=Region(dimension="3d", size=(1.0, 1.0, 1.0), mesh=0.01, steps=4000,
                      backend="cuda", cuda_kernel="auto", pml_cells=8, precision="float32",
                      interface_method="subpixel", material_sampling="yee"),
        structures=[Structure(name="sphere", kind="sphere", radius=0.15, center=(0, 0, 0),
                              material="SiN (constant n)")] if with_sphere else [],
        sources=[Source(center=(-0.3, 0, 0), wavelength=0.7, component="Ez",
                        pulse="gaussian", pulse_cycles=3)],
        monitors=[Monitor(name="probe", center=(0.3, 0, 0), component="Ez",
                          spectrum=M.SpectrumSettings(sampling="custom",
                                                      custom_frequencies_hz=FREQS_HZ,
                                                      apodization="none"))],
    )


def main():
    out = {}
    for key, with_sphere in (("vac", False), ("sphere", True)):
        t0 = time.time()
        res = Simulation(build(with_sphere)).run()
        wall = time.time() - t0
        sp = res.spectra[0]
        out[key] = {"wall_s": wall, "f_hz": list(sp["frequency_hz"]),
                    "E_re": list(np.asarray(sp["value"]).real),
                    "E_im": list(np.asarray(sp["value"]).imag),
                    "summary": {k: res.summary.get(k) for k in ("cells", "dt_fs", "shape", "mesh_type")}}
        print(f"{key}: wall {wall:.2f} s, cells {res.summary.get('cells')}, "
              f"dt {res.summary.get('dt_fs'):.4f} fs")
    (HERE / "results/torchfdtd_3d_sphere.json").write_text(json.dumps(out))


if __name__ == "__main__":
    main()
