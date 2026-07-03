"""
make_asym_optimal.py
====================
Reads asym_results.json and draws a 2-panel summary of the optimal-green study:
  (a) optimal fixed-signal green durations (E-W and N-S) vs the flow ratio k;
  (b) best-case headline wait (max of the two axes) for the optimal fixed signal
      vs the adaptive officer at p=0, vs k.
"""
from __future__ import annotations

import json
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.normpath(os.path.join(HERE, "..", "figures"))

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["DejaVu Serif", "Times New Roman"],
    "mathtext.fontset": "dejavuserif", "font.size": 11, "axes.titlesize": 12,
    "axes.labelsize": 10.5, "legend.fontsize": 9, "axes.grid": True,
    "grid.alpha": 0.2, "grid.linewidth": 0.6, "axes.spines.top": False,
    "axes.spines.right": False, "figure.dpi": 120,
})
C_EW = "#1b6ca8"
C_NS = "#e76f51"
C_FIX = "#1b6ca8"
C_VIG = "#d8572a"


def main():
    with open(os.path.join(FIG_DIR, "asym_results.json")) as f:
        res = json.load(f)
    ks = [2, 5, 10, 100]
    g_ew = [res[str(k)]["fixed"]["g_ew"] for k in ks]
    g_ns = [res[str(k)]["fixed"]["g_ns"] for k in ks]
    cyc = [res[str(k)]["fixed"]["cycle"] for k in ks]
    fixed_max = [res[str(k)]["fixed"]["max_wait"] for k in ks]
    vig_max = [res[str(k)]["err_curve"][0][1] for k in ks]  # p=0 entry
    xpos = np.arange(len(ks))

    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.4))

    w = 0.38
    a.bar(xpos - w / 2, g_ew, w, color=C_EW, label="E-W green (3 lanes)")
    a.bar(xpos + w / 2, g_ns, w, color=C_NS, label="N-S green (2 lanes)")
    for i, c in enumerate(cyc):
        a.text(xpos[i], max(g_ew[i], g_ns[i]) + 1.5, f"cycle {c:.0f}s",
               ha="center", fontsize=8.5, color="#555")
    a.set_xticks(xpos)
    a.set_xticklabels([f"{k}\u00d7" for k in ks])
    a.set_xlabel("flow ratio  k = E-W / N-S")
    a.set_ylabel("optimal green duration  (s)")
    a.set_title("(a) Optimal fixed-signal split")
    a.set_ylim(0, max(g_ew) * 1.25)
    a.legend(loc="upper left")

    b.plot(xpos, fixed_max, "-s", color=C_FIX, lw=2, ms=7,
           label="optimal fixed signal")
    b.plot(xpos, vig_max, "-o", color=C_VIG, lw=2, ms=7,
           label="adaptive officer (p = 0)")
    for i in range(len(ks)):
        b.annotate(f"{fixed_max[i]/vig_max[i]:.1f}\u00d7",
                   (xpos[i], (fixed_max[i] + vig_max[i]) / 2),
                   ha="center", va="center", fontsize=8.5, color="#333",
                   bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    b.set_xticks(xpos)
    b.set_xticklabels([f"{k}\u00d7" for k in ks])
    b.set_xlabel("flow ratio  k = E-W / N-S")
    b.set_ylabel("headline wait  max(NS, EW)  (s)")
    b.set_title("(b) Best achievable wait")
    b.set_ylim(0, max(fixed_max) * 1.2)
    b.legend(loc="lower left")

    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(FIG_DIR, f"fig_asym_optimal.{ext}"), bbox_inches="tight")
    plt.close(fig)
    print("saved fig_asym_optimal")


if __name__ == "__main__":
    main()
