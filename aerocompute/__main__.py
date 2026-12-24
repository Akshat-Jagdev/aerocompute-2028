"""Command line for the AeroCompute 2028 experiments. Every command appends to the experiment log."""
import argparse
import json
import sys
from pathlib import Path

from . import bench, doctor, live, records, report, runtime, scheduler, study, workloads

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "results" / "experiments.jsonl"


def show_schedule(path, log):
    params = {"config": Path(path).name}
    try:
        config = json.loads(Path(path).read_text())
        params["inputs"] = config
        result = scheduler.compare(*scheduler.load(config))
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as e:
        records.append(log, "schedule", params, status="failed", error=f"{type(e).__name__}: {e}")
        raise SystemExit(f"schedule failed: {e}")
    records.append(log, "schedule", params, result)
    print(f"{config.get('title', path)}\ncap {result['cap_w']/1000:g} kW rated TDP. {result['label']}.\n"
          f"no schedule within the cap can beat {result['lower_bound_s']:,.0f} s")
    for name, r in result["policies"].items():
        if r["feasible"]:
            used = {k: v for k, v in r["counts"].items() if v}
            print(f"  {name:26s} {r['makespan_s']:10,.0f} s  (+{r['gap_to_bound']:.1%})  {r['tdp_w']/1000:.2f} kW  {used}")
        else:
            print(f"  {name:26s} infeasible: {r['reason']}")


def show_dispatch(path, installed, log):
    """Hardware is fixed first and checked against the cap; only then are jobs scheduled on it."""
    params = {"config": Path(path).name, "installed": installed}
    try:
        config = json.loads(Path(path).read_text())
        params["inputs"] = config
        devices, jobs, cap, y = scheduler.load(config)
        counts = ({k: int(v) for k, v in (x.split("=") for x in installed)} if installed
                  else scheduler.select("improved", devices, jobs, cap, y))
        result = scheduler.schedule_installed(devices, counts, jobs, cap, y)
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as e:
        records.append(log, "fixed-inventory", params, status="failed", error=f"{type(e).__name__}: {e}")
        raise SystemExit(f"dispatch failed: {e}")
    records.append(log, "fixed-inventory", params, {k: v for k, v in result.items() if k != "assignments"})
    print(f"{config.get('title', path)}\ninstalled ({'given' if installed else 'chosen by the optimiser'}): { {k: v for k, v in result['counts'].items() if v} }"
          f"\n{result['tdp_w']/1000:g} of {cap/1000:g} kW rated TDP, {result['idle_devices']} device(s) idle. {result['label']}.\n"
          f"  no schedule on this hardware can beat {result['lower_bound_s']:,.0f} s\n"
          f"  optimised  {result['optimised_s']:10,.0f} s  (+{result['gap_to_bound']:.1%})")
    for k in ("fifo", "greedy"):
        r = result[k]
        print(f"  {k:9s}  {r['median_s']:10,.0f} s  median of {result['orders']} arrival orders, {r['min_s']:,.0f} to {r['max_s']:,.0f}  ({r['over_optimised']:.2f}x optimised)")


def show_study(log):
    result = study.exact_gaps(log, 100, seed=99)   # seed 99 was held out while the local search was written
    print("gap to the proven optimum, 100 small random cases")
    for name, g in result["gap_to_optimum"].items():
        print(f"  {name:26s} median {g['median']:.1%}  p90 {g['p90']:.1%}  worst {g['max']:.1%}  infeasible {result['infeasible'][name]}")
    print("installed hardware fixed: gap to the proven optimum, 100 small random cases")
    for name, g in study.fixed_inventory_gaps(log)["gap_to_optimum"].items():
        print(f"  {name:26s} median {g['median']:.1%}  p90 {g['p90']:.1%}  worst {g['max']:.1%}")
    print("hypothetical 125 kW fleet: gain over the rate-optimised CPU-only fleet")
    for c in study.sensitivity(log):
        print(f"  speed-up {c['speedup']:5.2f}  CPU-locked {c['cpu_locked_share']:.0%}  gain {c['gain_vs_cpu_only']:.2f}x"
              f"  accelerators use {c['accelerator_tdp_share']:.0%} of TDP  gap to bound {c['gap_to_bound']:.1%}")
    print("runtime estimates wrong by lognormal noise: median makespan, s")
    for r in study.estimate_error(log):
        print(f"  sigma {r['sigma']:.1f}  " + "  ".join(f"{k} {r[k]['median']:,.0f}" for k in ("static", "dynamic", "fifo static")))


def show_converge(log):
    for c in bench.convergence_study(log):
        print(f"n={c['n']:4d}  V-cycles={c['iterations']:3d}  L2={c['l2_error']:.3e}  order={c['order'] and round(c['order'], 3)}")


def show_converge3d(log):
    for g in workloads.order_study(log):
        print(f"n={g['n']:4d}  unknowns={g['unknowns']:8d}  its={g['iterations']:4d}  error={g['error']:.3e}  order={g['order'] and round(g['order'], 3)}  residual={g['true_residual']:.1e}")


