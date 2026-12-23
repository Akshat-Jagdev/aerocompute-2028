"""Measurements: matched-accuracy solve times, a raw kernel test, grid convergence, cavity validation.

Matched accuracy means every timed solve ends with total error <= 1.05 x the discretisation error of
its grid. Each solver gets the loosest stopping tolerance (a power of ten) that achieves this. If none does,
multigrid gets the smallest fixed number of cycles that does. A solver that still misses is recorded as
failed, not timed.
"""
import math
import multiprocessing as mp
import os
import random
import statistics
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from . import cavity, records, solver

ACCURACY = 1.05
TARGET = 1e-4      # float32 comparison: relative L2 distance to the CPU float64 answer. Float32 stalls near 4e-5 at 2047
DIRECT = {"dst": None, "dst-mt": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()}     # method: threads
ITERATIVE = {"cg": solver.cg, "mg": solver.multigrid, "mg-refined": solver.multigrid_refined}
ENERGY = "unavailable: no validated power instrumentation (powermetrics needs root and gives model-based estimates)"


def available_backends():
    return ["numpy"] + [f"torch-{d}" for d in solver.available_devices()]


def median_ci(times, level=0.95):
    """Distribution-free confidence interval for the median from order statistics (needs n >= 6)."""
    from scipy.stats import binom
    x, n = sorted(times), len(times)
    k = int(binom.ppf((1 - level) / 2, n, 0.5))
    if k < 1:
        return None
    return [x[k - 1], x[n - k]]


def stats(times):
    return {"median_s": statistics.median(times), "min_s": min(times), "max_s": max(times),
            "stdev_s": statistics.stdev(times) if len(times) > 1 else 0.0,
            "median_ci95_s": median_ci(times), "times_s": times}


def ratio_ci(slow, fast, draws=4000, seed=0):
    """Speed-up median(slow)/median(fast) with a percentile bootstrap 95% interval."""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(slow), np.asarray(fast)
    r = np.median(rng.choice(a, (draws, len(a))), axis=1) / np.median(rng.choice(b, (draws, len(b))), axis=1)
    return float(np.median(a) / np.median(b)), [float(q) for q in np.quantile(r, [0.025, 0.975])]


def run_solver(method, be, u0, b, tol, cycles=None):
    """Host arrays in, host array out: transfers to and from the device are part of the cost."""
    if method in DIRECT:
        return solver.dst_direct(u0, b, DIRECT[method]), 1, True
    if cycles:
        return float32_solve(be, u0, b, cycles), cycles, True
    u, its, converged, _ = ITERATIVE[method](be, u0, b, tol=tol, **({"max_iter": 20} if method != "cg" else {}))
    return u, its, converged


def calibrate(method, be, u0, b, exact, floor):
    """Loosest power-of-ten tolerance whose answer meets the accuracy target.

    Returns (tol or None, error ratio). On failure the ratio is the closest of the stopping points tried;
    in float32 the error wanders once the residual stalls, so a lucky cycle may be closer than any of them.
    """
    if method in DIRECT:
        return 0.0, solver.l2_error(solver.dst_direct(u0, b, DIRECT[method]), exact) / floor
    best = math.inf
    for exponent in range(2, 11):
        u, _, converged = run_solver(method, be, u0, b, 10.0**-exponent)
        error = solver.l2_error(u, exact) / floor
        best = min(best, error if math.isfinite(error) else math.inf)
        if converged and error <= ACCURACY:
            return 10.0**-exponent, error
        if not converged:
            break                               # a tighter tolerance cannot converge either
    return None, best


def cycles_for_target(be, u0, b, exact, floor, most=20):
    """Fewest V-cycles whose answer meets the target, or None. Float32 error wanders once the residual stalls,
    so a residual test can miss an acceptable answer."""
    mg, u, rhs = solver.Multigrid(be, u0.shape[0] - 2), be.array(u0), be.array(b)
    for k in range(1, most + 1):
        mg.cycle(u, rhs)
        if solver.l2_error(be.numpy(u), exact) <= ACCURACY * floor:
            return k
    return None


