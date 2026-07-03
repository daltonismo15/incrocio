"""
asymmetric.py
=============
A second study: East-West carries far more traffic than North-South and has more
lanes (3 vs 2). The vigile now drives the signal directly, so there is NO manual
discharge penalty -- officer and fixed signal clear vehicles at the same
saturation rate. Only timing is compared: a fixed green split vs an adaptive one.

Capacity scales with lanes: saturation flow per axis = lanes / headway (veh/s).
With headway 2 s, E-W = 1.5 veh/s, N-S = 1.0 veh/s.

Demand: a total saturation utilisation ``rho`` (kept equal across scenarios) and
a flow ratio ``k`` = lambda_EW / lambda_NS:
    x_ns + x_ew = rho,   x_ew/x_ns = k * s_ns/s_ew
    lambda_ns = x_ns*s_ns,  lambda_ew = x_ew*s_ew

Metric: each driver's wait = time from arrival until the signal turns green for
their axis (0 if they arrive on green). We ignore the queue-discharge shuffle:
every vehicle served in a green is treated as departing at that green's start, so
    wait = max(0, green_start - arrival).
Oversaturation still pushes vehicles to later greens, so lane capacity matters.
Headline metric = max(mean wait N-S, mean wait E-W).

License: MIT
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Dict, Tuple

import numpy as np


@dataclass
class P:
    lanes_ns: int = 2
    lanes_ew: int = 3
    headway: float = 2.0
    clearance: float = 3.0
    rho: float = 0.85
    k: float = 2.0
    sim_time: int = 5400
    warmup: int = 600
    min_green: float = 5.0
    max_green: float = 200.0
    error_prob: float = 0.0
    neglect_extra: float = 12.0

    @property
    def s_ns(self) -> float:
        return self.lanes_ns / self.headway

    @property
    def s_ew(self) -> float:
        return self.lanes_ew / self.headway

    def rates(self) -> Tuple[float, float]:
        r = self.k * self.s_ns / self.s_ew
        x_ns = self.rho / (1.0 + r)
        x_ew = self.rho - x_ns
        return x_ns * self.s_ns, x_ew * self.s_ew


def gen_arrivals(p: P, seed: int) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    lam_ns, lam_ew = p.rates()
    return (rng.poisson(lam_ns, p.sim_time).astype(np.int64),
            rng.poisson(lam_ew, p.sim_time).astype(np.int64))


def _summary(p, waits_ns, waits_ew, q_ns, q_ew) -> Dict[str, float]:
    # Include vehicles still queued at the end (otherwise, under heavy
    # oversaturation, only ancient pre-warmup cars get served and the post-warmup
    # waits look falsely tiny). Their wait so far is sim_time - arrival.
    for a in q_ns:
        if a >= p.warmup:
            waits_ns.append(p.sim_time - a)
    for a in q_ew:
        if a >= p.warmup:
            waits_ew.append(p.sim_time - a)
    wn = np.asarray(waits_ns, float) if waits_ns else np.array([0.0])
    we = np.asarray(waits_ew, float) if waits_ew else np.array([0.0])
    return {"wait_ns": float(wn.mean()), "wait_ew": float(we.mean()),
            "max_wait": float(max(wn.mean(), we.mean())),
            "final_q_ns": len(q_ns), "final_q_ew": len(q_ew)}


def simulate_fixed(p: P, g_ns: float, g_ew: float,
                   arr_ns: np.ndarray, arr_ew: np.ndarray) -> Dict[str, float]:
    c = p.clearance
    C = g_ew + c + g_ns + c
    s_ns, s_ew = p.s_ns, p.s_ew
    q_ns: deque = deque(); q_ew: deque = deque()
    waits_ns: list = []; waits_ew: list = []
    accum_ns = accum_ew = 0.0
    warm = p.warmup
    for t in range(p.sim_time):
        for _ in range(int(arr_ns[t])):
            q_ns.append(t)
        for _ in range(int(arr_ew[t])):
            q_ew.append(t)
        ph = t % C
        if ph < g_ew:
            green, g_start = "ew", t - ph
        elif ph < g_ew + c:
            green = None
        elif ph < g_ew + c + g_ns:
            green, g_start = "ns", t - (ph - (g_ew + c))
        else:
            green = None
        if green == "ew":
            accum_ew += s_ew
            while accum_ew >= 1.0 and q_ew:
                a = q_ew.popleft()
                if a >= warm:
                    w = g_start - a
                    waits_ew.append(w if w > 0 else 0)
                accum_ew -= 1.0
            if not q_ew:
                accum_ew = min(accum_ew, 0.999)
            accum_ns = 0.0
        elif green == "ns":
            accum_ns += s_ns
            while accum_ns >= 1.0 and q_ns:
                a = q_ns.popleft()
                if a >= warm:
                    w = g_start - a
                    waits_ns.append(w if w > 0 else 0)
                accum_ns -= 1.0
            if not q_ns:
                accum_ns = min(accum_ns, 0.999)
            accum_ew = 0.0
        else:
            accum_ns = accum_ew = 0.0
    return _summary(p, waits_ns, waits_ew, q_ns, q_ew)


def simulate_vigile(p: P, arr_ns: np.ndarray, arr_ew: np.ndarray,
                    seed: int = 0) -> Dict[str, float]:
    rng = np.random.default_rng(seed + 10_000)
    c = p.clearance
    s_ns, s_ew = p.s_ns, p.s_ew
    q_ns: deque = deque(); q_ew: deque = deque()
    waits_ns: list = []; waits_ew: list = []
    warm = p.warmup
    current = "ew"; g_start = 0; phase_elapsed = 0.0
    clearance_left = 0.0; neglect_left = 0.0; pending = None
    accum_ns = accum_ew = 0.0
    for t in range(p.sim_time):
        for _ in range(int(arr_ns[t])):
            q_ns.append(t)
        for _ in range(int(arr_ew[t])):
            q_ew.append(t)
        discharging = False
        if clearance_left > 0:
            clearance_left -= 1.0
            if clearance_left <= 0:
                current = pending; phase_elapsed = 0.0
                g_start = t + 1; accum_ns = accum_ew = 0.0
        else:
            phase_elapsed += 1.0
            other = "ns" if current == "ew" else "ew"
            q_cur = q_ew if current == "ew" else q_ns
            q_oth = q_ns if other == "ns" else q_ew
            if neglect_left > 0:
                neglect_left -= 1.0
                discharging = True
            else:
                want = len(q_oth) > 0 and (phase_elapsed >= p.min_green or len(q_cur) == 0)
                want = want or (phase_elapsed >= p.max_green and len(q_oth) > 0)
                if want:
                    if rng.random() < p.error_prob:
                        neglect_left = p.neglect_extra * rng.uniform(0.5, 1.5)
                        discharging = True
                    else:
                        # The decision second is itself the first clearance
                        # second (so total lost time per switch is exactly
                        # `c` seconds, matching the fixed signal). Assumes
                        # c >= 1.
                        pending = other
                        clearance_left = c - 1.0
                        discharging = False
                        if clearance_left <= 0:
                            current = pending; phase_elapsed = 0.0
                            g_start = t + 1; accum_ns = accum_ew = 0.0
                else:
                    discharging = True
        if discharging and clearance_left <= 0 and current is not None:
            if current == "ew":
                accum_ew += s_ew
                while accum_ew >= 1.0 and q_ew:
                    a = q_ew.popleft()
                    if a >= warm:
                        w = g_start - a
                        waits_ew.append(w if w > 0 else 0)
                    accum_ew -= 1.0
                if not q_ew:
                    accum_ew = min(accum_ew, 0.999)
            else:
                accum_ns += s_ns
                while accum_ns >= 1.0 and q_ns:
                    a = q_ns.popleft()
                    if a >= warm:
                        w = g_start - a
                        waits_ns.append(w if w > 0 else 0)
                    accum_ns -= 1.0
                if not q_ns:
                    accum_ns = min(accum_ns, 0.999)
    return _summary(p, waits_ns, waits_ew, q_ns, q_ew)


def mc_fixed(p: P, g_ns, g_ew, seeds) -> Dict[str, float]:
    rows = [simulate_fixed(p, g_ns, g_ew, *gen_arrivals(p, s)) for s in seeds]
    return {key: float(np.mean([r[key] for r in rows])) for key in rows[0]}


def mc_vigile(p: P, seeds) -> Dict[str, float]:
    rows = [simulate_vigile(p, *gen_arrivals(p, s), seed=s) for s in seeds]
    return {key: float(np.mean([r[key] for r in rows])) for key in rows[0]}


def optimize_fixed(p: P, seeds, g_ew_grid, g_ns_grid) -> Dict[str, float]:
    best = None
    arrivals = [gen_arrivals(p, s) for s in seeds]
    for g_ew in g_ew_grid:
        for g_ns in g_ns_grid:
            vals = [simulate_fixed(p, g_ns, g_ew, an, ae) for an, ae in arrivals]
            m = float(np.mean([v["max_wait"] for v in vals]))
            if best is None or m < best["max_wait"]:
                best = {"g_ns": float(g_ns), "g_ew": float(g_ew),
                        "cycle": float(g_ew + g_ns + 2 * p.clearance), "max_wait": m,
                        "wait_ns": float(np.mean([v["wait_ns"] for v in vals])),
                        "wait_ew": float(np.mean([v["wait_ew"] for v in vals])),
                        "final_q_ns": float(np.mean([v["final_q_ns"] for v in vals])),
                        "final_q_ew": float(np.mean([v["final_q_ew"] for v in vals]))}
    return best


if __name__ == "__main__":
    for k in (2, 5, 10, 100):
        p = P(k=k)
        ln, le = p.rates()
        print(f"k={k:3d}: lambda_ns={ln*3600:6.0f}  lambda_ew={le*3600:6.0f} veh/h "
              f"(cap s_ns={p.s_ns*3600:.0f}, s_ew={p.s_ew*3600:.0f} veh/h)")
