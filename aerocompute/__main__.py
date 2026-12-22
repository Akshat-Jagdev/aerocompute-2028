"""CLI: python -m aerocompute {detect,bench,converge,schedule,report,verify,demo}"""
import argparse
import json
import sys
from pathlib import Path

from . import bench, records, report, scheduler

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "results" / "experiments.jsonl"


def show_schedule(path, log):
    config = json.loads(Path(path).read_text())
    params = {"config": Path(path).name, "inputs": config}
    try:
        result = scheduler.compare(*scheduler.load(config))
    except (ValueError, RuntimeError, KeyError, TypeError) as e:
        records.append(log, "schedule", params, status="failed", error=f"{type(e).__name__}: {e}")
        raise SystemExit(f"schedule failed: {e}")
    records.append(log, "schedule", params, result)
    print(f"{config.get('title', path)}\ncap {result['cap_w']/1000:g} kW nominal TDP. {result['label']}.")
    for name in ("naive", "optimised"):
        r = result[name]
        used = {k: v for k, v in r["counts"].items() if v}
        tail = f"makespan {r['makespan_s']:.3f} s (lower bound {r['lower_bound_s']:.3f})" if r["feasible"] else r["reason"]
        print(f"  {name:9s} {r['tdp_w']/1000:8.3f} kW  {used}  {tail}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="aerocompute", description=__doc__)
    ap.add_argument("--log", default=str(LOG), help="append-only experiment log")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("detect", help="what hardware is really available")
    b = sub.add_parser("bench", help="measured Jacobi and CG benchmarks")
    b.add_argument("--sizes", type=int, nargs="+", default=[128, 256, 512, 1024])
    b.add_argument("--iterations", type=int, default=200)
    b.add_argument("--repeats", type=int, default=7)
    b.add_argument("--no-cg", action="store_true")
    sub.add_parser("converge", help="grid convergence against the exact solution")
    s = sub.add_parser("schedule", help="TDP-capped hardware selection and job placement")
    s.add_argument("config")
    r = sub.add_parser("report", help="export Markdown, CSV and JSON")
    r.add_argument("--out", default=str(ROOT / "reports"))
    sub.add_parser("verify", help="check the log's hash chain")
    sub.add_parser("demo", help="small end-to-end run (about a minute)")
    a = ap.parse_args(argv)

    if a.cmd == "detect":
        env = records.environment()
        print(json.dumps(env, indent=1))
        for d in ("mps", "cuda"):
            print(f"{d}: {'available' if d in env['devices_available'] else 'NOT available'}")
    elif a.cmd == "bench":
        bench.run_suite(a.log, a.sizes, a.iterations, a.repeats)
        if not a.no_cg:
            bench.run_cg(a.log, [n for n in a.sizes if n <= 512])
    elif a.cmd == "converge":
        for c in bench.convergence_study(a.log):
            print(f"n={c['n']:4d} its={c['iterations']:4d} L2={c['l2_error']:.3e} order={c['order'] and round(c['order'], 3)}")
    elif a.cmd == "schedule":
        show_schedule(a.config, a.log)
    elif a.cmd == "report":
        print(f"wrote {report.export(a.log, a.out)}")
    elif a.cmd == "verify":
        ok, message = records.verify(a.log)
        print(("OK: " if ok else "FAILED: ") + message)
        return 0 if ok else 1
    elif a.cmd == "demo":
        log = Path(a.log).with_name("demo.jsonl")
        bench.run_suite(log, (128, 512), 100, 3, ("float32",))
        bench.convergence_study(log, (16, 32, 64))
        for cfg in sorted((ROOT / "configs").glob("*.json")):
            show_schedule(cfg, log)
        print(f"wrote {report.export(log, ROOT / 'reports' / 'demo')}")
        print(records.verify(log)[1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
