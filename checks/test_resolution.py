"""Analytic tests for the L1 resolution measurement (§harness/measure_resolution.py).

These are the checks that stop the grader from "looking plausible and being wrong":
each measurement is run against a closed-form case whose answer is known exactly.
numpy/scipy only (no MEEP, no simulator).
"""
import numpy as np
import pytest
from scipy.optimize import brentq

from harness.measure_resolution import (
    FWHM_PER_SIGMA,
    RAYLEIGH_DIP,
    crossing_separation,
    fit_stripe_fwhm,
    is_resolved,
    mtf_cutoff,
    radial_mtf,
    two_point_dip,
)


# ------------------------------------------------------------------ helpers
def _two_gaussians(d_nm, sigma_nm, step_nm=0.5, pad_nm=6.0 * 0.0):
    """Two equal Gaussians separated by d, centred on x = 0."""
    half = 0.5 * (d_nm + 12.0 * sigma_nm) + pad_nm
    x = np.arange(-half, half + step_nm, step_nm)
    y = np.exp(-0.5 * ((x + d_nm / 2) / sigma_nm) ** 2) + \
        np.exp(-0.5 * ((x - d_nm / 2) / sigma_nm) ** 2)
    return x, y


def _analytic_dip(d_nm, sigma_nm):
    """Dip-to-peak ratio of two equal Gaussians separated by d (exact peak height)."""
    from scipy.optimize import minimize_scalar
    f = lambda u: np.exp(-0.5 * ((u - d_nm / 2) / sigma_nm) ** 2) + \
        np.exp(-0.5 * ((u + d_nm / 2) / sigma_nm) ** 2)
    peak = -minimize_scalar(lambda u: -f(u), bounds=(0.0, d_nm / 2), method="bounded").fun
    return 2.0 * np.exp(-d_nm ** 2 / (8.0 * sigma_nm ** 2)) / peak


# ------------------------------------------------------------------ M1
def test_two_point_dip_matches_closed_form():
    sigma, d = 20.0, 80.0
    x, y = _two_gaussians(d, sigma)
    i1 = int(np.argmin(np.abs(x + d / 2)))
    i2 = int(np.argmin(np.abs(x - d / 2)))
    out = two_point_dip(y, i1, i2)
    assert np.isclose(out["ratio"], _analytic_dip(d, sigma), rtol=2e-3)


def test_two_point_dip_tends_to_one_when_merged_and_zero_when_far():
    sigma = 20.0
    x_n, y_near = _two_gaussians(4.0, sigma)
    i1 = int(np.argmin(np.abs(x_n + 2.0)))
    i2 = int(np.argmin(np.abs(x_n - 2.0)))
    near = two_point_dip(y_near, i1, i2)["ratio"]
    assert near > 0.99 and not is_resolved(near)

    x_f, y_far = _two_gaussians(160.0, sigma)
    j1 = int(np.argmin(np.abs(x_f + 80.0)))
    j2 = int(np.argmin(np.abs(x_f - 80.0)))
    far = two_point_dip(y_far, j1, j2)["ratio"]
    assert far < 0.01 and is_resolved(far)


def test_dip_decreases_monotonically_with_separation():
    sigma = 20.0
    ratios = []
    for d in (60.0, 80.0, 100.0, 120.0, 140.0):
        x, y = _two_gaussians(d, sigma)
        i1 = int(np.argmin(np.abs(x + d / 2)))
        i2 = int(np.argmin(np.abs(x - d / 2)))
        ratios.append(two_point_dip(y, i1, i2)["ratio"])
    assert np.all(np.diff(ratios) < 0)


def test_crossing_separation_matches_analytic_rayleigh_root():
    sigma = 20.0
    d_root = brentq(lambda d: _analytic_dip(d, sigma) - RAYLEIGH_DIP, 1.0, 10.0 * sigma)
    ladder = np.arange(30.0, 121.0, 10.0)
    ratios = [_analytic_dip(d, sigma) for d in ladder]
    out = crossing_separation(ladder, ratios)
    assert out["status"] == "ok"
    # linear interpolation error is bounded by half a ladder step
    assert abs(out["separation_nm"] - d_root) <= 0.5 * (ladder[1] - ladder[0])


def test_crossing_separation_end_states():
    ladder = np.array([40.0, 60.0, 80.0, 100.0])
    below = crossing_separation(ladder, np.array([0.1, 0.2, 0.3, 0.4]))
    assert below["status"] == "below_ladder" and below["separation_nm"] == 40.0
    above = crossing_separation(ladder, np.array([0.9, 0.85, 0.8, 0.78]))
    assert above["status"] == "above_ladder" and above["separation_nm"] == 100.0
    with pytest.raises(ValueError):
        crossing_separation(ladder[::-1], np.array([0.4, 0.3, 0.2, 0.1]))


def test_two_point_dip_rejects_bad_input():
    y = np.ones(10)
    with pytest.raises(ValueError):
        two_point_dip(y, 5, 2)             # i_left must be < i_right
    with pytest.raises(ValueError):
        two_point_dip(y, -1, 5)
    with pytest.raises(ValueError):
        two_point_dip([1.0, np.nan, 2.0, 3.0, 4.0], 0, 4)
    with pytest.raises(ValueError):
        two_point_dip([1.0, 2.0], 0, 1)


