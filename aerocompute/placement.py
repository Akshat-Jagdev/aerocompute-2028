"""Runtime dispatch: place jobs on hardware that already exists. Nothing here knows about a power cap or chooses hardware.

  fifo = arrival order, first free device that can run it; greedy = arrival order, earliest finish; lpt = longest first, earliest
  finish; optimise_dispatch = best of lpt and a MILP split, both improved by moving and swapping jobs.
scheduler.py decides which hardware to install; runtime.py feeds measured run times in and executes the result.
"""
import math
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


def eligible(job, dev):
    return dev.name in job.runtime_s and job.mem_gb <= dev.mem_gb


def _slots(devices, counts):
    if len({d.name for d in devices}) != len(devices):
        raise ValueError("device names must be unique")
    for d in devices:
        n = counts.get(d.name, 0)
        if int(n) != n or not 0 <= n <= d.available:
            raise ValueError(f"{d.name}: {n} requested, {d.available} available")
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
