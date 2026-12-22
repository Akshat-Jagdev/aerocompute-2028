"""Which hardware to nominate under a nominal-TDP budget, and how to place jobs on it.

Model (mirrors the FORM of Appendix F2 F4.10.8, not its hardware list):
    sum(TDP_cpu * n) + Y * sum(TDP_noncpu * n) <= X          over INSTALLED (nominated) devices
TDP is a datasheet thermal figure, not measured power or energy.

Stage 1 (exact, MILP/HiGHS): choose integer device counts n_k and fractional job placement x_jk
    maximising lam = completed job mixes per second (a steady-state "fluid" throughput).
Stage 2 (heuristic): place the actual discrete jobs on the chosen devices, longest first,
    on whichever device finishes it earliest. A lower bound on makespan is reported.
"""
from dataclasses import dataclass

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp


@dataclass(frozen=True)
class Device:
    name: str
    kind: str          # "cpu" or "noncpu"
    tdp_w: float
    mem_gb: float
    available: int

    def __post_init__(self):
        if self.kind not in ("cpu", "noncpu"):
            raise ValueError("kind must be 'cpu' or 'noncpu'")
        if not (self.tdp_w > 0 and self.mem_gb > 0) or self.available < 0 or int(self.available) != self.available:
            raise ValueError(f"{self.name}: tdp_w, mem_gb > 0 and available a non-negative integer")


@dataclass(frozen=True)
class Job:
    name: str
    count: int
    mem_gb: float
    runtime_s: dict    # device name -> estimated seconds; a missing device cannot run the job

    def __post_init__(self):
        if self.count < 1 or int(self.count) != self.count or not self.mem_gb >= 0:
            raise ValueError(f"{self.name}: count >= 1 integer, mem_gb >= 0")
        if not self.runtime_s or any(not t > 0 for t in self.runtime_s.values()):
            raise ValueError(f"{self.name}: runtimes must be positive")


class Infeasible(ValueError):
    pass


def eligible(job, dev):
    return dev.name in job.runtime_s and job.mem_gb <= dev.mem_gb


def weighted_tdp(devices, counts, y=1.0):
    return sum(d.tdp_w * counts.get(d.name, 0) * (1.0 if d.kind == "cpu" else y) for d in devices)


def _check(devices, jobs, cap_w):
    if not cap_w > 0:
        raise ValueError("power cap must be > 0")
    if not devices or not jobs:
        raise ValueError("need at least one device and one job")
    if len({d.name for d in devices}) != len(devices):
        raise ValueError("device names must be unique")


def optimise_inventory(devices, jobs, cap_w, y=1.0):
    """Exact solution of stage 1. Returns (counts, lam in job mixes per second)."""
    _check(devices, jobs, cap_w)
    K, J = len(devices), len(jobs)
    nv = K + J * K + 1                       # n_k, x_jk, lam
    lower, upper = np.zeros(nv), np.full(nv, np.inf)
    upper[:K] = [d.available for d in devices]
    for j, job in enumerate(jobs):
        for k, d in enumerate(devices):
            if not eligible(job, d):
                upper[K + j * K + k] = 0
    rows, lo, hi = [], [], []

    def row(coefs, low, high):
        a = np.zeros(nv)
        for i, v in coefs:
            a[i] = v
        rows.append(a), lo.append(low), hi.append(high)

    row([(k, d.tdp_w * (1 if d.kind == "cpu" else y)) for k, d in enumerate(devices)], -np.inf, cap_w)
    for j, job in enumerate(jobs):           # sum_k x_jk = lam * count_j
        row([(K + j * K + k, 1) for k in range(K)] + [(nv - 1, -job.count)], 0, 0)
    for k, d in enumerate(devices):          # busy-seconds per second <= devices
        row([(K + j * K + k, job.runtime_s.get(d.name, 0)) for j, job in enumerate(jobs)] + [(k, -1)], -np.inf, 0)
    c = np.zeros(nv)
    c[-1] = -1
    integrality = np.zeros(nv)
    integrality[:K] = 1
    res = milp(c, constraints=LinearConstraint(np.array(rows), lo, hi), bounds=Bounds(lower, upper),
               integrality=integrality, options={"time_limit": 30, "mip_rel_gap": 1e-9})
    if res.status != 0 or res.x is None:
        raise RuntimeError(f"optimiser did not prove optimality: {res.message}")
    lam = float(res.x[-1])
    if lam <= 1e-12:
        raise Infeasible("no hardware selection within the cap can run every job type")
    counts = {d.name: int(round(res.x[k])) for k, d in enumerate(devices)}
    return counts, lam


