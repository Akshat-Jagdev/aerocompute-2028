"""Recomputes the headline numbers listed in docs/claims.json from the logs. A claim that no longer follows from the evidence fails.

docs/claims.json holds the claims; docs/EVIDENCE.md is generated from it with `claims --write`. A pass means the number follows from
the recorded log. It does not mean that another machine would give the same number.
"""
import json
import math
import statistics
from pathlib import Path

from . import bench, records, report, runtime, workloads

ROOT = Path(__file__).resolve().parent.parent


def _head(log, n):
    return next(h for h in report.headline(report.benchmark_rows(log)) if h["n"] == n)


def _latest(log, kind, **params):
    found = [r for r in report.latest(log, kind) if all(r["params"].get(k) == v for k, v in params.items())]
    if not found:
        raise LookupError(f"no {kind} record with {params}")
    return found[-1]


def gpu_vs_iterative(log, n):
    h = _head(log, n)
    return h["gpu_speedup"], h["gpu_speedup_ci"]


def gpu_vs_direct(log, n):
    h = _head(log, n)
    return bench.ratio_ci(h["direct"]["times_s"], h["gpu"]["times_s"])


def worst_error(log):
    """Largest error of any ranked answer, as a multiple of the grid's own error."""
    return max(r["error_ratio"] for r in report.benchmark_rows(log) if r["test"] == "matched" and r["status"] == "ok"), None


def order(log, kind="convergence"):
    """From the two finest errors and spacings, not the stored order."""
    a, b = _latest(log, kind)["result"]["grids"][-2:]
    if not (a["converged"] and b["converged"]):
        raise ValueError("a grid did not converge")
    error = lambda g: g["error"] if "error" in g else g["l2_error"]
    return math.log(error(a) / error(b)) / math.log((b["n"] + 1) / (a["n"] + 1)), None


def cavity_error(log, re=100):
    """Largest difference from the spectral reference after extrapolation."""
    r = _latest(log, "cavity", re=re)["result"]
    return max(abs(r["grid_convergence"][k]["extrapolated"] - v) for k, v in r["spectral_reference"].items()), None


def workload_ratio(log, workload, phase):
    row = next(w for w in workloads.comparison(log) if w["workload"] == workload)[phase]
    return row["ratio"], row["ci"]


def workload_accuracy(log):
    return max(r["result"]["error_over_limit"] for r in report.latest(log, "workload") if r["status"] == "ok"), None


def petsc_agreement(log):
    return max(r["result"]["petsc_distance"] for r in report.latest(log, "workload-reference")), None


def gpu_size_anomaly(log, slow, fast):
    """GPU run time of the smaller cube over that of the larger one, both timed alone. Above 1 means less work took longer."""
    solo = _latest(log, "runtime-profile")["result"]["solo"]
    return statistics.median(solo[slow]["gpu"]) / statistics.median(solo[fast]["gpu"]), None


def threaded_direct_gain(log, n):
    """Direct solver: one thread over all threads."""
    t = {r["method"]: r["times_s"] for r in report.benchmark_rows(log) if r["n"] == n and r["test"] == "matched" and r["method"] in bench.DIRECT}
    return bench.ratio_ci(t["dst"], t["dst-mt"])


def workload_value(log, workload, backend, dtype, field, method="pcg"):
    """Median seconds of 'total' or 'solve', or bytes per unknown for 'memory'."""
    r = _latest(log, "workload", workload=workload, backend=backend, dtype=dtype, method=method)
    if r["status"] != "ok":
        raise ValueError(f"that case failed: {r['error']}")
    if field == "memory":
        return r["result"]["memory_bytes"] / r["params"]["unknowns"], None
    return statistics.median(r["result"][field]["times_s"]), None


def closest_miss(log, workload, dtype):
    """Smallest error over limit that plain PCG reached on any backend; every one of them must have failed."""
    rows = [r for r in report.latest(log, "workload") if (r["params"].get("workload"), r["params"].get("method"), r["params"].get("dtype")) == (workload, "pcg", dtype)]
    if any(r["status"] == "ok" for r in rows):
        raise ValueError("a case succeeded")
    return min(r["result"]["error_over_limit"] for r in rows if (r["result"] or {}).get("error_over_limit")), None


def dispatch(log, seed, field, rule=None):
    q = _latest(log, "dispatch-validation", seed=seed)["result"]
    r = runtime.score(q["batches"], q["coverage_runs"])
    return (r["rules"][rule] if rule else r)[field], None


CHECKS = {f.__name__: f for f in (gpu_vs_iterative, gpu_vs_direct, worst_error, order, cavity_error, workload_ratio, workload_accuracy,
                                  petsc_agreement, gpu_size_anomaly, threaded_direct_gain, workload_value,
                                  closest_miss, dispatch)}


def evaluate(claim):
    """Returns (passed, value, interval, problem)."""
    try:
        if not (ROOT / claim["log"]).exists():
            return False, None, None, "the log is missing"
        ok, message = records.verify(ROOT / claim["log"])
        if not ok:
            return False, None, None, message
        value, ci = CHECKS[claim["check"]](ROOT / claim["log"], **claim.get("args", {}))
    except (LookupError, StopIteration, OSError, TypeError, ValueError) as e:
        return False, None, None, f"cannot be computed: {type(e).__name__} {e}"
    if "at_most" in claim:
        return value <= claim["at_most"], value, ci, None
    close = abs(value - claim["expect"]) <= 0.5 * 10.0 ** -claim["decimals"] + 1e-12
    return close, value, ci, None


def run(write=False, path=ROOT / "docs" / "claims.json"):
    """Prints one line per claim. Returns 0 when all hold."""
    rows, failed = [], 0
    for c in json.loads(Path(path).read_text())["claims"]:
        ok, value, ci, problem = evaluate(c)
        failed += not ok
        want = f"<= {c['at_most']:g}" if "at_most" in c else f"{c['expect']:.{c['decimals']}f}"
        got = problem or f"{value:.4g}" + (f" [{ci[0]:.4g}, {ci[1]:.4g}]" if ci else "")
        print(f"{'OK  ' if ok else 'FAIL'} {c['id']:4s} {c['statement']}\n          claimed {want}, log gives {got}")
        rows.append([c["id"], c["statement"], want, got, f"`{c['log']}`", c["limits"]])
    print(f"{len(rows) - failed} of {len(rows)} claims follow from the logs")
    if write:
        text = ("# Evidence table\n\nGenerated by `python -m aerocompute claims --write` from `docs/claims.json`. Every value is recomputed from a hash-chained log.\n"
                "Brackets are 95% intervals within one session. They do not cover other machines or sessions.\n\n"
                + report.table(["id", "claim", "claimed", "recomputed", "log", "what it does not show"], rows) + "\n")
        (Path(path).parent / "EVIDENCE.md").write_text(text)
    return 1 if failed else 0
