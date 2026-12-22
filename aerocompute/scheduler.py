"""Which hardware to nominate under a rated-TDP budget, and how to place jobs on it.

Model (mirrors the FORM of Appendix F2 F4.10.8, not the FIA's hardware list):
    sum(TDP_cpu * n) + Y * sum(TDP_noncpu * n) <= X          over INSTALLED (nominated) devices
TDP is a datasheet thermal figure, not measured power or energy. An idle device still uses budget.

Objective: finish a fixed batch as early as possible (makespan). Two decisions, kept separate because
hardware nominations change rarely (F4.9.5: at most one change per three months) and dispatch is hourly:
  inventory  optimised = MILP maximising steady-state batch rate; greedy = best throughput per watt first;
             cpu-only = the same MILP with accelerators removed
  dispatch   fifo = arrival order, first free device that can run it; greedy = arrival order, earliest finish;
             lpt = longest first, earliest finish
"""
import random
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
    """MILP: integer device counts and fractional job placement maximising completed batches per second."""
    _check(devices, jobs, cap_w)
    K, J = len(devices), len(jobs)
    nv = K + J * K + 1                       # n_k, x_jk, lam
    lower, upper = np.zeros(nv), np.full(nv, np.inf)
    upper[:K] = [d.available for d in devices]
    for j, job in enumerate(jobs):
        for k, d in enumerate(devices):
            if not eligible(job, d):
                upper[K + j * K + k] = 0
    # solve in units of the batch's total work: in seconds, a long batch has a rate below the solver's tolerances
    unit = sum(j.count * min(j.runtime_s.values()) for j in jobs)
    rows, lo, hi = [], [], []

    def row(coefs, low, high):
        a = np.zeros(nv)
        for i, v in coefs:
            a[i] = v
        rows.append(a), lo.append(low), hi.append(high)

    row([(k, d.tdp_w * (1 if d.kind == "cpu" else y)) for k, d in enumerate(devices)], -np.inf, cap_w)
    for j, job in enumerate(jobs):           # sum_k x_jk = lam * count_j
        row([(K + j * K + k, 1) for k in range(K)] + [(nv - 1, -job.count)], 0, 0)
    for k, d in enumerate(devices):          # busy time per unit time <= devices
        row([(K + j * K + k, job.runtime_s.get(d.name, 0) / unit) for j, job in enumerate(jobs)] + [(k, -1)], -np.inf, 0)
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
    return counts, lam / unit


