"""Equal-accuracy timing of the 3D variable-coefficient and unstructured-matrix workloads, against PETSc.

Every case gets the loosest power-of-ten tolerance whose answer is accurate enough, and every timed answer is checked again. Set-up
and solve are timed apart: algebraic multigrid pays for its hierarchy once, so one right-hand side and many are different decisions.
"""
import math
import random
import subprocess
import tempfile
import time
import tracemalloc
from pathlib import Path

import numpy as np

from . import bench, elliptic, petsc, records

DISCRETE = 1.05          # diffusion: total error at most this times the grid's own error
TO_REFERENCE = 1e-6      # published matrix: relative distance from the float64 reference solution
EXPONENTS = range(1, 13)
CASE_FAILURES = (ValueError, RuntimeError, MemoryError, ArithmeticError, subprocess.TimeoutExpired)


def reference(system, folder, backend):
    """Tight float64 solve that fixes the accuracy limit, cross-checked by PETSc when it is installed."""
    x, its, met = elliptic.Solver("pcg", backend, "float64", system).solve(1e-12)
    if met is None:
        raise RuntimeError(f"{system.name}: no float64 reference after {its} iterations")
    out = {"iterations": its, "true_residual": system.residual(x), "petsc_distance": None}
    if system.faces:
        out["grid_error"] = system.error(x)
        system.limit = DISCRETE * out["grid_error"]
    else:
        system.ref, system.scale, system.limit = x, float(np.linalg.norm(x)), TO_REFERENCE
    where = elliptic.save(system, folder)
    if petsc.home():
        answer = petsc.solve(1, dir=where, tols=[1e-12], limit=system.limit, save=str(where / "petsc.npy"))["runs"][-1]
        y = np.load(where / "petsc.npy")
        out["petsc_distance"] = float(np.linalg.norm(y - x) / np.linalg.norm(x))
        if not answer["converged"] or out["petsc_distance"] > 1e-8 or system.residual(y) > 1e-10:
            raise RuntimeError(f"{system.name}: PETSc and this solver disagree by {out['petsc_distance']:.1e}")
    return where, out


def cases(ranks):
    """(method, backend, dtype). PETSc's 'dtype' is its build, float64."""
    out = []
    for name in bench.available_backends():
        if name != "torch-mps":
            out.append(("pcg", name, "float64"))
        out += [("pcg", name, "float32"), ("pcg-refined", name, "float32")]
    return out + [("petsc-cg-gamg", f"petsc-{r}", "float64") for r in ranks]


class Case:
    def __init__(self, key, system, folder):
        self.method, self.backend, self.dtype = key
        self.system, self.folder, self.memory, self.memory_kind = system, folder, None, "unavailable"
        self.ranks = int(self.backend.split("-")[1]) if self.backend.startswith("petsc") else None

    def calibrate(self):
        """Returns (tolerance or None, smallest error over limit seen). Doubles as the warm-up and the memory measurement."""
        s = self.system
        if self.ranks:
            a = petsc.solve(self.ranks, dir=self.folder, tols=[10.0**-i for i in EXPONENTS], limit=s.limit, stop_when_accurate=True)
            last = a["runs"][-1]
            self.memory, self.memory_kind = a["peak_rss_bytes"], "peak resident memory of all ranks, Python included"
            return (last["tol"] if last["converged"] and last["error"] <= s.limit else None), min(r["error"] for r in a["runs"]) / s.limit
        torch, seen = None, []

        def accept(x):
            seen.append(s.error(x))
            return seen[-1] <= s.limit

        if self.backend == "torch-cuda":
            import torch
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
        elif self.backend == "numpy":
            tracemalloc.start()
        try:
            x, _, tol = elliptic.Solver(self.method, self.backend, self.dtype, s).solve(1e-12, accept=accept)
            if torch:
                self.memory, self.memory_kind = int(torch.cuda.max_memory_allocated()), "peak allocated on the GPU"
            elif self.backend == "numpy":
                self.memory, self.memory_kind = tracemalloc.get_traced_memory()[1], "peak allocated by the solver"
        finally:
            tracemalloc.stop()
        return tol, float(np.nanmin([*seen, s.error(x), np.inf])) / s.limit

    def run(self, tol):
        """Returns set-up seconds, solve seconds, iterations, error, relative residual, converged. The checks are not timed."""
        if self.ranks:                           # new processes each round: the first solve is a warm-up
            r = petsc.solve(self.ranks, dir=self.folder, tols=[tol], limit=self.system.limit, repeats=2)["runs"][-1]
            return r["setup_s"], r["solve_s"], r["iterations"], r["error"], r["true_residual"], r["converged"]
        t = time.perf_counter()
        s = elliptic.Solver(self.method, self.backend, self.dtype, self.system)
        t1 = time.perf_counter()
        x, its, met = s.solve(tol)
        took = time.perf_counter() - t1
        return t1 - t, took, its, self.system.error(x), self.system.residual(x), met is not None