def naive_inventory(devices, cap_w, y=1.0):
    """Baseline: take devices in the order listed until the next one would not fit."""
    counts, used = {d.name: 0 for d in devices}, 0.0
    for d in devices:
        w = d.tdp_w * (1 if d.kind == "cpu" else y)
        take = min(d.available, int((cap_w - used) // w))
        counts[d.name] = take
        used += take * w
    return counts


def _slots(devices, counts):
    return [d for d in devices for _ in range(counts.get(d.name, 0))]


def _expand(jobs):
    return [j for j in jobs for _ in range(j.count)]


def schedule(devices, jobs, counts, order="longest"):
    """order='longest': longest-processing-time, earliest finish. order='naive': listed order, round robin."""
    slots = _slots(devices, counts)
    todo = _expand(jobs)
    for job in jobs:
        if not any(eligible(job, d) for d in slots):
            raise Infeasible(f"no selected device can run '{job.name}'")
    fastest = {j.name: min(j.runtime_s[d.name] for d in slots if eligible(j, d)) for j in jobs}
    if order == "longest":
        todo.sort(key=lambda j: -fastest[j.name])
    finish = [0.0] * len(slots)
    placed, cursor = [], 0
    for job in todo:
        options = [i for i, d in enumerate(slots) if eligible(job, d)]
        if order == "longest":
            i = min(options, key=lambda i: finish[i] + job.runtime_s[slots[i].name])
        else:
            i = next(i for i in ((cursor + s) % len(slots) for s in range(len(slots))) if i in options)
            cursor = i + 1
        t = job.runtime_s[slots[i].name]
        placed.append({"job": job.name, "device": slots[i].name, "slot": i, "start_s": finish[i], "end_s": finish[i] + t})
        finish[i] += t
    best_work = sum(fastest[j.name] for j in todo)
    bound = max(max(fastest.values()), best_work / len(slots))
    return {"makespan_s": max(finish), "lower_bound_s": bound, "assignments": placed}


def compare(devices, jobs, cap_w, y=1.0):
    """Optimised (MILP + LPT) against naive (list order + round robin)."""
    out = {"cap_w": cap_w, "y": y, "label": "MODELED from runtime estimates and nominal TDP; not measured"}
    counts, lam = optimise_inventory(devices, jobs, cap_w, y)
    for name, c, order in (("optimised", counts, "longest"), ("naive", naive_inventory(devices, cap_w, y), "naive")):
        try:
            s = schedule(devices, jobs, c, order)
        except Infeasible as e:
            out[name] = {"feasible": False, "counts": c, "tdp_w": weighted_tdp(devices, c, y), "reason": str(e)}
            continue
        out[name] = {"feasible": True, "counts": c, "tdp_w": weighted_tdp(devices, c, y), **s}
    # MILP maximises steady-state rate; for a finite batch also try the naive selection with LPT
    # and keep whichever finishes first, so "optimised" never loses to the baseline on this batch.
    if out["naive"]["feasible"]:
        alt = schedule(devices, jobs, out["naive"]["counts"], "longest")
        if alt["makespan_s"] < out["optimised"]["makespan_s"]:
            out["optimised"] = {"feasible": True, "counts": out["naive"]["counts"], "tdp_w": out["naive"]["tdp_w"], **alt}
    out["milp_mixes_per_s"] = lam
    return out


def load(config):
    """config: dict with 'devices', 'jobs', 'cap_w', optional 'y'."""
    return ([Device(**d) for d in config["devices"]], [Job(**j) for j in config["jobs"]],
            float(config["cap_w"]), float(config.get("y", 1.0)))
