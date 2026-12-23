"""Dispatch on hardware that is really here, from run times measured on it. No power figure, no invented device.

profile   time every job type alone and with all workers busy
calibrate run random batches once each under the optimised rule and note measured / predicted finish time
validate  coverage: fresh random batches, one run each, same rule. Rules: other fresh batches under every rule, several rounds
plan      the tool itself: a batch file in, a placement with a time interval out

The interval is split conformal prediction. With c calibration batches, a new ratio falls between the smallest and largest with
probability (c - 1) / (c + 1), IF it is exchangeable with them: same batch generator, same rule, one run, machine in the same state.
So the interval is given for the optimised rule only, and real batches unlike the random ones have no guarantee.
"""
import json
import math
import os
import random
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from . import bench, elliptic, petsc, placement, records, scheduler, solver, workloads
from .placement import Device, Infeasible, Job

RULES = ("fifo", "greedy", "lpt", "optimised")
SOLO = "optimised-solo"          # the optimised rule fed with run times of jobs timed alone, executed like the others
JOB_TIMEOUT_S = 300


class Worker:
    """A child process that solves one job at a time, asked and answered in JSON lines."""

    def __init__(self, kind, command, first=None, env=None):
        self.kind, self.errors = kind, tempfile.TemporaryFile("w+")
        self.p = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.errors, text=True, env={**os.environ, **(env or {})})
        if first:
            self.p.stdin.write(json.dumps(first) + "\n")

    def ask(self, **request):
        t, late = time.perf_counter(), threading.Timer(JOB_TIMEOUT_S, self.p.kill)
        late.start()
        try:
            self.p.stdin.write(json.dumps(request, default=str) + "\n")
            self.p.stdin.flush()
            line = self.p.stdout.readline()
        except (BrokenPipeError, ValueError):
            line = ""
        finally:
            late.cancel()
        if not line:
            if time.perf_counter() - t >= JOB_TIMEOUT_S:
                raise RuntimeError(f"{self.kind} worker gave no answer within {JOB_TIMEOUT_S} s and was stopped; request: {json.dumps(request, default=str)[:200]}")
            self.errors.seek(0)
            raise RuntimeError(f"{self.kind} worker stopped: {self.errors.read()[-400:] or 'no message'}")
        answer = json.loads(line)
        if "failed" in answer:
            raise RuntimeError(f"{self.kind} worker: {answer['failed']}")
        return time.perf_counter() - t, answer


