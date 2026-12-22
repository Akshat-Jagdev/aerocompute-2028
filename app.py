"""Engineer dashboard:  .venv/bin/streamlit run app.py"""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from aerocompute import records, report, scheduler

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "results" / "experiments.jsonl"

st.set_page_config(page_title="AeroCompute 2028", layout="wide")
st.title("AeroCompute 2028")
st.caption("Independent computing-methodology demo on generic equations. Not FIA-approved, not a compliance tool, "
           "not affiliated with any team. No car geometry or aerodynamic results.")

ok, message = records.verify(LOG)
(st.success if ok else st.error)(f"Experiment log: {message}")
if not ok:
    st.stop()
rows = report.latest_benchmarks(LOG)
tab_bench, tab_quality, tab_budget = st.tabs(["Benchmarks (measured)", "Numerical quality (measured)", "TDP budget (modeled)"])

with tab_bench:
    good = pd.DataFrame([r for r in rows if r["status"] == "ok"])
    if good.empty:
        st.info("No results yet: run  python -m aerocompute bench")
    else:
        c1, c2 = st.columns(2)
        test = c1.selectbox("Test", sorted(good.test.unique()), format_func={"cg": "Conjugate gradient to tolerance",
                            "jacobi": "Jacobi, fixed sweeps"}.get)
        dtype = c2.selectbox("Precision", sorted(good.dtype.unique()))
        view = good[(good.test == test) & (good.dtype == dtype)].astype({"median_s": float, "n": int})
        view = view.assign(median_ms=view.median_s * 1000)
        st.subheader("Median time, ms (lower is better)")
        st.bar_chart(view, x="n", y="median_ms", color="backend", stack=False, x_label="grid points per side", y_label="ms")
        st.dataframe(view[["n", "backend", "median_ms", "min_s", "max_s", "stdev_s", "iterations", "time_utc"]],
                     hide_index=True, width="stretch")
        skipped = [r for r in rows if r["status"] != "ok" and r["dtype"] == dtype]
        if skipped:
            st.warning("Not run: " + "; ".join(sorted({f"{r['backend']}: {r['error']}" for r in skipped})))

with tab_quality:
    conv = [r for r in records.read(LOG) if r["kind"] == "convergence"]
    if not conv:
        st.info("Run  python -m aerocompute converge")
    else:
        data = pd.DataFrame(conv[-1]["result"])
        st.subheader("Error against the exact solution (observed order should be near 2)")
        st.dataframe(data[["n", "h", "iterations", "l2_error", "order"]], hide_index=True, width="stretch",
                     column_config={"l2_error": st.column_config.NumberColumn(format="%.3e")})
        st.line_chart(data, x="n", y="l2_error", x_label="grid points per side", y_label="RMS error")
    q = [r for r in rows if r["status"] == "ok"]
    if q:
        st.subheader("Residual, error and backend agreement")
        st.dataframe(pd.DataFrame(q)[["test", "n", "dtype", "backend", "l2_error", "rel_residual", "max_abs_diff_vs_numpy"]],
                     hide_index=True, width="stretch")

with tab_budget:
    configs = sorted((ROOT / "configs").glob("*.json"))
    path = st.selectbox("Scenario", configs, format_func=lambda p: json.loads(p.read_text())["title"])
    config = json.loads(path.read_text())
    cap = st.number_input("Nominal TDP cap (W), installed hardware", min_value=1.0, value=float(config["cap_w"]), step=50.0)
    config["cap_w"] = cap
    try:
        result = scheduler.compare(*scheduler.load(config))
    except (ValueError, RuntimeError) as e:
        st.error(str(e))
    else:
        st.info(result["label"] + ". TDP is a datasheet figure, not measured power.")
        cols = st.columns(2)
        for col, name in zip(cols, ("naive", "optimised")):
            r = result[name]
            col.subheader("Naive (list order)" if name == "naive" else "Optimised (MILP + longest-first)")
            col.metric("Nominal TDP used", f"{r['tdp_w']/1000:.3f} kW", f"cap {cap/1000:g} kW", delta_color="off")
            if r["feasible"]:
                col.metric("Modeled batch time", f"{r['makespan_s']:,.0f} s", f"lower bound {r['lower_bound_s']:,.0f} s", delta_color="off")
            else:
                col.error(r["reason"])
            col.dataframe(pd.DataFrame([{"device": k, "nominated": v} for k, v in r["counts"].items()]), hide_index=True)
        st.download_button("Download this scenario (JSON)", json.dumps({"inputs": config, "result": result}, indent=1),
                           f"scenario_{path.stem}.json")

st.divider()
if rows:
    st.download_button("Download report (Markdown)", "# AeroCompute 2028\n\n" + report.markdown_table(rows), "report.md")
    st.download_button("Download full log (JSONL)", LOG.read_text(), "experiments.jsonl")