def expect(path, schema):
    config = records.read_config(path)
    if config["schema"] != f"aerocompute/{schema}":
        raise ValueError(f"{path}: this command needs a config with schema aerocompute/{schema}, not {config['schema']}")
    return config


def show_dispatch_measured(path, log):
    profile, r = runtime.run(log, expect(path, "dispatch.v1"), Path(path).parent)
    for what, why in profile["not_eligible"].items():
        print(f"not eligible: {what}: {why}")
    print(f"held-out batches: {len(r['batches'])}, with run times only estimated for: {', '.join(r['unseen_types']) or 'none'}")
    for name, s in r["rules"].items():
        gap = s["predicted_gap_to_optimum_max"]
        print(f"  {name:14s} measured / earliest finish: median {s['measured_over_greedy']:.2f} [{s['best_over_greedy']:.2f}, {s['worst_over_greedy']:.2f}]   "
              + (f"worst predicted gap to the optimum {gap:.1%} ({s['optimum_proved']} proved)" if s["optimum_proved"] else ""))
    print(f"optimised rule, fresh batches run once: {r['inside_interval']} of {r['predictions']} inside the interval (aimed for {r['coverage_expected']:.0%})\n"
          f"prediction error: median {r['median_error']:.1%}, worst {r['worst_error']:.1%}\n"
          f"measured / predicted, planned from times under load: {r['rules']['optimised']['measured_over_predicted']:.2f}, from solo times: {r['rules'][runtime.SOLO]['measured_over_predicted']:.2f}")


def show_plan(path, rule, log):
    batch, found = expect(path, "batch.v1")["jobs"], [r for r in report.latest(log, "runtime-profile") if r["status"] == "ok"]
    if not found:
        raise ValueError(f"{log} has no runtime profile; run 'measure-dispatch CONFIG' with this --log first")
    record, here = found[-1], records.environment()
    if any(record["environment"].get(k) != here.get(k) for k in ("cpu", "cuda_device")):
        print("WARNING: this profile was measured on another machine", file=sys.stderr)
    profile = record["result"]
    if "coverage_batches" not in record["params"]:
        print("Legacy calibration: interval withheld. Reprofile with measure-dispatch for a single-rule interval.")
        profile = profile | {"ratios": []}
    p = runtime.plan(profile, batch, rule)
    print(f"profile of {record['time_utc']} on {record['environment'].get('cpu')}, rule: {rule}")
    slots = {}
    for a in p["assignments"]:
        slots.setdefault((a["slot"], a["device"]), []).append(a["job"])
    for (slot, device), names in sorted(slots.items()):
        print(f"  worker {slot} ({device}): " + ", ".join(f"{names.count(n)} x {n}" for n in dict.fromkeys(names)))
    print(f"predicted finish {p['predicted_s']:.2f} s"
          + (f", interval {p['interval_s'][0]:.2f} to {p['interval_s'][1]:.2f} s (aims to cover {p['coverage']:.0%} of batches, assuming exchangeable single runs under the same workload distribution and machine conditions)" if p["interval_s"] else ""))
    if p["interval_s"]:
        tested = [r for r in report.latest(log, "dispatch-validation") if r["status"] == "ok" and r["params_hash"] == record["params_hash"]]
        print("  " + (f"when tested, {tested[-1]['result']['inside_interval']} of {tested[-1]['result']['predictions']} fresh batches finished inside such an interval" if tested
                      else "this interval has not been tested on fresh batches"))
    if p["estimated"]:
        print(f"NOTE: no timing profile, accuracy not guaranteed, estimated from neighbouring sizes and possibly several times off: {', '.join(sorted(set(p['estimated'])))}")
    print(f"exact optimum under the same run times {p['optimum_s']:.2f} s" if p["optimum_s"] else "exact optimum: not proved for this batch")


def show_cavity(log):
    for re, r in bench.cavity_study(log):
        for g in r["grids"]:
            print(f"Re={re} cells={g['cells']:4d} u_min={g['u_min']:.5f} v_max={g['v_max']:.5f} v_min={g['v_min']:.5f} "
                  f"max diff to Ghia u {g['u_max_diff']:.4f} v {g['v_max_diff']:.4f} steady={g['converged']}")
        for k, v in r["grid_convergence"].items():
            if v["order"]:
                ref = (r["spectral_reference"] or {}).get(k)
                print(f"  {k:7s} order {v['order']:.2f}  extrapolated {v['extrapolated']:.5f}  GCI {v['gci_fine']:.2%}"
                      + (f"  spectral {ref:.5f}" if ref else ""))


