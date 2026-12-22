"""Run real schedules on this machine: CPU worker processes plus one GPU worker.

Each plan is built twice: from runtimes measured one job at a time ("solo"), and from runtimes measured
with every worker of that configuration busy ("loaded"). Both are then executed for real, so the cost of
ignoring contention for shared memory is visible. No TDP figure is used: the hardware is fixed, and this
tests only the runtime model and the dispatch rules.
"""
import multiprocessing as mp
import random
import statistics
import time

from . import bench, records, scheduler, solver
from .scheduler import Device, Job

TOL = 1e-6      # meets the matched-accuracy target at every size used here; checked in calibrate_jobs


def _worker(backend, inbox, outbox):
    be, problems = solver.Backend(backend, "float32"), {}
    while (n := inbox.get()) is not None:
        if n not in problems:
            problems[n] = solver.problem(n)[:2]
        t = time.perf_counter()
        solver.multigrid_refined(be, *problems[n], tol=TOL)
        outbox.put(time.perf_counter() - t)


def calibrate_jobs(sizes):
    for n in sizes:
        u0, b, exact = solver.problem(n)
        floor = solver.l2_error(solver.dst_direct(u0, b), exact)
        u, *_ = solver.multigrid_refined(solver.Backend("numpy", "float32"), u0, b, tol=TOL)
        if solver.l2_error(u, exact) > bench.ACCURACY * floor:
            raise RuntimeError(f"n={n}: tolerance {TOL} misses the accuracy target")


def run(log, batch=((511, 16), (1023, 10), (2047, 4)), cpu_workers=4, rounds=5, seed=2028):
    gpu = next((f"torch-{d}" for d in ("cuda", "mps") if d in solver.available_devices()), None)
    if gpu is None:
        records.append(log, "live-schedule", {"batch": batch}, status="failed", error="no GPU on this machine")
        return None
    sizes = [n for n, _ in batch]
    calibrate_jobs(sizes)
    ctx = mp.get_context("spawn")
    names = [f"cpu-{i}" for i in range(cpu_workers)] + ["gpu"]
    workers = {}
    for name in names:
        inbox, outbox = ctx.Queue(), ctx.Queue()
        p = ctx.Process(target=_worker, args=(gpu if name == "gpu" else "numpy", inbox, outbox), daemon=True)
        p.start()
        workers[name] = (p, inbox, outbox)

    def execute(queues):
        """Start every queue at once, wait for all. Returns wall time and per-job times by worker."""
        t = time.perf_counter()
        for name, tasks in queues.items():
            for n in tasks:
                workers[name][1].put(n)
        times = {name: [workers[name][2].get(timeout=300) for _ in tasks] for name, tasks in queues.items()}
        return time.perf_counter() - t, times

    def job_time(active, n, repeats):
        """Median time of one job of size n per worker kind while all `active` workers run the same job."""
        times = execute({name: [n] * repeats for name in active})[1]
        kinds = {}
        for name, values in times.items():
            kinds.setdefault(name[:3], []).extend(values)
        return {kind: statistics.median(v) for kind, v in kinds.items()}

    try:
        for name in names:                       # warm up: imports, problem set-up, shader compilation
            execute({name: sizes})
        cpus = names[:-1]
        scaling = {str(n): [job_time(cpus[:k], n, max(3, 200 * 511 // n**2 * 5))["cpu"] for k in range(1, cpu_workers + 1)]
                   for n in (127, *sizes)}
        # the hybrid leaves one core free for the GPU worker's host process
        active = {"cpu-only": cpus, "gpu-only": ["gpu"], "hybrid": cpus[:-1] + ["gpu"]}
        solo = {n: {**job_time(["cpu-0"], n, 5), **job_time(["gpu"], n, 5)} for n in sizes}
        loaded = {c: {n: job_time(w, n, 4) for n in sizes} for c, w in active.items()}
        todo = {}
        for config, basis, policy in (("cpu-only", "solo", "lpt"), ("cpu-only", "loaded", "lpt"), ("gpu-only", "solo", "lpt"),
                                      ("hybrid", "solo", "fifo"), ("hybrid", "solo", "lpt"), ("hybrid", "loaded", "lpt")):
            table = solo if basis == "solo" else loaded[config]
            jobs = [Job(f"n{n}", count, 0, dict(table[n])) for n, count in batch]
            devices = [Device("cpu", "cpu", 1, 1, cpu_workers), Device("gpu", "noncpu", 1, 1, 1)]  # TDP placeholder
            counts = {"cpu": sum(w != "gpu" for w in active[config]), "gpu": int("gpu" in active[config])}
            plan, queues = scheduler.dispatch(devices, counts, scheduler.arrival_order(jobs, seed), policy), {}
            for a in plan["assignments"]:
                name = "gpu" if a["device"] == "gpu" else f"cpu-{a['slot']}"
                queues.setdefault(name, []).append(int(a["job"][1:]))
            todo[f"{config}, {policy}, {basis} runtimes"] = {"predicted_s": plan["makespan_s"], "queues": queues, "times": []}
        rng = random.Random(seed)
        for _ in range(rounds):
            for label in rng.sample(list(todo), len(todo)):
                todo[label]["times"].append(execute(todo[label]["queues"])[0])
    finally:
        for p, inbox, _ in workers.values():
            inbox.put(None)
        for p, *_ in workers.values():
            p.join(10)
            if p.is_alive():
                p.terminate()
    result = {"solo_runtime_s": {str(n): v for n, v in solo.items()}, "gpu_backend": gpu, "policies": {},
              "loaded_runtime_s": {c: {str(n): v for n, v in t.items()} for c, t in loaded.items()},
              "job_time_by_active_cpu_workers_s": scaling}
    for n, t in scaling.items():
        print(f"n={n:>4s} slowdown with 1..{cpu_workers} CPU workers: " + " ".join(f"{x / t[0]:.2f}x" for x in t))
    for label, r in todo.items():
        s = bench.stats(r["times"])
        result["policies"][label] = {**s, "predicted_s": r["predicted_s"], "measured_over_predicted": s["median_s"] / r["predicted_s"]}
        print(f"live {label:32s} predicted {r['predicted_s']:.2f} s  measured {s['median_s']:.2f} s [{s['min_s']:.2f}, {s['max_s']:.2f}]")
    records.append(log, "live-schedule", {"batch": [list(b) for b in batch], "cpu_workers": cpu_workers, "rounds": rounds, "seed": seed, "tol": TOL}, result)
    return result