# ------------------------------------------------------------------ M2
def _stripe(x, width, sigma, amp=1.0, background=0.2, center=0.0):
    from scipy.special import erf
    half = 0.5 * width
    s = np.sqrt(2.0) * sigma
    return background + amp * 0.5 * (erf((x - center + half) / s) - erf((x - center - half) / s))


def test_fit_stripe_fwhm_recovers_sigma_with_width_fixed():
    x = np.arange(-250.0, 250.0 + 0.5, 0.5)
    sigma = 25.0
    y = _stripe(x, 100.0, sigma)
    out = fit_stripe_fwhm(x, y, width_nm=100.0)
    assert np.isclose(out["sigma_nm"], sigma, rtol=1e-3)
    assert np.isclose(out["fwhm_nm"], FWHM_PER_SIGMA * sigma, rtol=1e-3)
    assert out["rms"] < 1e-4


def test_fit_stripe_fwhm_recovers_sigma_with_width_free():
    x = np.arange(-250.0, 250.0 + 0.5, 0.5)
    sigma = 18.0
    y = _stripe(x, 90.0, sigma)
    out = fit_stripe_fwhm(x, y)
    assert np.isclose(out["sigma_nm"], sigma, rtol=5e-3)
    assert np.isclose(out["width_nm"], 90.0, rtol=5e-3)


def test_fwhm_is_independent_of_stripe_width():
    x = np.arange(-300.0, 300.0 + 0.5, 0.5)
    sigma = 20.0
    f1 = fit_stripe_fwhm(x, _stripe(x, 60.0, sigma), width_nm=60.0)["fwhm_nm"]
    f2 = fit_stripe_fwhm(x, _stripe(x, 240.0, sigma), width_nm=240.0)["fwhm_nm"]
    assert np.isclose(f1, f2, rtol=1e-2)


def test_fit_stripe_fwhm_rejects_flat_profile():
    x = np.arange(0.0, 50.0, 1.0)
    with pytest.raises(ValueError):
        fit_stripe_fwhm(x, np.full_like(x, 3.0))
    with pytest.raises(ValueError):
        fit_stripe_fwhm(x[::-1], np.linspace(0, 1, x.size))


# ------------------------------------------------------------------ M3
def _gauss_psf(sigma_nm, pixel_nm, n=129):
    c = (n // 2) * pixel_nm
    ax = (np.arange(n) * pixel_nm) - c
    xx, yy = np.meshgrid(ax, ax)
    return np.exp(-0.5 * (xx ** 2 + yy ** 2) / sigma_nm ** 2)


def _analytic_mtf_cutoff(sigma_nm, level):
    """Gaussian OTF = exp(-2 pi^2 sigma^2 f^2); solve MTF(f) = level."""
    return np.sqrt(-np.log(level) / (2.0 * np.pi ** 2 * sigma_nm ** 2))


def test_radial_mtf_of_gaussian_psf_matches_analytic():
    sigma, pixel = 25.0, 5.0
    psf = _gauss_psf(sigma, pixel)
    f, mtf = radial_mtf(psf, pixel)
    expect = np.exp(-2.0 * np.pi ** 2 * sigma ** 2 * f ** 2)
    core = f <= 2.0 * _analytic_mtf_cutoff(sigma, 0.05)
    assert np.allclose(mtf[core], expect[core], atol=0.02)
    assert np.isclose(mtf[0], 1.0, atol=1e-9)


def test_mtf_cutoff_matches_analytic_gaussian():
    sigma, pixel, level = 25.0, 5.0, 0.1
    psf = _gauss_psf(sigma, pixel)
    out = mtf_cutoff(psf, pixel, level=level)
    assert out["status"] == "ok"
    f_expect = _analytic_mtf_cutoff(sigma, level)
    assert np.isclose(out["f_cut_per_nm"], f_expect, rtol=3e-2)
    assert np.isclose(out["resolution_nm"], 1.0 / out["f_cut_per_nm"])


def test_mtf_cutoff_scales_inversely_with_sigma():
    pixel, level = 5.0, 0.1
    f_small = mtf_cutoff(_gauss_psf(10.0, pixel), pixel, level)["f_cut_per_nm"]
    f_large = mtf_cutoff(_gauss_psf(40.0, pixel), pixel, level)["f_cut_per_nm"]
    assert np.isclose(f_small / f_large, 4.0, rtol=5e-2)


def test_mtf_cutoff_band_edges():
    delta = np.zeros((33, 33))
    delta[16, 16] = 1.0                 # MTF = 1 at every frequency
    assert mtf_cutoff(delta, 5.0, level=0.1)["status"] == "above_band"
    flat = np.ones((33, 33))            # a window, not a PSF: MTF ~ 0 above DC
    assert mtf_cutoff(flat, 5.0, level=0.1)["status"] == "ok"


def test_mtf_cutoff_rejects_bad_psf():
    with pytest.raises(ValueError):
        mtf_cutoff(np.zeros((16, 16)), 5.0)
    with pytest.raises(ValueError):
        mtf_cutoff(np.ones((4, 4)), 0.0)
