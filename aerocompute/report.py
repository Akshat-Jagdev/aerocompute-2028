"""Turn the experiment log into tables. Everything printed here is read from the log, never typed in."""
import csv
import json
import statistics
from pathlib import Path

from . import records, scheduler
from .bench import DIRECT, ratio_ci

COLUMNS = ["time_utc", "git_commit", "test", "method", "backend", "dtype", "n", "status", "median_s", "ci_low_s", "ci_high_s",
           "min_s", "max_s", "stdev_s", "repeats", "iterations", "tol", "error_ratio", "l2_error", "rel_residual",
           "cold_first_call_s", "transfer_round_trip_s", "device_allocated_bytes", "mlups", "error"]


def latest(log, kind):
    """Newest record of each parameter set of one kind, oldest first."""
    out = {}
    for r in records.read(log):
        if r["kind"] == kind:
            out.pop(r["params_hash"], None)      # a rerun moves to the end, so [-1] is the newest
            out[r["params_hash"]] = r
    return list(out.values())


def benchmark_rows(log):
    rows = []
    for r in latest(log, "benchmark"):
        p, res = r["params"], r["result"] or {}
        lo, hi = res.get("median_ci95_s") or (None, None)
        row = {c: res.get(c, p.get(c)) for c in COLUMNS}
        row.update(time_utc=r["time_utc"], git_commit=r["environment"].get("git_commit"), status=r["status"],
                   error=r["error"], ci_low_s=lo, ci_high_s=hi, times_s=res.get("times_s"), workers=res.get("workers"))
        rows.append(row)
    return sorted(rows, key=lambda x: (x["test"], x["n"], x["median_s"] or 1e9))


def headline(rows):
    """Per grid size: best iterative CPU run, best GPU run, and the ratio with its uncertainty.
    `direct` is the faster of the single- and multi-threaded sine transform.

    Uses only the runs with the most repeats at that size, so a quick trial never competes with a full run.
    """
    out = []
    ok = [r for r in rows if r["test"] == "matched" and r["status"] == "ok"]
    for n in sorted({r["n"] for r in ok}):
        repeats = max(r["repeats"] for r in ok if r["n"] == n)

        def best(rule):
            return min((r for r in ok if r["n"] == n and r["repeats"] == repeats and rule(r)), key=lambda r: r["median_s"], default=None)
        gpu = best(lambda r: r["backend"] in ("torch-mps", "torch-cuda"))
        cpu = best(lambda r: r["backend"] in ("numpy", "torch-cpu") and r["method"] not in DIRECT)
        row = {"n": n, "cpu": cpu, "gpu": gpu, "direct": best(lambda r: r["method"] in DIRECT), "cg": best(lambda r: r["method"] == "cg"),
               "cpu64": best(lambda r: r["method"] == "mg" and r["dtype"] == "float64" and r["backend"] in ("numpy", "torch-cpu"))}
        if gpu and cpu:
            row["gpu_speedup"], row["gpu_speedup_ci"] = ratio_ci(cpu["times_s"], gpu["times_s"])
        out.append(row)
    return out


def sessions(log):
    """Repeat runs of the same matched-accuracy case: newest median over the one before it."""
    history = {}
    for r in records.read(log):
        if r["kind"] == "benchmark" and r["params"]["test"] == "matched" and r["status"] == "ok":
            history.setdefault(r["params_hash"], []).append(r)
    return [{"n": h[-1]["params"]["n"], "case": f"{h[-1]['params']['method']} {h[-1]['params']['dtype']} {h[-1]['params']['backend']}",
             "ratio": h[-1]["result"]["median_s"] / h[-2]["result"]["median_s"]} for h in history.values() if len(h) > 1]


def in_policy_order(by_policy):
    """The log stores keys alphabetically; show weakest baseline to final method instead."""
    return [(p, by_policy[p]) for p in scheduler.POLICIES if p in by_policy]


def table(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
                     + ["| " + " | ".join("" if v is None else str(v) for v in r) + " |" for r in rows])


def ms(x):
    return None if x is None else f"{x * 1e3:.2f}"


