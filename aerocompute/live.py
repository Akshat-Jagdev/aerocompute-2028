"""Run real schedules on this machine: CPU worker processes plus one GPU worker.

The scheduler plans from runtimes measured one job at a time. The plan is then executed for real, with
every worker busy at once, so memory-bandwidth contention shows up as prediction error. No TDP figure is
used: the hardware is fixed, and this tests only the runtime model and the dispatch rules.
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
    while (task := inbox.get()) is not None:
        n, timed = task
        if n not in problems:
            problems[n] = solver.problem(n)[:2]
        t = time.perf_counter()
        solver.multigrid_refined(be, *problems[n], tol=TOL)
        outbox.put(time.perf_counter() - t if timed else None)


def calibrate_jobs(sizes):
    for n in sizes:
        u0, b, exact = solver.problem(n)
        floor = solver.l2_error(solver.dst_direct(u0, b), exact)
        u, *_ = solver.multigrid_refined(solver.Backend("numpy", "float32"), u0, b, tol=TOL)
        if solver.l2_error(u, exact) > bench.ACCURACY * floor:
            raise RuntimeError(f"n={n}: tolerance {TOL} misses the accuracy target")


def run(log, batch=((511, 24), (1023, 16), (2047, 6)), cpu_workers=4, rounds=5, seed=2028):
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
        """Send every queue at once and wait for all of them. Returns wall time."""
        t = time.perf_counter()
        for name, tasks in queues.items():
            for n in tasks:
                workers[name][1].put((n, True))
        for name, tasks in queues.items():
            for _ in tasks:
                workers[name][2].get(timeout=300)
        return time.perf_counter() - t

    try:
        for name in names:                       # warm up: imports, problem set-up, shader compilation
            execute({name: sizes})
        solo = {kind: {n: statistics.median(execute({worker: [n]}) for _ in range(5)) for n in sizes}
                for kind, worker in (("cpu", "cpu-0"), ("gpu", "gpu"))}
        jobs = [Job(f"n{n}", count, 0, {"cpu": solo["cpu"][n], "gpu": solo["gpu"][n]}) for n, count in batch]
        devices = [Device("cpu", "cpu", 1, 1, cpu_workers), Device("gpu", "noncpu", 1, 1, 1)]   # TDP is a placeholder
        order = scheduler.arrival_order(jobs, seed)
        # the hybrid leaves one core free for the GPU worker's host process
        plans = {"cpu-only, lpt": ({"cpu": cpu_workers, "gpu": 0}, "lpt"), "gpu-only": ({"cpu": 0, "gpu": 1}, "lpt"),
                 "hybrid, fifo": ({"cpu": cpu_workers - 1, "gpu": 1}, "fifo"), "hybrid, greedy": ({"cpu": cpu_workers - 1, "gpu": 1}, "greedy"),
                 "hybrid, lpt": ({"cpu": cpu_workers - 1, "gpu": 1}, "lpt")}
        todo = {}
        for label, (counts, policy) in plans.items():
            plan, queues = scheduler.dispatch(devices, counts, order, policy), {}
            for a in plan["assignments"]:
                name = "gpu" if a["device"] == "gpu" else f"cpu-{a['slot']}"
                queues.setdefault(name, []).append(int(a["job"][1:]))
            todo[label] = {"predicted_s": plan["makespan_s"], "queues": queues, "times": []}
        rng = random.Random(seed)
        for _ in range(rounds):
            for label in rng.sample(list(todo), len(todo)):
                todo[label]["times"].append(execute(todo[label]["queues"]))
    finally:
        for p, inbox, _ in workers.values():
            inbox.put(None)
        for p, *_ in workers.values():
            p.join(10)
            if p.is_alive():
                p.terminate()
    result = {"solo_runtime_s": {k: {str(n): t for n, t in v.items()} for k, v in solo.items()}, "gpu_backend": gpu, "policies": {}}
    for label, r in todo.items():
        s = bench.stats(r["times"])
        result["policies"][label] = {**s, "predicted_s": r["predicted_s"], "measured_over_predicted": s["median_s"] / r["predicted_s"]}
        print(f"live {label:15s} predicted {r['predicted_s']:.2f} s  measured {s['median_s']:.2f} s [{s['min_s']:.2f}, {s['max_s']:.2f}]")
    records.append(log, "live-schedule", {"batch": [list(b) for b in batch], "cpu_workers": cpu_workers, "rounds": rounds, "seed": seed, "tol": TOL}, result)
    return result