def solver_cases(n):
    cases = [(method, "numpy", "float64") for method in DIRECT]
    for name in available_backends():
        double = name != "torch-mps"
        if double and n <= 255:
            cases.append(("cg", name, "float64"))
        if double:
            cases.append(("mg", name, "float64"))
        cases += [("mg", name, "float32"), ("mg-refined", name, "float32")]
    return cases


def transfer_time(be, u0, repeats=7):
    """Host -> device -> host copy of one grid, synchronised."""
    times = []
    for _ in range(repeats + 1):
        t = time.perf_counter()
        a = be.array(u0)
        be.sync()
        be.numpy(a)
        times.append(time.perf_counter() - t)
    return statistics.median(times[1:])


def run_matched(log, sizes=(127, 255, 511, 1023, 2047), repeats=15, seed=2028):
    """Time every solver at matched accuracy. Order is reshuffled each round so drift hits all alike."""
    env, order = records.environment(), random.Random(seed)
    for n in sizes:
        u0, b, exact = solver.problem(n)
        floor = solver.l2_error(solver.dst_direct(u0, b), exact)
        ready = []
        for method, name, dtype in solver_cases(n):
            params = {"test": "matched", "method": method, "backend": name, "n": n, "dtype": dtype,
                      "repeats": repeats, "accuracy": ACCURACY, "order_seed": seed}
            try:
                be = solver.Backend(name, dtype)
                t = time.perf_counter()
                run_solver(method, be, u0, b, 1e-2)
                cold = time.perf_counter() - t
                tol, ratio = calibrate(method, be, u0, b, exact, floor)
                cycles = cycles_for_target(be, u0, b, exact, floor) if tol is None and method == "mg" else None
            except (ValueError, RuntimeError) as e:
                records.append(log, "benchmark", params, status="failed", error=str(e), env=env)
                continue
            if tol is None and cycles is None:
                error = f"no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point {ratio:.2f} x discretisation error"
                records.append(log, "benchmark", params, {"error_ratio": ratio}, "failed", error, env)
                print(f"n={n:5d} {method:10s} {dtype} {name:9s} FAILED {error}")
                continue
            ready.append({"params": params, "be": be, "tol": tol, "cycles": cycles, "cold": cold, "times": [], "errors": []})
        for _ in range(repeats):
            order.shuffle(ready)
            for case in ready:
                p = case["params"]
                case["be"].sync()
                t = time.perf_counter()
                u, its, _ = run_solver(p["method"], case["be"], u0, b, case["tol"], case["cycles"])
                case["times"].append(time.perf_counter() - t)   # result is already back on the host
                case["errors"].append(solver.l2_error(u, exact))
                case["last"] = (u, its)
        for case in sorted(ready, key=lambda c: statistics.median(c["times"])):
            p, be, (u, its) = case["params"], case["be"], case["last"]
            error = float(np.max(case["errors"]))        # worst of all timed answers; NaN stays NaN
            result = {**stats(case["times"]), "tol": case["tol"], "fixed_cycles": case["cycles"], "iterations": its, "l2_error": error,
                      "error_ratio": error / floor, "rel_residual": solver.true_relative_residual(u, b, u0),
                      "cold_first_call_s": case["cold"], "transfer_round_trip_s": transfer_time(be, u0),
                      "grid_bytes": int(u0.size * np.dtype(p["dtype"]).itemsize), "energy": ENERGY}
            if p["method"] in DIRECT:
                result["workers"] = DIRECT[p["method"]] or 1
            if p["backend"] == "torch-mps":
                result["device_allocated_bytes"] = int(be.torch.mps.driver_allocated_memory())
            if p["backend"] == "torch-cuda":
                result["device_allocated_bytes"] = int(be.torch.cuda.max_memory_allocated())
            ok = result["error_ratio"] <= ACCURACY
            records.append(log, "benchmark", p, result, "ok" if ok else "failed",
                           None if ok else "timed result missed the accuracy target", env)
            lo, hi = result["median_ci95_s"] or (result["min_s"], result["max_s"])
            print(f"n={n:5d} {p['method']:10s} {p['dtype']} {p['backend']:9s} {result['median_s']*1e3:9.2f} ms "
                  f"[{lo*1e3:.2f}, {hi*1e3:.2f}] its={its} err/disc={result['error_ratio']:.3f}")