class Pool:
    """`cpus` CPU workers plus the GPU if there is one. Reports which job types each kind can run accurately, and at which tolerance."""

    def __init__(self, cpus):
        gpu = next((f"torch-{d}" for d in ("cuda", "mps") if d in solver.available_devices()), None)
        self.gpu_solver = gpu and {"method": "pcg", "backend": gpu, "dtype": "float32" if gpu == "torch-mps" else "float64"}
        petsc.command()                          # fails early, with instructions, when PETSc is missing
        self.workers = [Worker("cpu", [*petsc.command(), "serve"], env=petsc.ENV) for _ in range(cpus)]
        if gpu:
            self.workers.append(Worker("gpu", [sys.executable, "-m", "aerocompute.worker"], self.gpu_solver, {"PYTHONPATH": str(Path(__file__).parent.parent)}))
        self.solvers = {"cpu": "PETSc CG + GAMG, one rank, float64", "gpu": gpu and " ".join(self.gpu_solver.values())}
        self.jobs, self.unsuitable = {}, {}

    def prepare(self, system, folder):
        """Find each kind's tolerance on this system. A kind that cannot reach the accuracy is not eligible, and the reason is kept."""
        where, _ = workloads.reference(system, folder, "torch-cuda" if "torch-cuda" in bench.available_backends() else "torch-cpu")
        entry = {"dir": str(where), "limit": system.limit, "unknowns": system.b.size, "tol": {}}
        a = petsc.solve(1, dir=where, tols=[10.0**-i for i in workloads.EXPONENTS], limit=system.limit, stop_when_accurate=True)["runs"][-1]
        keys = {"cpu": a["tol"] if a["converged"] and a["error"] <= system.limit else None}
        if self.gpu_solver:
            try:
                keys["gpu"] = elliptic.Solver(**self.gpu_solver, system=system).solve(1e-12, accept=lambda x: system.error(x) <= system.limit)[2]
            except (ValueError, RuntimeError) as e:
                keys["gpu"] = None
                self.unsuitable[f"{system.name} on gpu"] = str(e)
        for kind, tol in keys.items():
            if tol is None:
                self.unsuitable.setdefault(f"{system.name} on {kind}", "misses the accuracy limit")
            else:
                entry["tol"][kind] = tol
        self.jobs[system.name] = entry

    def run_one(self, worker, name):
        job = self.jobs[name]
        wall, a = worker.ask(dir=job["dir"], tols=[job["tol"][worker.kind]], limit=job["limit"], repeats=1)
        last = a["runs"][-1]
        if not (last["converged"] and last["error"] <= job["limit"]):
            raise RuntimeError(f"{name} on {worker.kind}: a dispatched job did not converge or missed its accuracy limit")
        return wall, a["peak_rss_bytes"]

    def execute(self, queues):
        """queues: one list of job names per worker. All start together. Returns the wall time and (worker, job, start, end) for each job."""
        begun = time.perf_counter()

        def drain(i):
            done = []
            for name in queues[i]:
                start = time.perf_counter() - begun
                self.run_one(self.workers[i], name)
                done.append((i, name, start, time.perf_counter() - begun))
            return done

        with ThreadPoolExecutor(len(queues)) as pool:
            done = [x for part in pool.map(drain, range(len(queues))) for x in part]
        return time.perf_counter() - begun, done

    def close(self):
        for w in self.workers:
            try:
                w.p.stdin.close()
            except BrokenPipeError:              # it already stopped; its own error has been raised
                pass
        for w in self.workers:
            try:
                w.p.wait(20)
            except subprocess.TimeoutExpired:
                w.p.kill()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def measure(pool, names, repeats, rng):
    """Run times per job type and worker kind: alone, and while every worker is busy with a random mix."""
    solo, loaded, memory = {}, {}, {}
    for name in sorted(names, key=lambda n: pool.jobs[n]["unknowns"]):      # ascending, so peak memory belongs to this size
        for w in {w.kind: w for w in pool.workers}.values():
            if w.kind in pool.jobs[name]["tol"]:
                runs = [pool.run_one(w, name) for _ in range(repeats + 1)][1:]
                solo.setdefault(name, {})[w.kind] = [t for t, _ in runs]
                memory.setdefault(name, {})[w.kind] = runs[-1][1]
    for _ in range(repeats):
        queues = [rng.sample(can, len(can)) * 2 for w in pool.workers for can in [[n for n in names if w.kind in pool.jobs[n]["tol"]]]]
        done = pool.execute(queues)[1]
        first_idle = min(max(e for i, _, _, e in done if i == k) for k in range(len(queues)) if queues[k])
        for i, name, start, end in done:         # once a worker is idle the machine is no longer fully loaded
            if start < first_idle:
                loaded.setdefault(name, {}).setdefault(pool.workers[i].kind, []).append(end - start)
    for name in solo:                            # a type seen too rarely under load falls back to its solo times, which is optimistic
        for kind in solo[name]:
            if len(loaded.setdefault(name, {}).get(kind, [])) < 3:
                loaded[name][kind] = loaded[name].get(kind, []) + solo[name][kind]
    return solo, loaded, memory


def runtime(profile, name, kind, basis="loaded"):
    """Median seconds, interpolated in log(n) between measured cube sizes. Never extrapolated. None if this kind cannot run it.

    Interpolation is a weak substitute for a measurement: the Apple GPU was roughly 3 to 6 times slower at some sizes than at nearby ones.
    """
    table = profile[basis]
    if name in table:
        return statistics.median(table[name][kind]) if kind in table[name] else None
    family, _, n = name.rpartition("-")
    if family != "diffusion3d" or not n.isdigit():
        raise ValueError(f"'{name}' was not profiled; known job types: {', '.join(sorted(table))}")
    n, sizes = int(n), sorted(int(k.rpartition("-")[2]) for k in table if k.startswith("diffusion3d-"))
    if not sizes or not sizes[0] <= n <= sizes[-1]:
        raise ValueError(f"'{name}' is outside the profiled range {sizes}; profile a larger range instead of extrapolating")
    ends = max(k for k in sizes if k <= n), min(k for k in sizes if k >= n)
    if any(kind not in table[f"diffusion3d-{k}"] for k in ends):     # not accurate at a neighbouring size: do not assume it is here
        return None
    a, b = (math.log(statistics.median(table[f"diffusion3d-{k}"][kind])) for k in ends)
    return math.exp(np.interp(math.log(n), [math.log(k) for k in ends], [a, b]))


