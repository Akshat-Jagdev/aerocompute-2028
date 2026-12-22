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
import math
import random
from dataclasses import dataclass, replace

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
        if not (0 < self.tdp_w < math.inf and self.mem_gb > 0) or self.available < 0 or int(self.available) != self.available:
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
        if not self.runtime_s or any(not 0 < t < math.inf for t in self.runtime_s.values()):
            raise ValueError(f"{self.name}: runtimes must be positive and finite")


class Infeasible(ValueError):
    pass


class OverBudget(Infeasible):
    pass


def eligible(job, dev):
    return dev.name in job.runtime_s and job.mem_gb <= dev.mem_gb


def weighted_tdp(devices, counts, y=1.0):
    if not 0 <= y < math.inf:                    # a negative or NaN weight would let any inventory through
        raise ValueError("y must be a finite number >= 0")
    return sum(d.tdp_w * counts.get(d.name, 0) * (1.0 if d.kind == "cpu" else y) for d in devices)


def check_inventory(devices, counts, cap_w, y=1.0):
    """Is this INSTALLED hardware allowed? Jobs are not an argument: a device costs its rated TDP busy or idle.

    The catalogue stands in for the FIA's TDP list (F4.10.7: only listed devices may be used). Returns the total in watts.
    """
    if not 0 < cap_w < math.inf:
        raise ValueError("power cap must be > 0 and finite")
    available = {d.name: d.available for d in devices}
    for name, n in counts.items():
        if name not in available:
            raise ValueError(f"'{name}' is not in the device catalogue")
        if int(n) != n or not 0 <= n <= available[name]:
            raise ValueError(f"{name}: installed count must be an integer from 0 to {available[name]}")
    total = weighted_tdp(devices, counts, y)
    if total > cap_w * (1 + 1e-9):
        raise OverBudget(f"installed hardware is rated {total:,.0f} W, over the {cap_w:,.0f} W cap (idle devices count)")
    return total


def _check(devices, jobs, cap_w):
    if not 0 < cap_w < math.inf:
        raise ValueError("power cap must be > 0 and finite")
    if not devices or not jobs:
        raise ValueError("need at least one device and one job")
    if len({d.name for d in devices}) != len(devices):
        raise ValueError("device names must be unique")
    if len({j.name for j in jobs}) != len(jobs):
        raise ValueError("job names must be unique")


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

    row([(k, weighted_tdp([d], {d.name: 1}, y)) for k, d in enumerate(devices)], -np.inf, cap_w)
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
    if len({j.name for j in todo}) != len({id(j) for j in todo}):   # names identify jobs from here on
        raise ValueError("job names must be unique")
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


def rebalance(devices, counts, jobs, schedule):
    """Move or swap jobs off the last device to finish until no single exchange helps. Never makes a schedule worse."""
    slots, by_name = _slots(devices, counts), {j.name: j for j in jobs}
    queues = [[] for _ in slots]
    for a in schedule["assignments"]:
        queues[a["slot"]].append(a["job"])

    def cost(names, i):
        return sum(by_name[x].runtime_s[slots[i].name] if eligible(by_name[x], slots[i]) else float("inf") for x in names)

    load = [cost(q, i) for i, q in enumerate(queues)]

    def exchange():
        last = max(range(len(slots)), key=load.__getitem__)
        for out in dict.fromkeys(queues[last]):
            for i in range(len(slots)):
                for back in (None, *dict.fromkeys(queues[i])) if i != last else ():
                    mine, other = list(queues[last]), list(queues[i])
                    mine.remove(out)
                    other.append(out)
                    if back is not None:
                        other.remove(back)
                        mine.append(back)
                    a, b = cost(mine, last), cost(other, i)
                    if max(a, b) < load[last] * (1 - 1e-9):
                        queues[last], queues[i], load[last], load[i] = mine, other, a, b
                        return True
        return False

    while exchange():
        pass
    placed = []
    for i, q in enumerate(queues):
        t = 0.0
        for x in q:
            end = t + by_name[x].runtime_s[slots[i].name]
            placed.append({"job": x, "device": slots[i].name, "slot": i, "start_s": t, "end_s": end})
            t = end
    return {"makespan_s": max(load), "assignments": placed}


def optimise_dispatch(devices, counts, jobs):
    """Best of longest-first and a MILP that splits job types between device types. Both are then rebalanced."""
    best = rebalance(devices, counts, jobs, dispatch(devices, counts, arrival_order(jobs), "lpt"))
    kinds = [d for d in devices if counts.get(d.name, 0)]
    K, J = len(kinds), len(jobs)
    unit = sum(j.count * min(j.runtime_s.values()) for j in jobs)
    rows, lo, hi = np.zeros((J + K, J * K + 1)), np.zeros(J + K), np.zeros(J + K)
    upper = np.full(J * K + 1, np.inf)
    for j, job in enumerate(jobs):               # every job placed once
        rows[j, j * K:(j + 1) * K] = 1
        lo[j] = hi[j] = job.count
        for k, d in enumerate(kinds):            # average load of each device type <= finish time
            upper[j * K + k] = job.count if eligible(job, d) else 0
            rows[J + k, j * K + k] = job.runtime_s.get(d.name, 0) / unit
    for k, d in enumerate(kinds):
        rows[J + k, -1], lo[J + k] = -counts[d.name], -np.inf
    c = np.zeros(J * K + 1)
    c[-1] = 1
    res = milp(c, constraints=LinearConstraint(rows, lo, hi), bounds=Bounds(np.zeros(J * K + 1), upper),
               integrality=[1] * (J * K) + [0], options={"time_limit": 10, "mip_rel_gap": 1e-6})
    if res.x is None:                            # out of time: longest-first is still a valid schedule
        return best
    placed, first_slot = [], 0
    for k, d in enumerate(kinds):
        todo = [job for j, job in enumerate(jobs) for _ in range(int(round(res.x[j * K + k])))]
        if todo:
            placed += [a | {"slot": a["slot"] + first_slot} for a in dispatch([d], counts, todo, "lpt")["assignments"]]
        first_slot += counts[d.name]
    return min(best, rebalance(devices, counts, jobs, {"assignments": placed}), key=lambda r: r["makespan_s"])


def schedule_installed(devices, counts, jobs, cap_w, y=1.0, orders=20):
    """Scheduling only: the installed hardware is given and must already be within the cap.

    FIFO and greedy depend on arrival order, so they are run on several random orders.
    """
    _check(devices, jobs, cap_w)
    tdp = check_inventory(devices, counts, cap_w, y)
    counts = {d.name: counts.get(d.name, 0) for d in devices}
    bound = lower_bound([replace(d, available=counts[d.name]) for d in devices], jobs, cap_w, y)
    best = optimise_dispatch(devices, counts, jobs)
    out = {"counts": counts, "tdp_w": tdp, "cap_w": cap_w, "y": y, "orders": orders, "lower_bound_s": bound,
           "idle_devices": sum(counts.values()) - len({a["slot"] for a in best["assignments"]}),
           "optimised_s": best["makespan_s"], "gap_to_bound": best["makespan_s"] / bound - 1, "assignments": best["assignments"],
           "label": "MODELLED from runtime estimates and rated TDP; not measured"}
    for policy in ("fifo", "greedy"):
        times = sorted(dispatch(devices, counts, arrival_order(jobs, seed), policy)["makespan_s"] for seed in range(orders))
        out[policy] = {"median_s": float(np.median(times)), "min_s": times[0], "max_s": times[-1],
                       "over_optimised": float(np.median(times)) / best["makespan_s"]}
    return out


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