def markdown(log):
    _, message = records.verify(log)
    rows, out = benchmark_rows(log), []
    everything = records.read(log)
    env = everything[-1]["environment"] if everything else {}
    out += ["# Generated results", "", f"Log: {message}. Rules label: {records.RULES}.",
            "Independent research prototype on generic equations. Not an FIA tool, no compliance claim.", "",
            "## Machine", "```json", json.dumps(env, indent=1), "```", ""]
    name = lambda r: r and f"{r['method']} {r['dtype']} {r['backend']}"
    head = headline(rows)
    threaded = any(r["method"] == "dst-mt" for r in rows)        # older logs only have the single-threaded transform
    if head:
        out += ["## GPU against CPU at equal accuracy (measured)", "",
                table(["n", "best iterative CPU", "ms", "best GPU", "ms", "GPU speed-up [95% CI]", "direct DST on CPU, ms", *(["DST threads"] if threaded else [])],
                      [[h["n"], name(h["cpu"]), ms(h["cpu"]["median_s"]), name(h["gpu"]), h["gpu"] and ms(h["gpu"]["median_s"]),
                        h.get("gpu_speedup") and f"{h['gpu_speedup']:.2f} [{h['gpu_speedup_ci'][0]:.2f}, {h['gpu_speedup_ci'][1]:.2f}]",
                        h["direct"] and ms(h["direct"]["median_s"]), *([h["direct"] and (h["direct"]["workers"] or 1)] if threaded else [])] for h in head]), ""]
    again = sessions(log)
    if again:
        worst = sorted(again, key=lambda x: -abs(x["ratio"] - 1))
        out += ["## Repeatability between sessions (measured)", "",
                f"{len(again)} cases were run in two separate sessions. Newest median divided by the previous one: "
                f"{sum(abs(x['ratio'] - 1) <= 0.05 for x in again)} of {len(again)} within 5%. Largest changes:", "",
                table(["n", "case", "ratio"], [[x["n"], x["case"], f"{x['ratio']:.2f}"] for x in worst[:5]]), ""]
    for r in latest(log, "float32-match")[-1:]:
        if r["status"] == "ok":
            p, res = r["params"], r["result"]
            out += ["## Float32 on CPU against float32 on GPU, same error (measured)", "",
                    f"Every solve ends within {p['target']:g} (relative L2) of the CPU float64 answer. Medians over {p['launches']} new processes. "
                    "Times include copies to and from the GPU. \"First\" is the first solve in a new process.", "",
                    table(["n", "backend", "V-cycles", "error against float64", "warm solve, ms", "first solve, ms", "copies, ms"],
                          [[x["n"], x["backend"], x["cycles"], f"{x['error']:.2e}", ms(x["warm"]["median_s"]), ms(x["first"]["median_s"]), ms(x["copy_s"])] for x in res["rows"]]), "",
                    table(["n", "fastest CPU backend", "GPU speed-up, warm [95% CI]", "GPU speed-up, first solve [95% CI]"],
                          [[x["n"], x["cpu"], *(f"{x[k + '_speedup']:.2f} [{x[k + '_speedup_ci'][0]:.2f}, {x[k + '_speedup_ci'][1]:.2f}]" for k in ("warm", "first"))] for x in res["pairs"]]), ""]
    profile = {}
    for r in records.read(log):
        if r["kind"] == "benchmark" and r["params"]["test"] == "profile" and r["status"] == "ok":
            profile[r["params"]["n"], r["params"]["backend"]] = r["result"]
    if profile:
        out += ["## Where one refined multigrid cycle spends its time (measured)", "",
                table(["n", "backend", "float32 V-cycle, ms", "float64 work on host, ms", "copy both ways, ms"],
                      [[n, be, *(f"{p[k] * 1e3:.2f}" for k in ("v_cycle_s", "host_float64_s", "round_trip_s"))] for (n, be), p in sorted(profile.items())]), ""]
    for test, title in (("matched", "All matched-accuracy runs (measured)"), ("kernel", "Raw stencil kernel, float32 (measured; not a time to solution)"),
                        ("cavity", "Cavity flow per backend (measured)")):
        sel = [r for r in rows if r["test"] == test]
        if sel:
            out += [f"## {title}", "", table(["n", "method", "dtype", "backend", "median ms", "95% CI ms", "iterations", "error / discretisation error", "Mpoints/s", "status"],
                    [[r["n"], r["method"], r["dtype"], r["backend"], ms(r["median_s"]), r["ci_low_s"] and f"{ms(r['ci_low_s'])} to {ms(r['ci_high_s'])}",
                      r["iterations"], r["error_ratio"] and f"{r['error_ratio']:.3f}", r["mlups"] and round(r["mlups"]),
                      r["status"] if r["status"] == "ok" else f"FAILED: {r['error']}"] for r in sel]), ""]
    for r in latest(log, "convergence")[-1:]:
        out += ["## Poisson grid convergence (measured)", "", table(["n", "V-cycles", "L2 error", "observed order"],
                [[g["n"], g["iterations"], f"{g['l2_error']:.3e}", g["order"] and f"{g['order']:.3f}"] for g in r["result"]["grids"]]), ""]
    for r in latest(log, "cavity"):
        ref = r["result"]["spectral_reference"] or {}
        keys = ("u_min", "v_max", "v_min", "psi_min")
        gc = r["result"]["grid_convergence"]
        out += [f"## Cavity flow, Re = {r['params']['re']} (measured, status {r['status']})", "",
                table(["cells", *keys, "max diff to Ghia u", "v"], [[g["cells"], *(f"{g[k]:.5f}" for k in keys), f"{g['u_max_diff']:.4f}", f"{g['v_max_diff']:.4f}"] for g in r["result"]["grids"]]
                      + [["extrapolated", *(gc[k]["extrapolated"] and f"{gc[k]['extrapolated']:.5f}" for k in keys), "", ""],
                         ["observed order", *(gc[k]["order"] and f"{gc[k]['order']:.2f}" for k in keys), "", ""],
                         ["spectral reference", *(ref.get(k) for k in keys), "", ""]]), ""]
    for r in latest(log, "live-schedule")[-1:]:
        if r["status"] == "ok":
            out += ["## Real schedules on this machine (measured)", "",
                    table(["plan", "predicted s", "measured s", "min to max s", "measured / predicted"],
                          [[k, f"{p['predicted_s']:.2f}", f"{p['median_s']:.2f}", f"{p['min_s']:.2f} to {p['max_s']:.2f}", f"{p['measured_over_predicted']:.2f}"]
                           for k, p in r["result"]["policies"].items()]), "",
                    table(["n", *(f"{k} worker(s)" for k in range(1, r["params"]["cpu_workers"] + 1))],
                          [[n, *(f"{x / t[0]:.2f}x" for x in t)] for n, t in sorted(r["result"]["job_time_by_active_cpu_workers_s"].items(), key=lambda x: int(x[0]))]),
                    "", "Second table: time per job relative to one CPU worker.", ""]
    fixed = [r for r in latest(log, "fixed-inventory") if r["status"] == "ok"]
    if fixed:
        out += ["## Scheduling on fixed installed hardware (modelled, invented devices)", "",
                "The installed hardware is checked against the cap first, idle devices included. FIFO and greedy: median over random arrival orders.", "",
                table(["scenario", "installed", "rated kW", "optimised, s", "gap to bound", "FIFO, s", "FIFO / optimised", "greedy / optimised"],
                      [[r["params"]["config"], ", ".join(f"{v} {k}" for k, v in x["counts"].items() if v), f"{x['tdp_w'] / 1000:g}", f"{x['optimised_s']:,.0f}", f"{x['gap_to_bound']:.1%}",
                        f"{x['fifo']['median_s']:,.0f}", f"{x['fifo']['over_optimised']:.2f}", f"{x['greedy']['over_optimised']:.2f}"] for r in fixed for x in [r["result"]]]), ""]
    for r in latest(log, "fixed-inventory-exact")[-1:]:
        g = r["result"]["gap_to_optimum"]
        out += [f"On {r['params']['instances']} small random cases with the hardware fixed, gap to the proven optimum:", "",
                table(["scheduling", "median", "p90", "worst"], [[k, *(f"{g[k][q]:.1%}" for q in ("median", "p90", "max"))] for k in ("fifo", "greedy", "optimised")]), ""]
    for r in latest(log, "policy-exact")[-1:]:
        out += ["## Gap to the proven optimum, small random cases (modelled)", "", table(["policy", "median", "p90", "worst", "infeasible"],
                [[k, f"{g['median']:.1%}", f"{g['p90']:.1%}", f"{g['max']:.1%}", r["result"]["infeasible"][k]] for k, g in in_policy_order(r["result"]["gap_to_optimum"])]), ""]
    for r in latest(log, "policy-sensitivity")[-1:]:
        out += ["## Hypothetical 125 kW fleet (modelled, invented devices)", "",
                table(["accelerator speed-up", "CPU-locked work", "gain vs rate-optimised CPU-only", "accelerator share of TDP", "gap to bound"],
                      [[c["speedup"], f"{c['cpu_locked_share']:.0%}", f"{c['gain_vs_cpu_only']:.2f}x", f"{c['accelerator_tdp_share']:.0%}", f"{c['gap_to_bound']:.1%}"]
                       for c in r["result"]["cells"]]), ""]
    for r in latest(log, "policy-estimate-error")[-1:]:
        out += ["## Wrong runtime estimates (modelled)", "", table(["noise sigma", "static plan, s", "dynamic dispatch, s", "FIFO plan, s"],
                [[x["sigma"], *(f"{x[k]['median']:,.0f}" for k in ("static", "dynamic", "fifo static"))] for x in r["result"]["rows"]]), ""]
    return "\n".join(out + workload_sections(log) + dispatch_sections(log))