def memory_need(profile, name, kind):
    """Bytes measured for this type, or for the next larger measured cube, so an unmeasured size is never underestimated. None if unknown."""
    table = profile["memory_bytes"]
    if name in table:
        return table[name].get(kind)
    n = int(name.rpartition("-")[2])
    return min(((int(k.rpartition("-")[2]), v.get(kind)) for k, v in table.items() if k.startswith("diffusion3d-") and int(k.rpartition("-")[2]) >= n), key=lambda x: x[0])[1]


def problem(profile, batch, basis="loaded"):
    """Devices, counts and jobs for placement.py. Each job keeps only the devices that are accurate enough, allowed and big enough."""
    if not batch:
        raise ValueError("the batch is empty")
    counts = profile["workers"]
    devices = [Device(kind, "cpu" if kind == "cpu" else "noncpu", 1, math.inf, n) for kind, n in counts.items() if n]   # rated power is not used
    jobs = []
    for item in batch:
        if unknown := set(item) - {"type", "count", "devices"}:
            raise ValueError(f"unknown field(s) in a batch entry: {', '.join(sorted(unknown))}")
        name, times, why = item["type"], {}, []
        for d in devices:
            if item.get("devices") and d.name not in item["devices"]:
                why.append(f"{d.name}: not allowed by the batch")
                continue
            t = None if f"{name} on {d.name}" in profile.get("not_eligible", {}) else runtime(profile, name, d.name, basis)
            need, have = None if t is None else memory_need(profile, name, d.name), profile["memory_limit_bytes"].get(d.name)
            if t is None:
                why.append(f"{d.name}: cannot solve it accurately")
            elif have and need is None:
                why.append(f"{d.name}: memory need unknown")
            elif have and need > have:
                why.append(f"{d.name}: needs {need / 1e9:.2f} GB, has {have / 1e9:.2f} GB")
            else:
                times[d.name] = t
        if not times:
            raise Infeasible(f"nothing here can run '{name}' ({'; '.join(why)})")
        jobs.append(Job(name, item["count"], 0, times))
    return devices, counts, jobs


def place(devices, counts, jobs, rule, seed=0):
    if rule == "optimised":
        return placement.optimise_dispatch(devices, counts, jobs)
    return placement.dispatch(devices, counts, placement.arrival_order(jobs, seed), rule)


def plan(profile, batch, rule="optimised", seed=0, basis="loaded", prove=True):
    """Placement, plus an interval for the rule that was calibrated. The exact optimum is added when the batch is small enough to prove it."""
    devices, counts, jobs = problem(profile, batch, basis)
    r = place(devices, counts, jobs, rule, seed)
    out = {"predicted_s": r["makespan_s"], "assignments": r["assignments"], "interval_s": None, "optimum_s": None,
           "estimated": [j.name for j in jobs if j.name not in profile["loaded"]]}
    if profile.get("ratios") and rule == "optimised" and basis == "loaded":
        out["interval_s"] = [r["makespan_s"] * min(profile["ratios"]), r["makespan_s"] * max(profile["ratios"])]
        out["coverage"] = (len(profile["ratios"]) - 1) / (len(profile["ratios"]) + 1)
    if prove and sum(j.count for j in jobs) * sum(counts.values()) <= 200:
        try:
            out["optimum_s"] = scheduler.exact(devices, jobs, sum(counts.values()), time_limit=5)["makespan_s"]
        except RuntimeError:                     # not proved in time: say nothing rather than guess
            pass
    return out


def queues_of(pool, assignments):
    """placement.py numbers slots by device kind in the order of `counts`; the pool holds its CPU workers first, then the GPU."""
    queues = [[] for _ in pool.workers]
    for a in assignments:
        queues[a["slot"]].append(a["job"])
    return queues


def random_batch(rng, names, size):
    picked = [rng.choice(names) for _ in range(size)]
    return [{"type": n, "count": picked.count(n)} for n in dict.fromkeys(picked)]


