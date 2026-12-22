"""pytest: the stored cross-solver numbers are consistent and within tolerance (numpy only)."""
import importlib.util
import json
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
SUMMARY = HERE / "results/summary.json"


def _compare_module():
    spec = importlib.util.spec_from_file_location("crosscheck_compare", HERE / "compare.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_summary_agreement():
    s = json.loads(SUMMARY.read_text())
    a = s["agreement"]
    assert a["core_median_rel"] < 0.005       # < 0.5 %
    assert a["core_max_rel"] < 0.02           # < 2 %
    assert a["core_max_abs_phase_deg"] < 1.0  # < 1 degree


def test_summary_matches_raw_results():
    s = json.loads(SUMMARY.read_text())
    mod = _compare_module()
    lam, h_meep, h_t, _, _ = mod.load()
    rel = np.abs(h_t - h_meep) / np.abs(h_meep)
    ph = np.degrees(np.angle(h_meep / h_t))
    core = (lam >= s["core_band_um"][0]) & (lam <= s["core_band_um"][1])
    a = s["agreement"]
    assert np.isclose(np.median(rel[core]), a["core_median_rel"], rtol=1e-9)
    assert np.isclose(rel[core].max(), a["core_max_rel"], rtol=1e-9)
    assert np.isclose(np.abs(ph[core]).max(), a["core_max_abs_phase_deg"], rtol=1e-9)
    w = int(np.argmax(rel))
    assert np.isclose(lam[w], a["worst"]["lam_um"])
    assert len(s["per_wavelength"]["lam_um"]) == 40