def workload_sections(log):
    from . import workloads                      # imported here: workloads.py uses this module
    out, results, references = [], latest(log, "workload"), {r["params"]["workload"]: r["result"] for r in latest(log, "workload-reference")}
    for r in latest(log, "convergence-3d")[-1:]:
        out += ["## 3D variable-coefficient diffusion: grid convergence (measured)", "", table(["n", "unknowns", "iterations", "error", "observed order", "independent residual"],
                [[g["n"], g["unknowns"], g["iterations"], f"{g['error']:.3e}", g["order"] and f"{g['order']:.3f}", f"{g['true_residual']:.1e}"] for g in r["result"]["grids"]]), ""]
    span = lambda c: f"{c['ratio']:.2f} [{c['ci'][0]:.2f}, {c['ci'][1]:.2f}]" if "ratio" in c else None
    label = lambda r: r and f"{r['params']['method']} {r['params']['dtype']} {r['params']['backend']}"
    compared = workloads.comparison(log)
    if compared:
        out += ["## Workloads without a direct-solver shortcut: CPU against GPU at equal accuracy (measured)", "",
                "Each run solves the same right-hand side with fresh set-up. Solve-only times exclude set-up. Reuse across different right-hand sides was not measured. Ratios above 1 mean the GPU was faster.", ""]
        for phase, title in (("total", "one right-hand side, set-up + solve"), ("solve", "solve only")):
            out += [table(["workload", "unknowns", f"fastest CPU, {title}", "ms", "fastest GPU", "ms", "GPU speed-up [95% CI]"],
                          [[c["workload"], c["unknowns"], label(p["cpu"]), p["cpu"] and ms(p["cpu"]["result"][phase]["median_s"]),
                            label(p["gpu"]), p["gpu"] and ms(p["gpu"]["result"][phase]["median_s"]), span(p)] for c in compared for p in [c[phase]]]), ""]
    for name in dict.fromkeys(r["params"]["workload"] for r in results):
        here = [r for r in results if r["params"]["workload"] == name]
        ok, failed = sorted((r for r in here if r["status"] == "ok"), key=lambda r: r["result"]["total"]["median_s"]), [r for r in here if r["status"] != "ok"]
        out += [f"### {name}", ""]
        if name in references:
            distance = references[name]["petsc_distance"]
            out += [f"Reference residual {references[name]['true_residual']:.1e}. "
                    + ("Not cross-checked by PETSc." if distance is None else f"PETSc's independent answer differs by {distance:.1e} (relative)."), ""]
        if ok:
            out += [table(["case", "total, ms", "95% CI, ms", "set-up, ms", "solve, ms", "iterations", "error / limit", "independent residual", "memory, MB", "memory is"],
                          [[label(r), ms(q["total"]["median_s"]), q["total"]["median_ci95_s"] and " to ".join(map(ms, q["total"]["median_ci95_s"])), ms(q["setup"]["median_s"]), ms(q["solve"]["median_s"]),
                            q["iterations"], f"{q['error_over_limit']:.3f}", None if q["true_residual"] is None else f"{q['true_residual']:.1e}",
                            q["memory_bytes"] and f"{q['memory_bytes'] / 1e6:.0f}", q["memory_kind"]] for r in ok for q in [r["result"]]]), ""]
        if failed:
            out += [table(["not timed or not accurate", "reason"], [[" ".join(str(r["params"][k]) for k in ("method", "dtype", "backend") if k in r["params"]), r["error"]] for r in failed]), ""]
    return out


