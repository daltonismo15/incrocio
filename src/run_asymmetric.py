"""
run_asymmetric.py
=================
Runs the asymmetric-intersection study and prints the result tables.
For each flow ratio k:
  1. optimise the fixed-signal green split (min of the max-wait metric);
  2. optimise the adaptive officer's min-green (its main knob) at p=0;
  3. degrade the officer with several error probabilities.
Saves a JSON with everything for the plotting script.
"""
from __future__ import annotations

import json
import os
from dataclasses import replace

import numpy as np

from asymmetric import P, mc_fixed, mc_vigile, optimize_fixed

HERE = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.normpath(os.path.join(HERE, "..", "figures"))
os.makedirs(FIG_DIR, exist_ok=True)

K_VALUES = [2, 5, 10, 100]
SEEDS_OPT = range(6)
SEEDS_FINAL = range(10)
ERR_GRID = [0.0, 0.05, 0.10, 0.20, 0.35, 0.50]

# grids per k: (g_ns list, g_ew list) and vigile min-green list
GRIDS = {
    2:   (range(3, 41, 3),  range(10, 81, 5),   [4, 8, 12, 16, 20, 26, 32, 40]),
    5:   (range(2, 31, 2),  range(20, 141, 8),  [6, 10, 16, 24, 32, 44, 56]),
    10:  (range(2, 25, 2),  range(30, 191, 10), [15, 25, 35, 45, 55, 70, 90]),
    100: (range(1, 13, 1),  range(60, 401, 20), [4, 6, 10, 15, 22, 30, 45]),
}


def best_vigile_min_green(p0: P, mg_list):
    best = None
    for mg in mg_list:
        r = mc_vigile(replace(p0, min_green=mg), SEEDS_OPT)
        if best is None or r["max_wait"] < best[1]["max_wait"]:
            best = (mg, r)
    return best


def main():
    results = {}
    for k in K_VALUES:
        print(f"\n===== k = {k} =====")
        p = P(k=k)
        lam_ns, lam_ew = p.rates()
        g_ns_grid, g_ew_grid, mg_grid = GRIDS[k]

        fx = optimize_fixed(p, SEEDS_OPT, g_ew_grid, g_ns_grid)
        # refine fixed around the optimum
        gnc, gec = fx["g_ns"], fx["g_ew"]
        fx = optimize_fixed(
            p, SEEDS_FINAL,
            [g for g in range(int(gec) - 8, int(gec) + 9, 2) if g > 0],
            [g for g in range(int(gnc) - 4, int(gnc) + 5, 1) if g > 0],
        )
        print(f"  FIXED optimum: g_ew={fx['g_ew']:.0f}s  g_ns={fx['g_ns']:.0f}s  "
              f"cycle={fx['cycle']:.0f}s  -> wait_ns={fx['wait_ns']:.1f}  "
              f"wait_ew={fx['wait_ew']:.1f}  MAX={fx['max_wait']:.1f}")

        mg, r0 = best_vigile_min_green(p, mg_grid)
        print(f"  VIGILE best min_green={mg}s -> MAX={r0['max_wait']:.1f} "
              f"(wait_ns={r0['wait_ns']:.1f} wait_ew={r0['wait_ew']:.1f})")

        err_curve = []
        for pe in ERR_GRID:
            r = mc_vigile(replace(p, min_green=mg, error_prob=pe), SEEDS_FINAL)
            err_curve.append((pe, r["max_wait"], r["wait_ns"], r["wait_ew"]))
            print(f"    p={pe:4.2f}: MAX={r['max_wait']:7.1f}  "
                  f"(ns={r['wait_ns']:6.1f} ew={r['wait_ew']:6.1f})")

        results[str(k)] = {
            "lam_ns_vph": lam_ns * 3600, "lam_ew_vph": lam_ew * 3600,
            "fixed": fx, "vigile_min_green": mg,
            "err_curve": err_curve,
        }

    with open(os.path.join(FIG_DIR, "asym_results.json"), "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved -> {os.path.join(FIG_DIR, 'asym_results.json')}")


if __name__ == "__main__":
    main()
