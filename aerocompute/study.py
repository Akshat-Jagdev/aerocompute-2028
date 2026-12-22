"""Scheduling experiments. Everything here is MODELLED: hypothetical devices, no measured hardware."""
import heapq
import math
import random
import statistics
from dataclasses import replace

from . import records, scheduler
from .scheduler import Device, Job


def summary(values):
    x = sorted(values)
    return {"n": len(x), "median": statistics.median(x), "p90": x[min(len(x) - 1, math.ceil(0.9 * len(x)) - 1)], "max": x[-1]}


def random_instance(rng):
    """Small random catalogue and batch, small enough for the exact MILP."""
    devices = [Device("cpu-a", "cpu", rng.choice([180, 240, 300]), 512, 2), Device("cpu-b", "cpu", rng.choice([90, 120, 150]), 256, 3),
               Device("acc", "noncpu", rng.choice([300, 400, 500]), 48, 2)]
    jobs = []
    for i in range(3):
        base, speed = rng.uniform(20, 200), rng.uniform(1.5, 8)
        times = {"cpu-a": base, "cpu-b": base * rng.uniform(1.5, 2.2)}
        if i < 2:                                # one job type in three cannot use an accelerator
            times["acc"] = base / speed
        jobs.append(Job(f"job-{i}", rng.randint(1, 3), 16, times))
    return devices, jobs, rng.choice([600, 800, 1000])


def exact_gaps(log, instances=40, seed=2028):
    """How far is each policy from the proven optimum on small random cases?"""
    rng, gaps, failed, unproved = random.Random(seed), {p: [] for p in scheduler.POLICIES}, {p: 0 for p in scheduler.POLICIES}, 0
    for i in range(instances):
        devices, jobs, cap = random_instance(rng)
        try:
            best = scheduler.exact(devices, jobs, cap)["makespan_s"]
        except RuntimeError:
            unproved += 1
            continue
        for name, r in scheduler.compare(devices, jobs, cap, seed=i)["policies"].items():
            if r["feasible"]:
                gaps[name].append(r["makespan_s"] / best - 1)
            else:
                failed[name] += 1
    result = {"gap_to_optimum": {p: summary(g) for p, g in gaps.items() if g}, "gaps": gaps, "infeasible": failed, "not_proved_optimal": unproved}
    records.append(log, "policy-exact", {"instances": instances, "seed": seed}, result)
    return result


def fixed_inventory_gaps(log, instances=100, seed=99):
    """Installed hardware fixed first; how far is each way of scheduling jobs on it from the proven optimum?"""
    rng, gaps, unproved = random.Random(seed), {"fifo": [], "greedy": [], "optimised": []}, 0
    for _ in range(instances):
        devices, jobs, cap = random_instance(rng)
        counts = scheduler.select("optimised", devices, jobs, cap)
        r = scheduler.schedule_installed(devices, counts, jobs, cap)
        try:
            best = scheduler.exact([replace(d, available=counts[d.name]) for d in devices], jobs, cap)["makespan_s"]
        except RuntimeError:
            unproved += 1
            continue
        for k, t in (("fifo", r["fifo"]["median_s"]), ("greedy", r["greedy"]["median_s"]), ("optimised", r["optimised_s"])):
            gaps[k].append(max(0.0, t / best - 1))
    result = {"gap_to_optimum": {k: summary(g) for k, g in gaps.items()}, "not_proved_optimal": unproved}
    records.append(log, "fixed-inventory-exact", {"instances": instances, "seed": seed}, result)
    return result


def fleet(speedup, cpu_only_share, jobs_total=2000):
    """Hypothetical 125 kW catalogue. speedup = accelerator versus one CPU socket on portable work."""
    devices = [Device("hypo-cpu-large", "cpu", 400, 768, 312), Device("hypo-cpu-small", "cpu", 280, 512, 446),
               Device("hypo-acc", "noncpu", 700, 96, 178)]
    locked = round(jobs_total * cpu_only_share)
    jobs = []
    for name, count, portable in (("portable", jobs_total - locked, True), ("cpu-locked", locked, False)):
        for size, share, base in (("short", 0.7, 600), ("long", 0.3, 2400)):
            n = round(count * share)
            if n:
                times = {"hypo-cpu-large": base, "hypo-cpu-small": base * 1.5}
                if portable:
                    times["hypo-acc"] = base / speedup
                jobs.append(Job(f"{name}-{size}", n, 64, times))
    return devices, jobs


