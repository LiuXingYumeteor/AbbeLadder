"""Render the cross-solver validation figures from results/summary.json.

    python checks/crosscheck_3d/make_figures.py
"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
S = json.loads((HERE / "results/summary.json").read_text())
W = S["per_wavelength"]
lam = np.asarray(W["lam_um"])
hm = np.asarray(W["abs_H_meep"])
ht = np.asarray(W["abs_H_torchfdtd"])
rel = 100.0 * np.asarray(W["rel"])
ph = np.asarray(W["phase_deg"])

blue, orange, teal = "#2359a3", "#d46225", "#00796f"
ink, muted = "#152e49", "#496078"
plt.rcParams.update({"font.size": 12, "text.color": ink, "axes.labelcolor": muted,
                     "xtick.color": muted, "ytick.color": muted, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False,
                     "axes.edgecolor": "#bccbd7", "axes.axisbelow": True})


def render():
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.5))
    fig.subplots_adjust(left=.085, right=.96, bottom=.09, top=.84, hspace=.67, wspace=.28)
    a, b, c, d = axes.flat
    stats = S["agreement"]
    titles = [
        ("A   Transfer magnitude", "Field ratio   |H|"),
        ("B   Relative difference", f"Core median   {100*stats['core_median_rel']:.2f}%   ·   log scale"),
        ("C   Phase difference", f"Core max |Δφ|   {stats['core_max_abs_phase_deg']:.2f}°   ·   symmetric log"),
        ("D   Runtime per simulation", f"Sphere   {S['speedup_sphere']:.0f}× faster on GPU"),
    ]
    for ax, (title, subtitle) in zip(axes.flat, titles):
        ax.text(0, 1.20, title, transform=ax.transAxes, weight="bold", fontsize=16)
        ax.text(0, 1.065, subtitle, transform=ax.transAxes, color=muted)
        ax.tick_params(which="both", length=0, pad=7)
        ax.grid(axis="x" if ax is d else "y", color="#dce5ed")
        if ax is not d:
            ax.axvspan(.55, .95, color="#e3f4f1", zorder=0)
            ax.set(xlim=(.43, 1.12), xticks=np.arange(.5, 1.11, .1), xlabel="Wavelength (µm)")
    m, = a.plot(lam, hm, color=blue, lw=3, marker="o", ms=7, label="MEEP · CPU")
    t, = a.plot(lam, ht, color=orange, lw=2, ls="--", marker="D", ms=4,
                markeredgecolor="white", label="TorchFDTD · GPU")
    fig.legend(handles=[m, t, Patch(color="#e3f4f1", label="Core band   0.55–0.95 µm")],
               loc="upper center", ncol=3, frameon=False, fontsize=13)
    for ax, values in [(b, rel), (c, ph)]:
        ax.plot(lam, values, color=teal, lw=2.3, marker="o", ms=6, mec="white")
    b.set_yscale("log")
    b.set_yticks([.1, 1, 10, 100], labels=["0.1%", "1%", "10%", "100%"])
    c.set_yscale("symlog", linthresh=.1)
    c.axhline(0, color=muted, lw=.9, zorder=1)
    ticks = [x for x in [-100, -10, -1, -.1, 0, .1, 1, 10, 100] if c.get_ylim()[0] <= x <= c.get_ylim()[1]]
    c.set_yticks(ticks, labels=[f"{x}°" for x in ticks])
    for solver, color, offset in [("meep", blue, .17), ("torchfdtd", orange, -.17)]:
        times = [S[solver]["wall_s"][case] for case in ("vac", "sphere")]
        bars = d.barh(np.array([1, 0])+offset, times, .27, color=color)
        d.bar_label(bars, fmt="%.2f s", padding=5, fontsize=11)
    d.set_yticks([1, 0], labels=["Vacuum", "Sphere"])
    d.set(xlabel="Wall time (s)", xlim=(0, d.get_xlim()[1]*1.22))
    out = HERE / "figures"
    out.mkdir(exist_ok=True)
    fig.savefig(out / "validation.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    render()
