"""Render the cross-solver validation figures from results/summary.json.

    python checks/crosscheck_3d/make_figures.py
"""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
S = json.loads((HERE / "results/summary.json").read_text())
W = S["per_wavelength"]
lam = np.asarray(W["lam_um"])
hm = np.asarray(W["abs_H_meep"])
ht = np.asarray(W["abs_H_torchfdtd"])
rel = 100.0 * np.asarray(W["rel"])
ph = np.asarray(W["phase_deg"])

BLUE, ORANGE = "#257de0", "#f47230"
INK, INK2, GRID, SURF = "#191919", "#666666", "#e4e4e4", "#ffffff"
CORE = (0.55, 0.95)


def style(ax):
    ax.set_facecolor(SURF)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
        ax.spines[s].set_linewidth(0.8)
    ax.tick_params(colors=INK2, labelsize=9, length=3, width=0.8)
    ax.grid(True, color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.xaxis.label.set_color(INK)
    ax.yaxis.label.set_color(INK)
    ax.title.set_color(INK)


def fig_transfer():
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 3.7), dpi=200,
                             gridspec_kw={"width_ratios": [1.25, 1, 1], "wspace": 0.33})
    fig.patch.set_facecolor(SURF)

    ax = axes[0]
    style(ax)
    ax.axvspan(*CORE, color="#f1f1f1", zorder=1)
    ax.plot(lam, hm, color=BLUE, lw=2, marker="o", ms=4.2, mew=0, zorder=3, label="MEEP 1.36 (CPU)")
    ax.plot(lam, ht, color=ORANGE, lw=2, ls=(0, (5, 3)), marker="s", ms=4.0, mew=0, zorder=4,
            label="TorchFDTD 1.8 (GPU)")
    ax.set_xlim(0.45, 1.1)
    ax.set_xlabel("wavelength (µm)")
    ax.set_ylabel("|H| = |E_sphere / E_vacuum|")
    ax.set_title("(a) transfer function at the monitor", fontsize=10, loc="left")
    ax.legend(frameon=False, fontsize=8.5, labelcolor=INK, loc="upper right", handlelength=2.4)
    ax.text(0.75, 0.88, "core band 0.55–0.95 µm", color=INK2, fontsize=8, ha="center", va="bottom")
    ax.set_ylim(0.8, 4.6)

    ax = axes[1]
    style(ax)
    ax.axvspan(*CORE, color="#f1f1f1", zorder=1)
    ax.semilogy(lam, rel, color=BLUE, lw=2, marker="o", ms=4.2, mew=0, zorder=3)
    ax.set_xlim(0.45, 1.1)
    ax.set_ylim(0.02, 300)
    ax.set_xlabel("wavelength (µm)")
    ax.set_ylabel("relative difference (%)")
    ax.set_title("(b) |H| disagreement (log scale)", fontsize=10, loc="left")
    d = S["agreement"]
    ax.text(0.97, 0.95, f"core band: median {100*d['core_median_rel']:.2f}%\n"
                        f"max {100*d['core_max_rel']:.2f}%",
            transform=ax.transAxes, fontsize=8, color=INK, ha="right", va="top")
    ax.annotate("band edge:\nsource spectrum ≈ 0", xy=(0.455, rel[0]), xytext=(0.50, 20),
                fontsize=7.5, color=INK2,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))

    ax = axes[2]
    style(ax)
    ax.axvspan(*CORE, color="#f1f1f1", zorder=1)
    ax.set_yscale("symlog", linthresh=0.1, linscale=0.8)
    ax.plot(lam, ph, color=BLUE, lw=2, marker="o", ms=4.2, mew=0, zorder=3)
    ax.axhline(0, color=INK2, lw=0.8, zorder=2)
    ax.set_xlim(0.45, 1.1)
    ax.set_ylim(-120, 120)
    ax.set_yticks([-10, -1, -0.1, 0, 0.1, 1, 10])
    ax.set_yticklabels(["−10", "−1", "−0.1", "0", "0.1", "1", "10"])
    ax.set_xlabel("wavelength (µm)")
    ax.set_ylabel("phase difference (°)")
    ax.set_title("(c) phase of H_meep / H_torchfdtd", fontsize=10, loc="left")
    ax.text(0.97, 0.95, f"core band: ≤ {d['core_max_abs_phase_deg']:.2f}°",
            transform=ax.transAxes, fontsize=8, color=INK, ha="right", va="top")

    fig.savefig(HERE / "figures/transfer_function.png", bbox_inches="tight", facecolor=SURF)
    plt.close(fig)


def fig_timing():
    fig, ax = plt.subplots(figsize=(6.4, 3.2), dpi=200)
    fig.patch.set_facecolor(SURF)
    style(ax)
    groups = ["vacuum", "sphere"]
    m = [S["meep"]["wall_s"]["vac"], S["meep"]["wall_s"]["sphere"]]
    t = [S["torchfdtd"]["wall_s"]["vac"], S["torchfdtd"]["wall_s"]["sphere"]]
    x = np.arange(2)
    w = 0.34
    b1 = ax.bar(x - w / 2 - 0.01, m, w, color=BLUE, zorder=3, label="MEEP 1.36 (CPU, 1 process)")
    b2 = ax.bar(x + w / 2 + 0.01, t, w, color=ORANGE, zorder=3, label="TorchFDTD 1.8 (GPU)")
    for bars in (b1, b2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() * 1.04, f"{b.get_height():.2f} s",
                    ha="center", va="bottom", fontsize=8, color=INK)
    ax.set_xticks(x)
    ax.set_xticklabels(groups)
    ax.set_ylabel("wall time per run (s)")
    ax.set_title(f"Wall time per run (1 µm³, 10 nm, 10⁶ cells) — ×{S['speedup_sphere']:.0f} faster with the sphere",
                 fontsize=9.5, loc="left")
    ax.set_ylim(0, max(m) * 1.18)
    ax.legend(frameon=False, fontsize=8.5, labelcolor=INK, loc="upper left")
    fig.savefig(HERE / "figures/timing.png", bbox_inches="tight", facecolor=SURF)
    plt.close(fig)


if __name__ == "__main__":
    fig_transfer()
    fig_timing()
    print("wrote", HERE / "figures/transfer_function.png", "and", HERE / "figures/timing.png")