def distance(u, ref):
    """Relative L2 distance to the reference on interior points, evaluated in float64."""
    d = np.asarray(u, dtype=np.float64)[1:-1, 1:-1] - ref[1:-1, 1:-1]
    return float(np.linalg.norm(d) / np.linalg.norm(ref[1:-1, 1:-1]))


def float32_solve(be, u0, b, cycles):
    """Host arrays in, host array out. Everything on `be` is float32; the copy back waits for the device."""
    return solver.multigrid(be, u0, b, tol=1e-30, max_iter=cycles)[0]


def cycles_needed(be, u0, b, ref, target=TARGET):
    for cycles in range(1, 13):
        if distance(float32_solve(be, u0, b, cycles), ref) <= target:
            return cycles
    raise RuntimeError(f"{be.name} float32 cannot come within {target} of the float64 answer at n={u0.shape[0] - 2}")


def float32_launch(name, n, cycles, repeats):
    """Runs in a new process, so the first solve pays for device start-up and shader compilation."""
    u0, b, _ = solver.problem(n)
    ref = solver.dst_direct(u0, b)
    if name != "numpy":
        import torch  # noqa: F401  Python import time is not solver warm-up
    times, up, down, errors = [], [], [], []
    for _ in range(1 + repeats):
        t = time.perf_counter()
        be = solver.Backend(name, "float32")
        u = float32_solve(be, u0, b, cycles)
        times.append(time.perf_counter() - t)
        errors.append(distance(u, ref))
    for _ in range(1 + repeats):                 # the same copies again, timed separately
        t = time.perf_counter()
        a, _ = be.array(u0), be.array(b)
        be.sync()
        up.append(time.perf_counter() - t)
        t = time.perf_counter()
        be.numpy(a)
        down.append(time.perf_counter() - t)
    return {"first_s": times[0], "warm_s": statistics.median(times[1:]), "error": float(np.max(errors)),   # first and warm solves
            "copy_s": statistics.median(up[1:]) + statistics.median(down[1:])}


def run_float32(log, sizes=(127, 255, 511, 1023, 2047), launches=6, repeats=5, seed=2028):
    """CPU float32 against GPU float32, both stopped at the same distance from the CPU float64 answer."""
    names = available_backends()
    if not any(x in names for x in ("torch-mps", "torch-cuda")):
        raise RuntimeError("no GPU on this machine")
    cycles, runs, order = {}, {}, random.Random(seed)
    for n in sizes:
        u0, b, _ = solver.problem(n)
        ref = solver.dst_direct(u0, b)
        for name in names:
            cycles[name, n] = cycles_needed(solver.Backend(name, "float32"), u0, b, ref)
    env = records.environment()
    for _ in range(launches):
        for name, n in order.sample(list(cycles), len(cycles)):
            with ProcessPoolExecutor(1, mp.get_context("spawn")) as pool:   # one at a time: nothing else may compete
                runs.setdefault((name, n), []).append(pool.submit(float32_launch, name, n, cycles[name, n], repeats).result())
    rows = []
    for (name, n), r in sorted(runs.items(), key=lambda x: (x[0][1], x[0][0])):
        # repeats inside one process are not independent, so the interval is over launches
        rows.append({"n": n, "backend": name, "cycles": cycles[name, n], "error": float(np.max([x["error"] for x in r])),
                     "warm": stats([x["warm_s"] for x in r]), "first": stats([x["first_s"] for x in r]),
                     "copy_s": statistics.median(x["copy_s"] for x in r)})
    pairs = []
    for n in sizes:
        here = [r for r in rows if r["n"] == n]
        cpu, gpu = (min((r for r in here if (r["backend"] in ("numpy", "torch-cpu")) == is_cpu), key=lambda r: r["warm"]["median_s"])
                    for is_cpu in (True, False))
        pair = {"n": n, "cpu": cpu["backend"], "gpu": gpu["backend"]}
        for k in ("warm", "first"):
            pair[f"{k}_speedup"], pair[f"{k}_speedup_ci"] = ratio_ci(cpu[k]["times_s"], gpu[k]["times_s"])
        pairs.append(pair)
        print(f"n={n:5d} {pair['cpu']} {cpu['warm']['median_s']*1e3:.2f} ms  {pair['gpu']} {gpu['warm']['median_s']*1e3:.2f} ms  "
              f"GPU speed-up {pair['warm_speedup']:.2f} [{pair['warm_speedup_ci'][0]:.2f}, {pair['warm_speedup_ci'][1]:.2f}]  "
              f"first solve {pair['first_speedup']:.3f}  errors {cpu['error']:.2e} {gpu['error']:.2e}")
    failed = [r for r in rows if not r["error"] <= TARGET]
    records.append(log, "float32-match", {"sizes": list(sizes), "launches": launches, "repeats": repeats, "target": TARGET, "seed": seed},
                   {"rows": rows, "pairs": pairs}, "failed" if failed else "ok", "a timed solve missed the target" if failed else None, env)
    return pairs