def run_system(log, system, rounds, ranks, max_case_s, seed, env, provenance=None):
    order = random.Random(seed)
    with tempfile.TemporaryDirectory() as tmp:
        best64 = "torch-cuda" if "torch-cuda" in bench.available_backends() else "torch-cpu"
        folder, ref = reference(system, tmp, best64)
        shared = {"workload": system.name, "unknowns": system.b.size, "nonzeros": int(system.A.nnz), "rounds": rounds, "order_seed": seed,
                  "accuracy": f"error within {DISCRETE} x grid error" if system.faces else f"within {TO_REFERENCE:g} of the float64 reference"}
        records.append(log, "workload-reference", shared, {**ref, "limit": system.limit, "provenance": provenance}, env=env)
        ready = []
        for key in cases(ranks):
            case, params = Case(key, system, folder), {**shared, "method": key[0], "backend": key[1], "dtype": key[2]}
            t = time.perf_counter()
            try:
                tol, ratio = case.calibrate()
                took = time.perf_counter() - t
                error = (f"no tolerance down to 1e-12 is accurate enough; closest checkpoint {ratio:.3g} x the limit" if tol is None
                         else f"calibration took {took:.0f} s, over max_case_s = {max_case_s}: not timed" if took > max_case_s else None)
            except CASE_FAILURES as e:
                error, ratio = f"{type(e).__name__}: {e}", None
            if ratio is not None and not math.isfinite(ratio):
                ratio = None                     # JSON has no NaN or infinity
            if error:
                records.append(log, "workload", params, {"error_over_limit": ratio}, "failed", error, env)
                print(f"{system.name:16s} {key[0]:14s} {key[2]} {key[1]:10s} FAILED {error[:110]}")
            else:
                ready.append((case, params, tol, []))
        for _ in range(rounds):
            order.shuffle(ready)
            for item in list(ready):
                case, params, tol, runs = item
                try:
                    run = case.run(tol)
                    if not all(math.isfinite(x) for x in run[:5]):
                        raise ValueError("non-finite timing, iteration count, error or residual")
                    runs.append(run)
                except CASE_FAILURES as e:      # one broken case must not lose the others
                    ready.remove(item)
                    records.append(log, "workload", params, {"error_over_limit": None}, "failed", f"stopped while being timed: {type(e).__name__}: {e}", env)
        for case, params, tol, runs in sorted(ready, key=lambda c: np.median([r[0] + r[1] for r in c[3]])):
            setup, solve, its, errors, residuals, converged = zip(*runs)
            worst, residual = float(np.max(errors)) / system.limit, float(np.max(residuals))
            result = {"tol": tol, "iterations": its[-1], "error_over_limit": worst if math.isfinite(worst) else None,
                      "true_residual": residual if math.isfinite(residual) else None, "converged": all(converged),
                      "setup": bench.stats(setup), "solve": bench.stats(solve), "total": bench.stats([a + b for a, b in zip(setup, solve)]),
                      "memory_bytes": case.memory, "memory_kind": case.memory_kind}
            ok = worst <= 1 and all(converged)
            records.append(log, "workload", params, result, "ok" if ok else "failed", None if ok else "a timed answer missed the accuracy limit or did not converge", env)
            print(f"{system.name:16s} {case.method:14s} {case.dtype} {case.backend:10s} total {result['total']['median_s'] * 1e3:9.1f} ms  "
                  f"set-up {result['setup']['median_s'] * 1e3:8.1f}  solve {result['solve']['median_s'] * 1e3:8.1f}  its {its[-1]:5d}  error/limit {worst:.3f}")


def run(log, config, base="."):
    env, seed = records.environment(), config.get("seed", 2028)
    ranks = config["petsc_ranks"] if petsc.home() else []
    if not ranks:
        print(f"PETSc baseline skipped: {petsc.HELP}")
        records.append(log, "workload", {"workload": "all", "method": "petsc-cg-gamg"}, status="failed", error="PETSc environment not found", env=env)
    for n in config["diffusion_sizes"]:
        run_system(log, elliptic.diffusion(n), config["rounds"], ranks, config["max_case_s"], seed, env)
    for spec in config["matrices"]:
        spec = records.read_config(Path(base) / spec)
        run_system(log, elliptic.matrix(spec, Path(__file__).parent.parent / ".data"), config["rounds"], ranks, config["max_case_s"], seed, env, spec)


def order_study(log, sizes=(15, 31, 63)):
    """Independent check of the discretisation: the error must fall as h squared, for the assembled and matrix-free forms alike."""
    rows = []
    for n in sizes:
        s = elliptic.diffusion(n)
        x, its, met = elliptic.Solver("pcg", "numpy", "float64", s).solve(1e-11)
        rows.append({"n": n, "unknowns": n**3, "iterations": its, "converged": met is not None, "error": s.error(x), "true_residual": s.residual(x), "order": None})
    for a, c in zip(rows, rows[1:]):
        c["order"] = math.log(a["error"] / c["error"]) / math.log((c["n"] + 1) / (a["n"] + 1))
    records.append(log, "convergence-3d", {"sizes": list(sizes), "tol": 1e-11, "dtype": "float64"}, {"grids": rows})
    return rows


def comparison(log):
    """Per workload: fastest CPU and GPU case for one right-hand side (set-up + solve) and for many (solve only), with ratios."""
    from . import report
    rows = [r for r in report.latest(log, "workload") if r["status"] == "ok"]
    out = []
    for name in dict.fromkeys(r["params"]["workload"] for r in rows):
        here = [r for r in rows if r["params"]["workload"] == name]
        row = {"workload": name, "unknowns": here[0]["params"]["unknowns"], "nonzeros": here[0]["params"]["nonzeros"]}
        for phase in ("total", "solve"):
            pick = lambda gpu: min((r for r in here if r["params"]["backend"].endswith(("mps", "cuda")) is gpu), key=lambda r: r["result"][phase]["median_s"], default=None)
            cpu, gpu = pick(False), pick(True)
            row[phase] = {"cpu": cpu, "gpu": gpu}
            if cpu and gpu:
                row[phase]["ratio"], row[phase]["ci"] = bench.ratio_ci(cpu["result"][phase]["times_s"], gpu["result"][phase]["times_s"])
        out.append(row)
    return out