def memory_limits(cpus):
    import torch
    total = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    gpu = torch.cuda.get_device_properties(0).total_memory if torch.cuda.is_available() else None     # Apple shares the RAM
    return {"cpu": total // (cpus + 1), "gpu": gpu}


def run(log, config, base="."):
    """Profile, calibrate and validate on this machine. Records the profile and every held-out batch."""
    env, rng, seed = records.environment(), random.Random(config["seed"]), config["seed"]
    seen = [f"diffusion3d-{n}" for n in config["profile_sizes"]] + [Path(m).stem for m in config["matrices"]]
    estimated = [f"diffusion3d-{n}" for n in config["estimated_sizes"]]
    draw = lambda: random_batch(rng, seen + estimated, config["batch_jobs"])       # one generator for calibration, coverage and rules
    with tempfile.TemporaryDirectory() as tmp, Pool(config["cpu_workers"]) as pool:
        for n in (*config["profile_sizes"], *config["estimated_sizes"]):
            pool.prepare(elliptic.diffusion(n), tmp)
        for m in config["matrices"]:
            pool.prepare(elliptic.matrix(records.read_config(Path(base) / m), Path(__file__).parent.parent / ".data"), tmp)
        solo, loaded, memory = measure(pool, seen, config["repeats"], rng)
        kinds = [w.kind for w in pool.workers]
        profile = {"solo": solo, "loaded": loaded, "memory_bytes": memory, "memory_limit_bytes": memory_limits(config["cpu_workers"]), "ratios": [],
                   "workers": {k: kinds.count(k) for k in dict.fromkeys(kinds)}, "solvers": pool.solvers, "not_eligible": pool.unsuitable}
        once = lambda p: pool.execute(queues_of(pool, p["assignments"]))[0]
        ratios = []
        for _ in range(config["calibration_batches"]):
            p = plan(profile, draw(), prove=False)
            ratios.append(once(p) / p["predicted_s"])
        profile["ratios"] = ratios
        records.append(log, "runtime-profile", config, profile, env=env)
        print("measured / predicted on calibration batches: " + " ".join(f"{r:.2f}" for r in ratios))

        coverage = []
        for _ in range(config["coverage_batches"]):
            batch = draw()
            p = plan(profile, batch, prove=False)
            coverage.append({"batch": batch, "predicted_s": p["predicted_s"], "interval_s": p["interval_s"], "time_s": once(p)})
        batches = []
        for i in range(config["held_out_batches"]):
            batch = draw()
            rules = {rule: plan(profile, batch, rule, i) for rule in RULES} | {SOLO: plan(profile, batch, basis="solo", prove=False)}
            batches.append({"batch": batch, "rules": {k: p | {"times_s": []} for k, p in rules.items()}})
        for _ in range(config["rounds"]):
            for b, rule in rng.sample([(b, r) for b in batches for r in b["rules"]], len(batches) * (len(RULES) + 1)):
                b["rules"][rule]["times_s"].append(once(b["rules"][rule]))
    result = {"batches": batches, "coverage_runs": coverage, "unseen_types": estimated, "coverage_expected": (len(ratios) - 1) / (len(ratios) + 1),
              **score(batches, coverage)}
    records.append(log, "dispatch-validation", config, result, env=env)
    return profile, result


def score(batches, coverage):
    """Coverage and error come from fresh batches run once. Rules are compared by the median of the rounds, one observation per batch."""
    took = lambda b, rule: statistics.median(b["rules"][rule]["times_s"])
    error, out = [abs(c["predicted_s"] / c["time_s"] - 1) for c in coverage], {}
    for rule in batches[0]["rules"]:
        over = [took(b, rule) / took(b, "greedy") for b in batches]
        gaps = [b["rules"][rule]["predicted_s"] / b["rules"][rule]["optimum_s"] - 1 for b in batches if b["rules"][rule]["optimum_s"]]
        out[rule] = {"measured_over_greedy": statistics.median(over), "worst_over_greedy": max(over), "best_over_greedy": min(over),
                     "batches_ahead": sum(x < 1 for x in over), "measured_over_predicted": statistics.median(took(b, rule) / b["rules"][rule]["predicted_s"] for b in batches),
                     "predicted_gap_to_optimum_max": max(gaps, default=None), "optimum_proved": len(gaps)}
    return {"rules": out, "inside_interval": sum(c["interval_s"][0] <= c["time_s"] <= c["interval_s"][1] for c in coverage), "predictions": len(coverage),
            "median_error": statistics.median(error), "worst_error": max(error)}