def jacobi_benchmark(backend_name, n, dtype, iterations=200, repeats=7, warmups=2):
    """Raw stencil kernel, fixed sweeps, transfers excluded. A kernel rate, NOT a time to solution."""
    if repeats < 1 or warmups < 0 or iterations < 1:
        raise ValueError("repeats >= 1, warmups >= 0, iterations >= 1")
    be = solver.Backend(backend_name, dtype)
    u0, b, _ = solver.problem(n)
    bb = be.array(b)
    times, out = [], None
    for i in range(warmups + repeats):
        u, new = be.array(u0), be.array(u0)
        be.sync()
        t = time.perf_counter()
        out = solver.jacobi_sweeps(u, new, bb, iterations)
        be.sync()
        if i >= warmups:
            times.append(time.perf_counter() - t)
    s = stats(times)
    return {**s, "mlups": n * n * iterations / s["median_s"] / 1e6, "energy": ENERGY}, be.numpy(out)


def run_kernel(log, sizes=(255, 1023, 2047), iterations=100, repeats=7):
    """float32 everywhere, so the kernel comparison is like for like."""
    env = records.environment()
    for n in sizes:
        reference = None
        for name in available_backends():
            params = {"test": "kernel", "method": "jacobi", "backend": name, "n": n, "dtype": "float32",
                      "iterations": iterations, "repeats": repeats, "warmups": 2}
            try:
                result, field = jacobi_benchmark(name, n, "float32", iterations, repeats)
            except (ValueError, RuntimeError) as e:
                records.append(log, "benchmark", params, status="failed", error=str(e), env=env)
                continue
            reference = field if reference is None else reference
            result["max_abs_diff_vs_numpy"] = float(np.max(np.abs(field.astype(np.float64) - reference)))
            records.append(log, "benchmark", params, result, env=env)
            print(f"kernel n={n:5d} {name:9s} {result['mlups']:7.0f} Mpoints/s  diff={result['max_abs_diff_vs_numpy']:.1e}")


def run_profile(log, sizes=(63, 255, 1023, 2047), repeats=15):
    """Where refined multigrid spends its time: one float32 V-cycle, one round trip, float64 work on the host."""
    env = records.environment()
    for n in sizes:
        u0, b, _ = solver.problem(n)
        r = np.zeros_like(u0)

        def host():
            r[1:-1, 1:-1] = solver.residual(u0, b)
            np.linalg.norm(r)
            r / np.abs(r).max()

        for name in available_backends():
            be = solver.Backend(name, "float32")
            mg, e, rhs = solver.Multigrid(be, n), be.zeros(u0.shape), be.array(b)

            def cycle():
                mg.cycle(e, rhs)
                be.sync()

            medians = {}
            for part, work in (("v_cycle_s", cycle), ("host_float64_s", host)):
                times = []
                for _ in range(repeats + 2):
                    t = time.perf_counter()
                    work()
                    times.append(time.perf_counter() - t)
                medians[part] = statistics.median(times[2:])
            medians["round_trip_s"] = transfer_time(be, u0, repeats)
            records.append(log, "benchmark", {"test": "profile", "backend": name, "n": n, "dtype": "float32", "repeats": repeats, "warmups": 2}, medians, env=env)
            print(f"profile n={n:5d} {name:9s} " + "  ".join(f"{k[:-2]} {v * 1e3:.2f} ms" for k, v in medians.items()))


