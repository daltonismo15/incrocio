"""
make_asym_figure.py
===================
Reads asym_results.json (optimal fixed split + best vigile min-green per k) and
draws a 2x2 panel: max-wait vs officer error rate, with the optimal fixed signal
as the baseline, for k = 2, 5, 10, 100.
"""
from __future__ import annotations

import json
import os
from dataclasses import replace

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from asymmetric import P, simulate_vigile, gen_arrivals

HERE = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.normpath(os.path.join(HERE, "..", "figures"))

ERR = np.array([0.0, 0.02, 0.05, 0.08, 0.12, 0.18, 0.25, 0.35, 0.50])
SEEDS = range(12)

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["DejaVu Serif", "Times New Roman"],
    "mathtext.fontset": "dejavuserif", "font.size": 11, "axes.titlesize": 12,
    "axes.labelsize": 10.5, "legend.fontsize": 9, "axes.grid": True,
    "grid.alpha": 0.2, "grid.linewidth": 0.6, "axes.spines.top": False,
    "axes.spines.right": False, "figure.dpi": 120,
})
C_VIG = "#d8572a"
C_FIX = "#1b6ca8"


def vigile_curve(k, min_green):
    means, cis = [], []
    for pe in ERR:
        vals = []
        for s in SEEDS:
            an, ae = gen_arrivals(P(k=k), s)
            r = simulate_vigile(replace(P(k=k), min_green=min_green, error_prob=pe),
                                an, ae, seed=s)
            vals.append(r["max_wait"])
        vals = np.array(vals)
        means.append(vals.mean())
        cis.append(1.96 * vals.std(ddof=1) / np.sqrt(len(vals)))
    return np.array(means), np.array(cis)


def main():
    with open(os.path.join(FIG_DIR, "asym_results.json")) as f:
        res = json.load(f)

    fig, axes = plt.subplots(2, 2, figsize=(11, 8))
    for ax, k in zip(axes.flat, [2, 5, 10, 100]):
        d = res[str(k)]
        fixed_max = d["fixed"]["max_wait"]
        mg = d["vigile_min_green"]
        m, ci = vigile_curve(k, mg)
        x = ERR * 100

        top = max(fixed_max, m.max()) * 1.12
        ax.axhspan(fixed_max, top * 1.3, color="#c1272d", alpha=0.05, lw=0)
        ax.fill_between(x, m - ci, m + ci, color=C_VIG, alpha=0.18, lw=0)
        ax.plot(x, m, "-o", color=C_VIG, lw=2.0, ms=4,
                label=f"vigile (adaptive), min-green={mg:.0f}s")
        ax.axhline(fixed_max, color=C_FIX, ls=(0, (5, 3)), lw=1.8,
                   label=f"optimal fixed signal "
                         f"(EW {d['fixed']['g_ew']:.0f}s / NS {d['fixed']['g_ns']:.0f}s)")
        # crossover marker
        if m[0] < fixed_max:
            for i in range(1, len(x)):
                if m[i] >= fixed_max:
                    xc = x[i-1] + (x[i]-x[i-1]) * (fixed_max-m[i-1])/(m[i]-m[i-1])
                    ax.plot(xc, fixed_max, "v", color="black", ms=9, zorder=6)
                    ax.annotate(f"{xc:.0f}%", (xc, fixed_max), textcoords="offset points",
                                xytext=(2, 8), fontsize=9)
                    break
        ax.set_ylim(0, top)
        ax.set_title(f"k = {k}   (E-W flow = {k}\u00d7 N-S,  "
                     f"{d['lam_ew_vph']:.0f} vs {d['lam_ns_vph']:.0f} veh/h)")
        ax.set_xlabel("officer error rate p  (%)")
        ax.set_ylabel("max(mean wait NS, EW)  (s)")
        ax.legend(loc="upper left", framealpha=0.93)
    fig.suptitle("Adaptive officer vs optimal fixed signal under asymmetric flow",
                 fontsize=13, y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.985])
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(FIG_DIR, f"fig_asymmetric.{ext}"), bbox_inches="tight")
    plt.close(fig)
    print("saved fig_asymmetric")


if __name__ == "__main__":
    main()