def greedy_inventory(devices, jobs, cap_w, y=1.0):
    """Baseline: cover every job type once, then buy by throughput per rated watt until nothing fits."""
    _check(devices, jobs, cap_w)
    watts = {d.name: weighted_tdp([d], {d.name: 1}, y) for d in devices}

    def score(d):
        return sum(j.count / j.runtime_s[d.name] for j in jobs if eligible(j, d)) / max(watts[d.name], 1e-12)

    ranked = sorted(devices, key=score, reverse=True)
    counts, used = {d.name: 0 for d in devices}, 0.0
    for job in jobs:
        if any(counts[d.name] and eligible(job, d) for d in devices):
            continue
        pick = next((d for d in ranked if eligible(job, d) and d.available and used + watts[d.name] <= cap_w), None)
        if pick is None:
            raise Infeasible(f"greedy selection cannot cover '{job.name}' within the cap")
        counts[pick.name] += 1
        used += watts[pick.name]
    for d in ranked:
        room = int((cap_w - used + 1e-9) // watts[d.name]) if watts[d.name] else d.available
        take = min(d.available - counts[d.name], room) if score(d) > 0 else 0
        counts[d.name] += take
        used += take * watts[d.name]
    return counts


def _slots(devices, counts):
    return [d for d in devices for _ in range(counts.get(d.name, 0))]


def arrival_order(jobs, seed=0):
    """Job types interleaved at random: a grouped list would flatter or punish FIFO by accident."""
    todo = [j for j in jobs for _ in range(j.count)]
    random.Random(seed).shuffle(todo)
    return todo


def dispatch(devices, counts, todo, policy):
    """Place jobs on the selected devices. Returns makespan and assignments."""
    if policy not in ("fifo", "greedy", "lpt"):
        raise ValueError("policy must be 'fifo', 'greedy' or 'lpt'")
    slots = _slots(devices, counts)
    options = {}
    for job in todo:
        if job.name not in options:
            options[job.name] = [i for i, d in enumerate(slots) if eligible(job, d)]
            if not options[job.name]:
                raise Infeasible(f"no selected device can run '{job.name}'")
    if policy == "lpt":
        best = {name: min(j.runtime_s[slots[i].name] for i in options[name]) for name, j in {j.name: j for j in todo}.items()}
        todo = sorted(todo, key=lambda j: -best[j.name])
    finish, placed = [0.0] * len(slots), []
    for job in todo:
        if policy == "fifo":
            i = min(options[job.name], key=lambda i: finish[i])
        else:
            i = min(options[job.name], key=lambda i: finish[i] + job.runtime_s[slots[i].name])
        t = job.runtime_s[slots[i].name]
        placed.append({"job": job.name, "device": slots[i].name, "slot": i, "start_s": finish[i], "end_s": finish[i] + t})
        finish[i] += t
    return {"makespan_s": max(finish), "assignments": placed}


def improve_inventory(devices, jobs, cap_w, counts, y=1.0, evaluations=200):
    """Hill-climb the MILP inventory on the real finite batch: swap 0-2 units of one type for others.

    The MILP optimises a steady-state rate, which is loose when a batch has few jobs per device.
    """
    todo = arrival_order(jobs)
    best, left = dispatch(devices, counts, todo, "lpt")["makespan_s"], evaluations
    moved = True
    while moved and left > 0:
        moved = False
        for out, drop, into in [(a, k, b) for a in devices for k in (0, 1, 2) for b in devices if a is not b]:
            trial = dict(counts)
            trial[out.name] -= drop
            if trial[out.name] < 0 or left <= 0:
                continue
            unit = weighted_tdp([into], {into.name: 1}, y)
            room = cap_w - weighted_tdp(devices, trial, y)
            trial[into.name] += min(into.available - trial[into.name], int((room + 1e-9) // unit) if unit else into.available)
            if trial[into.name] <= counts[into.name]:
                continue
            left -= 1
            try:
                time = dispatch(devices, trial, todo, "lpt")["makespan_s"]
            except Infeasible:
                continue
            if time < best * (1 - 1e-9):
                best, counts, moved = time, trial, True
                break
    return counts


def lower_bound(devices, jobs, cap_w, y=1.0):
    """No schedule on ANY inventory within the cap can beat this.

    A schedule finishing one batch in T is a feasible point of the rate MILP with rate 1/T, so T >= 1/rate.
    """
    _, rate = optimise_inventory(devices, jobs, cap_w, y)
    return max(1 / rate, max(min(j.runtime_s[d.name] for d in devices if eligible(j, d) and d.available) for j in jobs))


def exact(devices, jobs, cap_w, y=1.0, time_limit=20):
    """Optimal inventory AND assignment in one MILP. Small cases only: one binary per (job, slot)."""
    _check(devices, jobs, cap_w)
    slots = [d for d in devices for _ in range(d.available)]
    todo = [j for j in jobs for _ in range(j.count)]
    S, J = len(slots), len(todo)
    if S * J > 200:
        raise ValueError("exact baseline is limited to 200 job-slot pairs")
    nv = S + J * S + 1                       # installed_s, x_js, makespan
    A, lo, hi = [], [], []

    def row(coefs, low, high):
        r = np.zeros(nv)
        for i, v in coefs:
            r[i] += v
        A.append(r), lo.append(low), hi.append(high)

    upper = np.ones(nv)
    upper[-1] = np.inf
    row([(s, weighted_tdp([d], {d.name: 1}, y)) for s, d in enumerate(slots)], -np.inf, cap_w)
    for j, job in enumerate(todo):
        row([(S + j * S + s, 1) for s in range(S)], 1, 1)
        for s, d in enumerate(slots):
            if eligible(job, d):
                row([(S + j * S + s, 1), (s, -1)], -np.inf, 0)
            else:
                upper[S + j * S + s] = 0
    for s, d in enumerate(slots):
        row([(S + j * S + s, job.runtime_s.get(d.name, 0)) for j, job in enumerate(todo)] + [(nv - 1, -1)], -np.inf, 0)
    c = np.zeros(nv)
    c[-1] = 1
    integrality = np.ones(nv)
    integrality[-1] = 0
    res = milp(c, constraints=LinearConstraint(np.array(A), lo, hi), bounds=Bounds(np.zeros(nv), upper),
               integrality=integrality, options={"time_limit": time_limit, "mip_rel_gap": 1e-9})
    if res.status == 2:
        raise Infeasible("no selection within the cap can run every job")
    if res.status != 0:
        raise RuntimeError(f"exact baseline not proved optimal: {res.message}")
    counts = {d.name: 0 for d in devices}
    for s, d in enumerate(slots):
        counts[d.name] += int(round(res.x[s]))
    return {"makespan_s": float(res.x[-1]), "counts": counts, "tdp_w": weighted_tdp(devices, counts, y)}


POLICIES = {                                 # name: (inventory, dispatch)
    "cpu-only": ("cpu-only", "lpt"),
    "fifo": ("greedy", "fifo"),
    "greedy": ("greedy", "greedy"),
    "optimised inventory, fifo": ("optimised", "fifo"),
    "greedy inventory, lpt": ("greedy", "lpt"),
    "optimised": ("optimised", "lpt"),
    "optimised + local search": ("improved", "lpt"),
}


def select(kind, devices, jobs, cap_w, y=1.0):
    if kind == "greedy":
        return greedy_inventory(devices, jobs, cap_w, y)
    if kind == "improved":
        return improve_inventory(devices, jobs, cap_w, select("optimised", devices, jobs, cap_w, y), y,
                                 200 if sum(d.available for d in devices) <= 50 else 12)
    pool = [d for d in devices if d.kind == "cpu"] if kind == "cpu-only" else devices
    if not pool:
        raise Infeasible("no CPU in the catalogue")
    return {d.name: 0 for d in devices} | optimise_inventory(pool, jobs, cap_w, y)[0]


def compare(devices, jobs, cap_w, y=1.0, seed=0):
    """Every policy on the same arrival order, with a certified gap to the best possible schedule."""
    bound, todo = lower_bound(devices, jobs, cap_w, y), arrival_order(jobs, seed)
    out = {"cap_w": cap_w, "y": y, "seed": seed, "lower_bound_s": bound, "policies": {},
           "label": "MODELLED from runtime estimates and rated TDP; not measured"}
    chosen = {}
    for name, (kind, how) in POLICIES.items():
        try:
            if kind not in chosen:
                chosen[kind] = select(kind, devices, jobs, cap_w, y)
            counts = chosen[kind]
            r = dispatch(devices, counts, todo, how)
        except Infeasible as e:
            out["policies"][name] = {"feasible": False, "reason": str(e)}
            continue
        out["policies"][name] = {"feasible": True, "counts": counts, "tdp_w": weighted_tdp(devices, counts, y),
                                 "gap_to_bound": r["makespan_s"] / bound - 1, **r}
    return out


def load(config):
    """config: dict with 'devices', 'jobs', 'cap_w', optional 'y'."""
    return ([Device(**d) for d in config["devices"]], [Job(**j) for j in config["jobs"]],
            float(config["cap_w"]), float(config.get("y", 1.0)))