def sensitivity(log, speedups=(1.0, 1.5, 1.75, 2.0, 3.0, 5.0, 10.0), shares=(0.0, 0.1, 0.25, 0.5), cap=125_000):
    """When does an accelerator earn its watts? One cell per (speed-up, CPU-locked share)."""
    cells = []
    for speed in speedups:
        for share in shares:
            devices, jobs = fleet(speed, share)
            r = scheduler.compare(devices, jobs, cap)["policies"]
            cell = {"speedup": speed, "cpu_locked_share": share}
            for p in ("cpu-only", "fifo", "greedy", "optimised", "optimised + local search"):
                cell[p] = r[p]["makespan_s"] if r[p]["feasible"] else None
            best = r["optimised"]
            cell |= {"gap_to_bound": best["gap_to_bound"], "counts": best["counts"],
                     "accelerator_tdp_share": best["counts"]["hypo-acc"] * 700 / cap,
                     "gain_vs_cpu_only": cell["cpu-only"] / cell["optimised"]}
            cells.append(cell)
    records.append(log, "policy-sensitivity", {"speedups": list(speedups), "shares": list(shares), "cap_w": cap,
                                               "break_even_speedup": 700 / 400}, {"cells": cells})
    return cells


def replay(assignments, actual):
    """Run fixed per-slot queues with the actual durations."""
    finish = {}
    for a, t in zip(assignments, actual):
        finish[a["slot"]] = finish.get(a["slot"], 0.0) + t
    return max(finish.values())


def shared_queues(assignments, actual, counts):
    """One queue per device type, in plan order. A device takes the next job when its last one really ends,
    so no decision uses a completion that has not happened yet."""
    free = {name: [0.0] * n for name, n in counts.items()}
    for a, t in zip(assignments, actual):
        heapq.heapreplace(free[a["device"]], free[a["device"]][0] + t)
    return max(max(f) for f in free.values() if f)


def estimate_error(log, sigmas=(0.0, 0.1, 0.3, 0.6), trials=8, cap=125_000, seed=2028):
    """Plan on estimates, run on actual times = estimate x lognormal noise (median 1).

    'static' keeps the plan's queue for each device. 'dynamic' keeps only the plan's split between device
    types: devices of one type share a queue. Each job has the same noise under every policy.
    """
    devices, jobs = fleet(4.0, 0.2)
    counts, _ = scheduler.optimise_inventory(devices, jobs, cap)
    order = scheduler.arrival_order(jobs, seed)
    plan = {p: scheduler.dispatch(devices, counts, order, p)["assignments"] for p in ("lpt", "fifo")}
    by_length = sorted(range(len(order)), key=lambda i: -min(order[i].runtime_s.values()))   # same order as the lpt plan
    assert [order[i].name for i in by_length] == [a["job"] for a in plan["lpt"]]
    rng, rows = random.Random(seed), []
    for sigma in sigmas:
        out = {"static": [], "dynamic": [], "fifo static": []}
        for _ in range(trials):
            noise = [rng.lognormvariate(0, sigma) for _ in order]
            actual = {p: [(a["end_s"] - a["start_s"]) * z for a, z in zip(plan[p], zs)]
                      for p, zs in (("fifo", noise), ("lpt", [noise[i] for i in by_length]))}
            out["static"].append(replay(plan["lpt"], actual["lpt"]))
            out["fifo static"].append(replay(plan["fifo"], actual["fifo"]))
            out["dynamic"].append(shared_queues(plan["lpt"], actual["lpt"], counts))
        rows.append({"sigma": sigma, **{k: summary(v) for k, v in out.items()}})
    records.append(log, "policy-estimate-error", {"sigmas": list(sigmas), "trials": trials, "seed": seed, "cap_w": cap}, {"rows": rows, "counts": counts})
    return rows