def run(a):
    if a.cmd == "detect":
        env = records.environment()
        print(json.dumps(env, indent=1))
        for d in ("mps", "cuda"):
            print(f"{d}: {'available' if d in env['devices_available'] else 'NOT available'}")
    elif a.cmd == "converge":
        show_converge(a.log)
    elif a.cmd == "converge3d":
        show_converge3d(a.log)
    elif a.cmd == "workload":
        workloads.run(a.log, expect(a.config, "workloads.v1"), Path(a.config).parent)
    elif a.cmd == "measure-dispatch":
        show_dispatch_measured(a.config, a.log)
    elif a.cmd == "plan":
        show_plan(a.batch, a.rule, a.log)
    elif a.cmd == "doctor":
        return doctor.run()
    elif a.cmd == "claims":
        from . import claims
        return claims.run(a.write)
    elif a.cmd == "cavity":
        show_cavity(a.log)
    elif a.cmd == "bench":
        bench.run_matched(a.log, a.sizes, a.repeats)
    elif a.cmd == "kernel":
        bench.run_kernel(a.log)
        bench.cavity_backends(a.log)
    elif a.cmd == "profile":
        bench.run_profile(a.log)
    elif a.cmd == "live":
        if live.run(a.log, rounds=a.rounds) is None:
            print("no GPU on this machine; recorded as failed")
    elif a.cmd == "study":
        show_study(a.log)
    elif a.cmd == "schedule":
        show_schedule(a.config, a.log)
    elif a.cmd == "dispatch":
        show_dispatch(a.config, a.installed, a.log)
    elif a.cmd == "float32":
        bench.run_float32(a.log, a.sizes, a.launches)
    elif a.cmd == "report":
        print(f"wrote {report.export(a.log, a.out)}")
    elif a.cmd == "verify":
        ok, message = records.verify(a.log)
        print(("OK: " if ok else "FAILED: ") + message + ("; schema versions " + ", ".join(f"v{v}: {n}" for v, n in records.versions(a.log).items()) if ok else ""))
        return 0 if ok else 1
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="aerocompute", description=__doc__)
    ap.add_argument("--log", default=str(LOG), help="append-only experiment log")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("detect", help="what hardware is really available")
    sub.add_parser("converge", help="Poisson: error against the exact solution on five grids")
    sub.add_parser("converge3d", help="3D variable-coefficient diffusion: error against the exact solution on three grids")
    w = sub.add_parser("workload", help="3D diffusion and published matrices at equal accuracy, against PETSc")
    w.add_argument("config", help="e.g. configs/workloads_quick.json")
    m = sub.add_parser("measure-dispatch", help="profile this machine, then test predictions and dispatch rules on held-out batches")
    m.add_argument("config", help="e.g. configs/dispatch_quick.json")
    pl = sub.add_parser("plan", help="place a batch on this machine's workers, using the newest runtime profile in --log")
    pl.add_argument("batch", help="e.g. configs/batch_example.json")
    pl.add_argument("--rule", choices=runtime.RULES, default="optimised")
    sub.add_parser("doctor", help="check the installation and say how to fix it")
    c = sub.add_parser("claims", help="recompute every published number from the logs")
    c.add_argument("--write", action="store_true", help="also rewrite the evidence table")
    sub.add_parser("cavity", help="Navier-Stokes cavity: grid refinement and published values")
    b = sub.add_parser("bench", help="time to equal accuracy, every solver and backend")
    b.add_argument("--sizes", type=int, nargs="+", default=[127, 255, 511, 1023, 2047], help="each must be 2^k - 1")
    b.add_argument("--repeats", type=int, default=15)
    sub.add_parser("kernel", help="raw stencil rate and cavity run time per backend")
    sub.add_parser("profile", help="where one multigrid cycle spends its time")
    li = sub.add_parser("live", help="execute real schedules on this machine's CPU cores and GPU")
    li.add_argument("--rounds", type=int, default=5)
    sub.add_parser("study", help="modelled scheduling experiments")
    s = sub.add_parser("schedule", help="one scenario file, every policy")
    s.add_argument("config")
    d = sub.add_parser("dispatch", help="fixed installed hardware: check the cap, then compare job scheduling with FIFO")
    d.add_argument("config")
    d.add_argument("--installed", nargs="+", default=[], metavar="NAME=COUNT", help="default: the optimiser's choice")
    f = sub.add_parser("float32", help="CPU float32 against GPU float32 at the same distance from the CPU float64 answer")
    f.add_argument("--sizes", type=int, nargs="+", default=[127, 255, 511, 1023, 2047], help="each must be 2^k - 1")
    f.add_argument("--launches", type=int, default=6, help="new processes per case")
    r = sub.add_parser("report", help="export Markdown, CSV and JSON")
    r.add_argument("--out", default=str(ROOT / "reports"))
    sub.add_parser("verify", help="check the log's hash chain")
    a = ap.parse_args(argv)

    if a.cmd in ("verify", "report") and not Path(a.log).exists():
        raise FileNotFoundError(f"no log at {a.log}")
    try:
        return run(a)
    except Exception as e:                       # kind "command": the report must not read it as a result
        if a.cmd in ("converge", "cavity", "bench", "kernel", "profile", "live", "study", "float32", "converge3d", "workload", "measure-dispatch"):
            records.append(a.log, "command", {k: v for k, v in vars(a).items() if k != "log"}, status="failed", error=f"{type(e).__name__}: {e}")
        raise


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, RuntimeError, OSError) as e:      # expected problems; anything else is a bug and keeps its traceback
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)