def convergence_study(log, sizes=(15, 31, 63, 127, 255)):
    """Error against the manufactured solution should fall as h^2."""
    be, rows = solver.Backend(), []
    for n in sizes:
        u0, b, exact = solver.problem(n)
        u, its, converged, history = solver.multigrid(be, u0, b, tol=1e-10)
        rows.append({"n": n, "h": 1 / (n + 1), "iterations": its, "converged": converged,
                     "l2_error": solver.l2_error(u, exact), "order": None, "residual_history": history})
    for a, c in zip(rows, rows[1:]):
        c["order"] = math.log(a["l2_error"] / c["l2_error"]) / math.log(a["h"] / c["h"])
    u0, b, _ = solver.problem(sizes[-1])
    histories = {"multigrid, float64": rows[-1]["residual_history"],
                 "conjugate gradient, float64": solver.cg(be, u0, b, tol=1e-10)[3],
                 "multigrid, float32 only": solver.multigrid(solver.Backend("numpy", "float32"), u0, b, 1e-10, 12)[3]}
    records.append(log, "convergence", {"sizes": list(sizes), "tol": 1e-10, "dtype": "float64"},
                   {"grids": rows, "histories": histories, "history_n": sizes[-1]})
    return rows


def cavity_study(log, reynolds=(100, 400), grids=(32, 64, 128)):
    """Lid-driven cavity on three grids: observed order, Richardson value, GCI, published values."""
    out = []
    for re in reynolds:
        runs, rows = [], []
        for cells in grids:
            t = time.perf_counter()
            r = cavity.solve(cells, re)
            rows.append({"cells": cells, "converged": r["converged"], "steps": r["steps"], "dt": r["dt"],
                         "wall_s": time.perf_counter() - t, **cavity.extrema(r), **cavity.compare_with_ghia(r)})
            runs.append(r)
        gci = {k: cavity.grid_convergence(*[row[k] for row in rows[-3:]]) for k in ("u_min", "v_max", "v_min", "psi_min")}
        finest, mid = runs[-1], grids[-1] // 2
        result = {"grids": rows, "grid_convergence": gci,
                  "spectral_reference": cavity.SPECTRAL_RE100 if re == 100 else None,
                  "u_centreline": finest["u"][mid, :].tolist(), "v_centreline": finest["v"][:, mid].tolist(),
                  "psi": np.round(finest["psi"][::2, ::2], 6).tolist()}
        ok = all(row["converged"] for row in rows)
        records.append(log, "cavity", {"re": re, "grids": list(grids), "backend": "numpy", "dtype": "float64"},
                       result, "ok" if ok else "failed", None if ok else "not steady within the time limit")
        out.append((re, result))
    return out


def cavity_backends(log, cells=128, re=100, repeats=3):
    """Same flow, same grid, each backend, judged on the answer. Few repeats: runs last seconds."""
    env, reference = records.environment(), None
    for name in available_backends():
        for dtype in ("float64", "float32"):
            if name == "torch-mps" and dtype == "float64":
                continue
            be, times = solver.Backend(name, dtype), []
            for _ in range(repeats):
                t = time.perf_counter()
                r = cavity.solve(cells, re, be, tol=1e-6)
                times.append(time.perf_counter() - t)
            reference = r if reference is None else reference
            result = {**stats(times), "converged": r["converged"], "steps": r["steps"], **cavity.extrema(r),
                      "max_psi_diff_vs_numpy_float64": float(abs(r["psi"] - reference["psi"]).max()), "energy": ENERGY}
            params = {"test": "cavity", "method": "cavity", "backend": name, "n": cells, "dtype": dtype, "re": re, "repeats": repeats}
            records.append(log, "benchmark", params, result, "ok" if r["converged"] else "failed",
                           None if r["converged"] else "not steady within the time limit", env)
            print(f"cavity {cells} {name:9s} {dtype} {result['median_s']:6.2f} s  dpsi={result['max_psi_diff_vs_numpy_float64']:.1e} "
                  f"converged={r['converged']}")