def dispatch_sections(log):
    out = []
    for r in latest(log, "runtime-profile")[-1:]:
        if r["status"] == "ok":
            q = r["result"]
            cells = [(name, kind) for name in q["loaded"] for kind in q["loaded"][name]]
            mid = lambda x: ms(statistics.median(x))
            out += ["## Measured run times used for dispatch", "", f"Workers: {', '.join(f'{n} {k} ({q['solvers'][k]})' for k, n in q['workers'].items())}.", "",
                    table(["job type", "worker", "alone, ms", "all workers busy, ms", "samples busy"],
                          [[n, k, mid(q["solo"][n][k]), mid(q["loaded"][n][k]), len(q["loaded"][n][k])] for n, k in cells]), ""]
            if q["not_eligible"]:
                out += [table(["not eligible", "reason"], list(q["not_eligible"].items())), ""]
    for r in latest(log, "dispatch-validation"):          # every design, not only the newest
        if r["status"] == "ok":
            q = r["result"]
            out += [f"## Dispatch on held-out batches (measured), seed {r['params']['seed']}", "",
                    f"Job types never timed, only estimated: {', '.join(q['unseen_types']) or 'none'}. Calibration batches: {r['params']['calibration_batches']}.", "",
                    *([f"Coverage: {q['predictions']} fresh random batches, one run each, optimised rule: {q['inside_interval']} finished inside the interval (aimed for "
                       f"{q['coverage_expected']:.0%}). Prediction error: median {q['median_error']:.1%}, worst {q['worst_error']:.1%}.", "",
                       f"Rules: {len(q['batches'])} other batches, {r['params']['rounds']} rounds each. Measured over predicted time, median: "
                       f"{q['rules']['optimised']['measured_over_predicted']:.2f} when planned from times under load, {q['rules']['optimised-solo']['measured_over_predicted']:.2f} from solo times."]
                      if "coverage_runs" in q else
                      [f"**Superseded design: do not quote its coverage.** It calibrated on single runs and scored medians of {r['params']['rounds']} rounds across four rules: "
                       f"{q['inside_interval']} of {q['predictions']} inside, nominal {q['coverage_expected']:.0%}."]), "",
                    table(["rule", "measured time / earliest finish, median", "best", "worst", "largest predicted gap to the optimum", "optimum proved"],
                          [[k, f"{x['measured_over_greedy']:.2f}", f"{x['best_over_greedy']:.2f}", f"{x['worst_over_greedy']:.2f}",
                            None if x["predicted_gap_to_optimum_max"] is None else f"{x['predicted_gap_to_optimum_max']:.1%}", f"{x['optimum_proved']} of {len(q['batches'])}"]
                           for k, x in q["rules"].items()]), ""]
    return out


def export(log, outdir):
    ok, message = records.verify(log)
    if not ok:
        raise RuntimeError(f"log failed verification: {message}")
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "benchmarks.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(benchmark_rows(log))
    (out / "report.md").write_text(markdown(log) + "\n")
    commits = sorted({r["environment"].get("git_commit") or "none" for r in records.read(log)})
    (out / "manifest.json").write_text(json.dumps({
        "log": Path(log).name, "records": len(records.read(log)), "head_hash": records.head(log), "code_commits": commits,
        "any_run_on_modified_code": any(r["environment"].get("git_dirty") for r in records.read(log)),
        "failed_records": sum(r["status"] == "failed" for r in records.read(log)), "environment": records.environment()}, indent=1))
    return out
