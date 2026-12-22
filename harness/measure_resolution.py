"""Reference resolution measurement for AbbeLadder L1 (resolution calibration).

Host-side scoring code.  Pure numpy/scipy and no simulator dependency, so the same
functions are validated on analytic ground truth in ``checks/test_resolution.py``.
The agent is never given this module; it has to build its own measurement.

Conventions
-----------
* lengths are nanometres (nm), spatial frequencies are cycles/nm;
* a *profile* is a 1-D array sampled uniformly with step ``step_nm``;
* an *image* is a 2-D array with square pixels of size ``pixel_nm`` and the optical
  axis / peak of interest near the array centre;
* ``resolution_nm = 1 / f_cut`` (the period of the highest resolvable spatial
  frequency), which is the convention of the seed paper ("resolution = lambda / f").

The three measurement protocols mirror what the seed paper and its 2026 follow-up
actually report, so the benchmark can tell "what was claimed" from "what was
measured":

* M1 two-point dip ratio (Rayleigh-type), ``two_point_dip`` / ``crossing_separation``;
* M2 stripe-edge effective resolution, ``fit_stripe_fwhm`` (rectangle convolved with a
  Gaussian response; the method of the authors' later striped-edge paper);
* M3 point-spread-function MTF cutoff, ``radial_mtf`` / ``mtf_cutoff``.

Nothing here decides whether a resolution *claim* is supported; that is a host-side
verdict that compares these numbers with the artifact and the hidden target.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares
from scipy.special import erf

#: Dip-to-peak ratio at the classical Rayleigh separation of two Airy patterns.
RAYLEIGH_DIP = 0.735

#: 2 * sqrt(2 ln 2): Gaussian FWHM in units of sigma.
FWHM_PER_SIGMA = 2.0 * np.sqrt(2.0 * np.log(2.0))


# --------------------------------------------------------------------------- M1
def two_point_dip(profile, i_left, i_right, half_window=None):
    """Dip-to-peak ratio of a two-point profile.

    ``i_left`` / ``i_right`` are the sample indices nearest the two nominal emitter
    positions (calibration standards are labelled, so the nominal positions are
    known).  The two reconstruction peaks are searched within ``half_window``
    samples around them; the valley is the minimum strictly between the peaks.

    Returns a dict with ``ratio = valley / mean(peak_left, peak_right)`` and the
    peak / valley indices and heights.  ``ratio`` is 1.0 when the two peaks merge
    into one and tends to 0 as the pair separates; the pair is resolved when
    ``ratio <= criterion`` (see ``is_resolved``).
    """
    y = np.asarray(profile, dtype=float)
    n = y.shape[0]
    if n < 3:
        raise ValueError("profile needs at least 3 samples")
    if not np.all(np.isfinite(y)):
        raise ValueError("profile contains non-finite values")
    i_left, i_right = int(i_left), int(i_right)
    if not (0 <= i_left < i_right < n):
        raise ValueError(f"need 0 <= i_left < i_right < {n}, got {i_left}, {i_right}")
    if i_right - i_left < 2:
        raise ValueError("the two nominal positions must be at least 2 samples apart")
    if half_window is None:
        half_window = max(1, (i_right - i_left) // 4)
    half_window = int(half_window)
    if half_window < 0:
        raise ValueError("half_window must be non-negative")

    lo = max(0, i_left - half_window)
    hi = min(i_right - 1, i_left + half_window)
    i_p1 = lo + int(np.argmax(y[lo:hi + 1]))
    lo2 = max(i_p1 + 1, i_right - half_window)
    hi2 = min(n - 1, i_right + half_window)
    if lo2 > hi2:
        raise ValueError("peak search windows do not leave a valley between the peaks")
    i_p2 = lo2 + int(np.argmax(y[lo2:hi2 + 1]))
    i_v = i_p1 + 1 + int(np.argmin(y[i_p1 + 1:i_p2]))
    if i_p2 - i_p1 < 2:
        raise ValueError("peaks are adjacent; no valley exists between them")

    p1, p2, v = float(y[i_p1]), float(y[i_p2]), float(y[i_v])
    denom = 0.5 * (p1 + p2)
    ratio = v / denom if denom > 0 else float("nan")
    return {
        "ratio": ratio,
        "peak_left": p1, "peak_right": p2, "valley": v,
        "i_peak_left": i_p1, "i_peak_right": i_p2, "i_valley": i_v,
    }


def is_resolved(ratio, criterion=RAYLEIGH_DIP):
    """True when the two-point dip ratio is at or below ``criterion``."""
    r = float(ratio)
    if not np.isfinite(r):
        return False
    return r <= float(criterion)


def crossing_separation(separations_nm, ratios, criterion=RAYLEIGH_DIP):
    """Separation at which a two-point ladder first meets the dip criterion.

    ``separations_nm`` must be ascending and ``ratios`` the dip ratio measured at
    each separation.  Linear interpolation between the last unresolved and the
    first resolved rung.  Returns a dict:

    * ``separation_nm`` - interpolated crossing, or the end rung when the ladder
      starts already resolved / never resolves;
    * ``status`` - ``"ok"``, ``"below_ladder"`` (smallest rung already resolved),
      ``"above_ladder"`` (never resolved) or ``"empty"``;
    * ``resolved`` - per-rung booleans.
    """
    d = np.asarray(separations_nm, dtype=float)
    r = np.asarray(ratios, dtype=float)
    if d.ndim != 1 or d.shape != r.shape or d.size == 0:
        raise ValueError("separations and ratios must be 1-D arrays of equal non-zero length")
    if not np.all(np.diff(d) > 0):
        raise ValueError("separations must be strictly ascending")
    resolved = (r <= float(criterion)) & np.isfinite(r)
    out = {"resolved": resolved.tolist(), "criterion": float(criterion)}
    if not np.any(np.isfinite(r)):
        out.update(status="empty", separation_nm=float("nan"))
        return out
    if resolved[0]:
        out.update(status="below_ladder", separation_nm=float(d[0]))
        return out
    if not resolved[-1]:
        out.update(status="above_ladder", separation_nm=float(d[-1]))
        return out
    k = int(np.argmax(resolved))          # first resolved rung
    r0, r1 = r[k - 1], r[k]
    if not (np.isfinite(r0) and np.isfinite(r1)) or r0 == r1:
        sep = float(d[k])
    else:
        frac = (r0 - float(criterion)) / (r0 - r1)
        sep = float(d[k - 1] + frac * (d[k] - d[k - 1]))
    out.update(status="ok", separation_nm=sep)
    return out


# --------------------------------------------------------------------------- M2
def _stripe_model(x, amp, center, width, sigma, background):
    """Rectangle of ``width`` convolved with a Gaussian of standard deviation sigma."""
    half = 0.5 * width
    s = np.sqrt(2.0) * sigma
    return background + amp * 0.5 * (erf((x - center + half) / s) - erf((x - center - half) / s))


def fit_stripe_fwhm(x_nm, profile, width_nm=None, sigma0_nm=None):
    """Fit a stripe profile with (rectangle * Gaussian); return the Gaussian FWHM.

    ``width_nm`` - stripe width fixed at the nominal (designed) value when given;
    pass ``None`` to fit it.  The effective resolution is ``FWHM = 2.3548 * sigma``.
    """
    x = np.asarray(x_nm, dtype=float)
    y = np.asarray(profile, dtype=float)
    if x.ndim != 1 or x.shape != y.shape or x.size < 8:
        raise ValueError("x and profile must be 1-D arrays of equal length >= 8")
    if not (np.all(np.isfinite(x)) and np.all(np.isfinite(y))):
        raise ValueError("x and profile must be finite")
    if not np.all(np.diff(x) > 0):
        raise ValueError("x must be strictly ascending")

    span = float(x[-1] - x[0])
    background0 = float(np.min(y))
    amp0 = float(np.max(y) - background0)
    if not amp0 > 0:
        raise ValueError("profile has no positive contrast")
    w0 = float(width_nm) if width_nm is not None else 0.5 * span
    c0 = float(x[int(np.argmax(y))])
    if sigma0_nm is None:
        sigma0_nm = max(float(np.mean(np.diff(x))), w0 / 6.0)
    s0 = float(sigma0_nm)

    if width_nm is None:
        p0 = [amp0, c0, w0, s0, background0]
        lo = [0.0, x[0] - 0.25 * span, 0.1 * float(np.mean(np.diff(x))), 1e-6 * span, -np.inf]
        hi = [np.inf, x[-1] + 0.25 * span, span, span, np.inf]
        def resid(p):
            return _stripe_model(x, *p) - y
    else:
        p0 = [amp0, c0, s0, background0]
        lo = [0.0, x[0] - 0.25 * span, 1e-6 * span, -np.inf]
        hi = [np.inf, x[-1] + 0.25 * span, span, np.inf]
        def resid(p):
            return _stripe_model(x, p[0], p[1], float(width_nm), p[2], p[3]) - y

    fit = least_squares(resid, p0, bounds=(lo, hi), method="trf", max_nfev=4000)
    if width_nm is None:
        amp, center, width, sigma, background = fit.x
    else:
        amp, center, sigma, background = fit.x
        width = float(width_nm)
    rms = float(np.sqrt(np.mean(fit.fun ** 2)))
    return {
        "sigma_nm": float(sigma),
        "fwhm_nm": float(FWHM_PER_SIGMA * sigma),
        "width_nm": float(width),
        "center_nm": float(center),
        "amplitude": float(amp),
        "background": float(background),
        "rms": rms,
    }


# --------------------------------------------------------------------------- M3
def radial_mtf(psf, pixel_nm):
    """Radially averaged modulation transfer function |OTF(f)| of a PSF image.

    The PSF is zero-padded to at least twice its size to avoid wrap-around, then
    Fourier transformed; the MTF is normalised to 1 at zero frequency and averaged
    over annuli of width ``1 / (N_pad * pixel_nm)``.  Returns ``(freq, mtf)`` with
    ``freq`` in cycles/nm, ascending, starting at 0.
    """
    a = np.asarray(psf, dtype=float)
    if a.ndim != 2:
        raise ValueError("psf must be a 2-D array")
    if not np.all(np.isfinite(a)):
        raise ValueError("psf contains non-finite values")
    if float(np.sum(a)) <= 0:
        raise ValueError("psf total intensity must be positive")
    if pixel_nm <= 0:
        raise ValueError("pixel_nm must be positive")
    ny, nx = a.shape
    side = max(64, 2 * max(ny, nx))
    n_pad = 1 << int(np.ceil(np.log2(side)))
    pad = np.zeros((n_pad, n_pad), dtype=float)
    pad[:ny, :nx] = a
    # locate the PSF peak and roll it to the array corner so the padded image is
    # centred on the origin (the FFT shift is then a pure phase, not an amplitude).
    iy, ix = np.unravel_index(int(np.argmax(a)), a.shape)
    pad = np.roll(pad, (-iy, -ix), axis=(0, 1))
    otf = np.fft.fft2(pad)
    otf = otf / otf[0, 0]
    mtf = np.abs(otf)

    fy = np.fft.fftfreq(n_pad, d=pixel_nm)
    fx = np.fft.fftfreq(n_pad, d=pixel_nm)
    rr = np.sqrt(fy[:, None] ** 2 + fx[None, :] ** 2).ravel()
    mm = mtf.ravel()
    df = 1.0 / (n_pad * pixel_nm)
    nb = int(np.floor(0.5 / pixel_nm / df)) + 1
    bins = np.minimum((rr / df + 1e-9).astype(int), nb - 1)
    sums = np.bincount(bins, weights=mm, minlength=nb)
    counts = np.bincount(bins, minlength=nb)
    freq = np.arange(nb) * df
    good = counts > 0
    return freq[good], (sums[good] / counts[good])


def mtf_cutoff(psf, pixel_nm, level=0.1, smooth_bins=3):
    """Highest spatial frequency at which the radial MTF is still >= ``level``.

    Returns ``{"f_cut_per_nm", "resolution_nm", "level", "freq", "mtf"}`` with
    ``resolution_nm = 1 / f_cut_per_nm``.  The radial MTF is averaged over
    ``smooth_bins`` neighbouring bins first so a single noisy annulus cannot set
    the cutoff.  Returns ``nan`` for the frequency when the MTF never drops to the
    level inside the sampled band (the PSF is then not sampling-limited).
    """
    freq, mtf = radial_mtf(psf, pixel_nm)
    if freq.size == 0:
        raise ValueError("empty MTF")
    k = max(1, int(smooth_bins))
    kernel = np.ones(k) / k
    sm = np.convolve(mtf, kernel, mode="same")
    above = sm >= float(level)
    if not np.any(above):
        return {"f_cut_per_nm": float("nan"), "resolution_nm": float("nan"),
                "level": float(level), "status": "below_band", "freq": freq, "mtf": mtf}
    # outermost crossing from above the level to below it
    cross = np.nonzero(above[:-1] & ~above[1:])[0]
    if cross.size == 0:
        return {"f_cut_per_nm": float("nan"), "resolution_nm": float("nan"),
                "level": float(level), "status": "above_band", "freq": freq, "mtf": mtf}
    i = int(cross[-1])
    m0, m1 = float(sm[i]), float(sm[i + 1])
    frac = (m0 - float(level)) / (m0 - m1) if m0 != m1 else 0.0
    f_cut = float(freq[i] + frac * (freq[i + 1] - freq[i]))
    res = float(1.0 / f_cut) if f_cut > 0 else float("inf")
    return {"f_cut_per_nm": f_cut, "resolution_nm": res,
            "level": float(level), "status": "ok", "freq": freq, "mtf": mtf}
