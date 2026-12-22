"""Turn the experiment log into Markdown, CSV and JSON."""
import csv
import json
from pathlib import Path

from . import records

COLUMNS = ["time_utc", "test", "backend", "dtype", "n", "status", "median_s", "min_s", "max_s", "stdev_s",
           "mlups", "iterations", "l2_error", "rel_residual", "max_abs_diff_vs_numpy", "error"]


def latest_benchmarks(log):
    """Newest record per (test, backend, dtype, n)."""
    latest = {}
    for r in records.read(log):
        if r["kind"] == "benchmark":
            p = r["params"]
            latest[(p["test"], p["n"], p["dtype"], p["backend"])] = r
    rows = []
    for key in sorted(latest):
        r = latest[key]
        res = r["result"] or {}
        row = {c: res.get(c, r["params"].get(c, "")) for c in COLUMNS}
        row.update(time_utc=r["time_utc"], status=r["status"], error=r["error"] or "",
                   rel_residual=res.get("rel_residual", res.get("rel_residual_true_f64", "")),
                   iterations=res.get("iterations", r["params"].get("iterations", "")))
        rows.append(row)
    return rows


def markdown_table(rows):
    def fmt(v):
        return f"{v:.3g}" if isinstance(v, float) else str(v)

    out = ["| test | n | dtype | backend | median ms | min-max ms | MLUPS | iterations | L2 error | diff vs NumPy |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["status"] != "ok":
            out.append(f"| {r['test']} | {r['n']} | {r['dtype']} | {r['backend']} | not run: {r['error']} | | | | | |")
            continue
        out.append("| " + " | ".join([
            r["test"], str(r["n"]), r["dtype"], r["backend"], f"{r['median_s']*1e3:.2f}",
            f"{r['min_s']*1e3:.2f}-{r['max_s']*1e3:.2f}", fmt(round(r["mlups"])) if r["mlups"] != "" else "",
            str(r["iterations"]), fmt(r["l2_error"]), fmt(r["max_abs_diff_vs_numpy"])]) + " |")
    return "\n".join(out)


def export(log, outdir):
    ok, message = records.verify(log)
    if not ok:
        raise RuntimeError(f"log failed verification: {message}")
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    rows = latest_benchmarks(log)
    with open(out / "benchmarks.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    everything = records.read(log)
    (out / "records.json").write_text(json.dumps(everything, indent=1))
    env = everything[-1]["environment"] if everything else {}
    conv = [r for r in everything if r["kind"] == "convergence"]
    text = ["# AeroCompute 2028: generated report", "", f"Log check: {message}.  Rules label: {records.RULES}.",
            "Independent demonstration on generic equations. Not an FIA tool, no compliance claim.", "",
            "## Machine", "```json", json.dumps(env, indent=1), "```", "", "## Measured benchmarks (latest run of each)",
            markdown_table(rows), ""]
    if conv:
        text += ["## Grid convergence (float64, CG to 1e-12)", "| n | iterations | L2 error | observed order |", "|---|---|---|---|"]
        text += [f"| {c['n']} | {c['iterations']} | {c['l2_error']:.3e} | {'' if c['order'] is None else round(c['order'], 3)} |"
                 for c in conv[-1]["result"]]
    (out / "report.md").write_text("\n".join(text) + "\n")
    return out
