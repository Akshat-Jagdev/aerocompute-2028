"""Timing (fixed-work Jacobi and tolerance-based CG) and grid-convergence study."""
import math
import statistics
import time

import numpy as np

from . import records, solver

BACKENDS = ("numpy", "torch-cpu", "torch-mps", "torch-cuda")


def available_backends():
    return ["numpy"] + [f"torch-{d}" for d in solver.available_devices()]


def stats(times):
    return {"median_s": statistics.median(times), "min_s": min(times), "max_s": max(times),
            "stdev_s": statistics.stdev(times) if len(times) > 1 else 0.0, "times_s": times}


def jacobi_benchmark(backend_name, n, dtype, iterations=200, repeats=7, warmups=2):
    """Times only the sweeps; arrays are created (and copied to the device) outside the clock."""
    if repeats < 1 or warmups < 0 or iterations < 1:
        raise ValueError("repeats >= 1, warmups >= 0, iterations >= 1")
    be = solver.Backend(backend_name, dtype)
    u0, b, exact = solver.problem(n)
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
    field = be.numpy(out)
    s = stats(times)
    memory = {"array_bytes": int(3 * u0.size * np.dtype(dtype).itemsize)}
    if backend_name == "torch-mps":
        memory["device_allocated_bytes"] = int(be.torch.mps.current_allocated_memory())
    if backend_name == "torch-cuda":
        memory["device_peak_bytes"] = int(be.torch.cuda.max_memory_allocated())
    return {**s, "mlups": n * n * iterations / s["median_s"] / 1e6, "l2_error": solver.l2_error(field, exact),
            "rel_residual": solver.true_relative_residual(field, b, u0), "memory": memory,
            "field_checksum_mean": float(np.mean(field, dtype=np.float64))}, field


def cg_benchmark(backend_name, n, dtype, tol, repeats=5, warmups=1, max_iter=20_000):
    be = solver.Backend(backend_name, dtype)
    u0, b, exact = solver.problem(n)
    times = []
    for i in range(warmups + repeats):
        be.sync()
        t = time.perf_counter()
        u, its, converged, _ = solver.cg(be, u0, b, tol=tol, max_iter=max_iter)
        be.sync()
        if i >= warmups:
            times.append(time.perf_counter() - t)
    return {**stats(times), "iterations": its, "converged": converged, "tol": tol,
            "l2_error": solver.l2_error(u, exact), "rel_residual_true_f64": solver.true_relative_residual(u, b, u0)}, u


def run_suite(log, sizes=(128, 256, 512, 1024), iterations=200, repeats=7, dtypes=("float32", "float64")):
    """Every backend/dtype/size. Unsupported or failing combinations are logged as failures."""
    env = records.environment()
    for n in sizes:
        for dtype in dtypes:
            reference = None
            for name in available_backends():
                params = {"test": "jacobi", "backend": name, "n": n, "dtype": dtype,
                          "iterations": iterations, "repeats": repeats, "warmups": 2}
                try:
                    result, field = jacobi_benchmark(name, n, dtype, iterations, repeats)
                    if reference is None:
                        reference = field  # numpy, same dtype
                    result["max_abs_diff_vs_numpy"] = float(np.max(np.abs(field.astype(np.float64) - reference)))
                    records.append(log, "benchmark", params, result, env=env)
                    print(f"jacobi n={n:5d} {dtype} {name:10s} {result['median_s']*1e3:9.2f} ms "
                          f"{result['mlups']:8.0f} MLUPS diff={result['max_abs_diff_vs_numpy']:.1e}")
                except (ValueError, RuntimeError) as e:
                    records.append(log, "benchmark", params, status="failed", error=str(e), env=env)
                    print(f"jacobi n={n:5d} {dtype} {name:10s} not run: {e}")


def run_cg(log, sizes=(128, 256, 512), repeats=5):
    """Time to the same tolerance on every backend. float32 cannot reach tight tolerances."""
    env = records.environment()
    for n in sizes:
        for dtype, tol in (("float32", 1e-4), ("float64", 1e-10)):
            for name in available_backends():
                params = {"test": "cg", "backend": name, "n": n, "dtype": dtype, "tol": tol,
                          "repeats": repeats, "warmups": 1}
                try:
                    result, _ = cg_benchmark(name, n, dtype, tol, repeats)
                    records.append(log, "benchmark", params, result, env=env)
                    print(f"cg     n={n:5d} {dtype} {name:10s} {result['median_s']*1e3:9.2f} ms "
                          f"its={result['iterations']} converged={result['converged']} err={result['l2_error']:.2e}")
                except (ValueError, RuntimeError) as e:
                    records.append(log, "benchmark", params, status="failed", error=str(e), env=env)


def convergence_study(log, sizes=(16, 32, 64, 128, 256)):
    """Error against the exact solution should fall as h^2 (observed order near 2)."""
    env = records.environment()
    rows = []
    be = solver.Backend("numpy", "float64")
    for n in sizes:
        u0, b, exact = solver.problem(n)
        u, its, converged, history = solver.cg(be, u0, b, tol=1e-12)
        rows.append({"n": n, "h": 1 / (n + 1), "iterations": its, "converged": converged,
                     "l2_error": solver.l2_error(u, exact), "order": None,
                     "residual_history": history[:: max(1, len(history) // 100)]})
    for a, c in zip(rows, rows[1:]):
        c["order"] = math.log(a["l2_error"] / c["l2_error"]) / math.log(a["h"] / c["h"])
    records.append(log, "convergence", {"sizes": list(sizes), "tol": 1e-12, "dtype": "float64"}, rows, env=env)
    return rows
