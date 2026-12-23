"""Local dashboard:  .venv/bin/streamlit run app.py

Shows only what is in the selected log in results/, plus schedules modelled on the spot from configs/.
"""
import json
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from aerocompute import cavity, records, report, scheduler

ROOT = Path(__file__).resolve().parent
LOGS = {"Apple M1 (Mac)": ROOT / "results" / "experiments.jsonl", "NVIDIA GTX 960 (PC)": ROOT / "results" / "gtx960.jsonl"}
LOGS |= {f"Kaggle GPU, run {p.stem.removeprefix('kaggle-')}": p for p in sorted((ROOT / "results").glob("kaggle-*.jsonl"))}
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
# one colour per solver everywhere, so a series never changes colour between charts
SERIES = {"Multigrid, CPU": BLUE, "Conjugate gradient, CPU": ORANGE, "Direct sine transform, CPU": AQUA, "Multigrid, GPU": YELLOW}

st.set_page_config(page_title="AeroCompute 2028", layout="wide")


def show(chart, height=320):
    st.altair_chart(chart.properties(height=height).configure_axis(gridColor=GRID, labelColor=MUTED, titleColor=MUTED, domainColor="#c2c2c2",
                    labelFontSize=12, titleFontSize=12).configure_legend(labelColor=INK, titleColor=MUTED, orient="top", labelLimit=400)
                    .configure_view(stroke=None), width="stretch")


def last(kind):
    found = report.latest(LOG, kind)
    return found[-1] if found else None


def colour(names, title=None):
    return alt.Color("series:N", title=title, scale=alt.Scale(domain=list(names), range=[SERIES[n] for n in names]))


st.title("AeroCompute 2028")
st.caption("How should a fixed computing budget be spent when the answer must stay accurate? An independent research prototype on generic "
           "equations. Not affiliated with any team, not FIA-approved, not a compliance tool, and it contains no car geometry.")
machines = [m for m, path in LOGS.items() if path.exists()] or list(LOGS)[:1]
LOG = LOGS[st.radio("Results measured on", machines, horizontal=True)]
ok, message = records.verify(LOG)
if not ok:
    st.error(f"The experiment log failed its integrity check: {message}")
    st.stop()
if not records.read(LOG):
    st.info("No results yet. Run the commands in the README first.")
    st.stop()

rows = report.benchmark_rows(LOG)
head = report.headline(rows)
tabs = st.tabs(["CPU against GPU", "Accuracy", "Schedules run on this machine", "125 kW planner (modelled)", "Audit trail"])

with tabs[0]:
    st.subheader("Time to the same accuracy")
    st.write("Every solver must end within 5% of the best error its grid allows. Copying data to and from the GPU is included.")
    if head:
        big = head[-1]
        c1, c2, c3 = st.columns(3)
        if big.get("gpu_speedup"):
            lo, hi = big["gpu_speedup_ci"]
            c1.metric(f"GPU against best CPU multigrid, {big['n']}² grid", f"{big['gpu_speedup']:.2f}x", f"95% interval {lo:.2f} to {hi:.2f}", delta_color="off", delta_arrow="off")
            c2.metric(f"Direct CPU solver speed against the GPU, {big['n']}² grid", f"{big['gpu']['median_s'] / big['direct']['median_s']:.2f}x", f"{big['direct']['workers'] or 1} CPU thread(s), constant coefficients on a square only", delta_color="off", delta_arrow="off")
        with_cg = [h for h in head if h["cg"] and h["cpu64"]]
        if with_cg:
            h = with_cg[-1]
            c3.metric(f"Better algorithm on the same CPU, {h['n']}² grid", f"{h['cg']['median_s'] / h['cpu64']['median_s']:.0f}x", "multigrid against conjugate gradient, both float64", delta_color="off", delta_arrow="off")
        points = []
        for h in head:
            for name, r in (("Multigrid, CPU", h["cpu"]), ("Conjugate gradient, CPU", h["cg"]), ("Direct sine transform, CPU", h["direct"]), ("Multigrid, GPU", h["gpu"])):
                if r:
                    points.append({"n": h["n"], "series": name, "ms": r["median_s"] * 1e3, "low": (r["ci_low_s"] or r["min_s"]) * 1e3,
                                   "high": (r["ci_high_s"] or r["max_s"]) * 1e3, "variant": f"{r['method']} {r['dtype']} {r['backend']}"})
        base = alt.Chart(pd.DataFrame(points)).encode(
            x=alt.X("n:Q", scale=alt.Scale(type="log", base=2), title="Grid points per side", axis=alt.Axis(values=[h["n"] for h in head], grid=False)),
            color=colour(SERIES))
        y = alt.Y("ms:Q", scale=alt.Scale(type="log"), title="Median time, ms (log scale, lower is better)", axis=alt.Axis(tickCount=5))
        tip = ["series", "variant", "n", alt.Tooltip("ms:Q", format=",.2f"), alt.Tooltip("low:Q", format=",.2f"), alt.Tooltip("high:Q", format=",.2f")]
        show(base.mark_line(strokeWidth=2).encode(y=y) + base.mark_rule(strokeWidth=2).encode(y="low:Q", y2="high:Q")
             + base.mark_point(size=80, filled=True, opacity=1).encode(y=y, tooltip=tip), 380)
        st.caption("Bars on the points are 95% intervals for the median. The CPU multigrid line is the fastest CPU variant at each size.")
    failed = [r for r in rows if r["test"] == "matched" and r["status"] == "failed"]
    if failed:
        st.subheader("Solver runs that failed")
        st.dataframe(pd.DataFrame([{"grid": f"{r['n']}²", "solver": f"{r['method']} {r['dtype']}", "backend": r["backend"], "closest error, as a multiple of the grid's best": r["error_ratio"] and round(r["error_ratio"], 2),
                                    "target": 1.05, "reason": r["error"]} for r in failed]), hide_index=True, width="stretch")
        st.caption("Float32 on its own stops being accurate enough as the grid grows. Correcting it with a float64 residual fixes this on every device.")
    pairs = last("float32-match")
    if pairs and pairs["status"] == "ok":
        st.subheader("Float32 on both: CPU against GPU at the same error")
        by_case = {(r["n"], r["backend"]): r for r in pairs["result"]["rows"]}
        st.dataframe(pd.DataFrame([{"grid": f"{p['n']}²", "CPU backend": p["cpu"], "CPU, ms": round(cpu["warm"]["median_s"] * 1e3, 2), "GPU, ms": round(gpu["warm"]["median_s"] * 1e3, 2),
                                    "GPU speed-up": f"{p['warm_speedup']:.2f}x", "GPU speed-up, first solve": f"{p['first_speedup']:.2f}x", "GPU copies, ms": round(gpu["copy_s"] * 1e3, 2),
                                    "CPU error": f"{cpu['error']:.1e}", "GPU error": f"{gpu['error']:.1e}"}
                                   for p in pairs["result"]["pairs"] for cpu, gpu in [(by_case[p["n"], p["cpu"]], by_case[p["n"], p["gpu"]])]]), hide_index=True, width="stretch")
        st.caption(f"Errors are relative distances from the CPU float64 answer; every run ends within {pairs['params']['target']:g}. Copies to and from the GPU are included in its times.")
    with st.expander("All benchmark rows"):
        st.dataframe(pd.DataFrame(rows).drop(columns=["times_s"]), hide_index=True, width="stretch")

with tabs[1]:
    if not last("cavity") and not last("convergence"):
        st.info("No accuracy study in this machine's log. Run the cavity and converge commands with its --log.")
    st.subheader("Flow solver: lid-driven cavity against published values")
    flows = {r["params"]["re"]: r for r in report.latest(LOG, "cavity")}
    if flows:
        re = st.radio("Reynolds number", sorted(flows), horizontal=True)
        res = flows[re]["result"]
        left, right = st.columns(2)
        s = np.linspace(0, 1, len(res["u_centreline"]))
        with left:
            line = alt.Chart(pd.DataFrame({"y": s, "u": res["u_centreline"], "source": "This solver"})).mark_line(color=BLUE, strokeWidth=2).encode(
                x=alt.X("u:Q", title="Horizontal velocity on the vertical centreline"), y=alt.Y("y:Q", title="Height"), order="y:Q")
            dots = alt.Chart(pd.DataFrame({"y": cavity.GHIA_Y, "u": cavity.GHIA_U[re]})).mark_point(color=INK, size=60, strokeWidth=2).encode(
                x="u:Q", y="y:Q", tooltip=["y", "u"])
            show(line + dots, 380)
            st.caption("Line: this solver, finest grid. Circles: Ghia, Ghia and Shin (1982).")
        with right:
            psi = np.array(res["psi"])
            k = np.linspace(0, 1, psi.shape[0])
            step = k[1]
            cells = pd.DataFrame({"x": np.repeat(k, len(k)), "y": np.tile(k, len(k)), "psi": -psi.ravel()})
            cells["x2"], cells["y2"] = cells.x + step, cells.y + step
            show(alt.Chart(cells).mark_rect().encode(x=alt.X("x:Q", title="x", scale=alt.Scale(domain=[0, 1 + step], nice=False), axis=alt.Axis(grid=False)), x2="x2", y=alt.Y("y:Q", title="Height", scale=alt.Scale(domain=[0, 1 + step], nice=False), axis=alt.Axis(grid=False)), y2="y2",
                 color=alt.Color("psi:Q", title="Stream function (magnitude)", legend=alt.Legend(orient="right"), scale=alt.Scale(range=["#ffffff", "#84b9f3", "#0e3d7e"], interpolate="rgb")), tooltip=[alt.Tooltip("psi:Q", format=".4f")]), 380)
            st.caption("The lid at the top moves right and drives one main vortex.")
        gc, ref, table = res["grid_convergence"], res["spectral_reference"] or {}, []
        for key, label in (("u_min", "Lowest u"), ("v_max", "Highest v"), ("v_min", "Lowest v"), ("psi_min", "Vortex strength")):
            table.append({"quantity": label, **{f"{g['cells']} cells": round(g[key], 5) for g in res["grids"]}, "observed order": gc[key]["order"] and round(gc[key]["order"], 2),
                          "extrapolated": gc[key]["extrapolated"] and round(gc[key]["extrapolated"], 5), "spectral reference": ref.get(key)})
        st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch",
                     column_config={c: st.column_config.NumberColumn(format="%.5f") for c in [*(f"{g['cells']} cells" for g in res["grids"]), "extrapolated", "spectral reference"]})
    conv = last("convergence")
    if conv:
        st.subheader("Poisson solver: error and convergence")
        left, right = st.columns(2)
        grids = pd.DataFrame(conv["result"]["grids"])
        with left:
            grids["ideal"] = grids.l2_error.iloc[-1] * (grids.h / grids.h.iloc[-1]) ** 2
            x = alt.X("n:Q", scale=alt.Scale(type="log", base=2), title="Grid points per side", axis=alt.Axis(values=list(grids.n), grid=False))
            b = alt.Chart(grids).encode(x=x)
            err = alt.Y("l2_error:Q", scale=alt.Scale(type="log"), title="Error against the exact solution", axis=alt.Axis(format=".0e", tickCount=4))
            show(b.mark_line(color=MUTED, strokeDash=[4, 4]).encode(y=alt.Y("ideal:Q", scale=alt.Scale(type="log")))
                 + b.mark_point(color=BLUE, size=80, filled=True, opacity=1).encode(y=err, tooltip=["n", alt.Tooltip("l2_error:Q", format=".2e"), alt.Tooltip("order:Q", format=".3f")]))
            st.caption("Points: measured. Dashed line: ideal second-order behaviour.")
        with right:
            hist = pd.DataFrame([{"iteration": i + 1, "series": name, "residual": v} for name, h in conv["result"]["histories"].items() for i, v in enumerate(h)])
            names = ["multigrid, float64", "conjugate gradient, float64", "multigrid, float32 only"]
            show(alt.Chart(hist).mark_line(strokeWidth=2).encode(
                x=alt.X("iteration:Q", scale=alt.Scale(type="log"), title="Iteration + 1 (log scale)", axis=alt.Axis(grid=False)),
                y=alt.Y("residual:Q", scale=alt.Scale(type="log"), title="Relative residual", axis=alt.Axis(format=".0e")),
                color=alt.Color("series:N", title=None, scale=alt.Scale(domain=names, range=[BLUE, ORANGE, "#6a4ce2"])), tooltip=["series", "iteration", alt.Tooltip("residual:Q", format=".2e")]))
            st.caption(f"n = {conv['result']['history_n']}. Float32 alone levels off. An iteration costs different work in each method, so this is not a speed chart.")

with tabs[2]:
    live = last("live-schedule")
    if not live or live["status"] != "ok":
        st.info("No live schedule in the log. Run: python -m aerocompute live")
    else:
        res = live["result"]
        st.subheader("Plans against what really happened")
        plans = pd.DataFrame([{"plan": k, "predicted": p["predicted_s"], "measured": p["median_s"], "low": p["min_s"], "high": p["max_s"]} for k, p in res["policies"].items()])
        order = list(plans.plan)
        long = plans.melt(["plan", "low", "high"], ["predicted", "measured"], "kind", "seconds")
        b = alt.Chart(long).encode(y=alt.Y("plan:N", sort=order, title=None, axis=alt.Axis(labelLimit=320)))
        show(alt.Chart(plans).mark_rule(color="#c2c2c2", strokeWidth=2).encode(y=alt.Y("plan:N", sort=order), x="predicted:Q", x2="measured:Q")
             + b.mark_point(size=110, filled=True, opacity=1).encode(x=alt.X("seconds:Q", title="Seconds to finish the batch", scale=alt.Scale(zero=True)),
                 color=alt.Color("kind:N", title=None, scale=alt.Scale(domain=["predicted", "measured"], range=[ORANGE, BLUE])),
                 tooltip=["plan", "kind", alt.Tooltip("seconds:Q", format=".2f"), alt.Tooltip("low:Q", format=".2f", title="fastest run"), alt.Tooltip("high:Q", format=".2f", title="slowest run")]), 300)
        st.caption("Solo runtimes were measured one job at a time. Loaded runtimes were measured with every worker busy.")
        st.subheader("Why the solo plans were wrong")
        scale = pd.DataFrame([{"workers": i + 1, "grid": f"{n}²", "slowdown": x / t[0]} for n, t in sorted(res["job_time_by_active_cpu_workers_s"].items(), key=lambda x: int(x[0])) for i, x in enumerate(t)])
        grids_ = list(dict.fromkeys(scale.grid))
        show(alt.Chart(scale).mark_line(strokeWidth=2, point=alt.OverlayMarkDef(size=80, opacity=1)).encode(
            x=alt.X("workers:O", title="CPU workers running at once", axis=alt.Axis(labelAngle=0)), y=alt.Y("slowdown:Q", title="Time per job, relative to one worker", scale=alt.Scale(domainMin=1, zero=False)),
            color=alt.Color("grid:N", title="Grid", sort=grids_, scale=alt.Scale(domain=grids_, range=["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"][-len(grids_):])),
            tooltip=["grid", "workers", alt.Tooltip("slowdown:Q", format=".2f")]))
        st.caption("Small grids fit in cache and barely slow down. Large grids compete for the same memory.")

with tabs[3]:
    st.info("Modelled only. The devices, their ratings and the runtimes are invented. Rated TDP is a datasheet figure, not measured power or energy.")
    configs = [p for p in sorted((ROOT / "configs").glob("*.json")) if "devices" in json.loads(p.read_text())]     # scenario files only
    path = st.selectbox("Scenario", configs, index=len(configs) - 1, format_func=lambda p: json.loads(p.read_text())["title"])
    config = json.loads(path.read_text())
    config["cap_w"] = st.number_input("Rated TDP budget for installed hardware, W", min_value=1.0, value=float(config["cap_w"]), step=50.0)
    left, right = st.columns(2)
    left.write("Job queue")
    left.dataframe(pd.DataFrame([{"job": j["name"], "waiting": j["count"], "memory GB": j["mem_gb"], **{f"{d} s": t for d, t in j["runtime_s"].items()}} for j in config["jobs"]]), hide_index=True, width="stretch")
    right.write("Device catalogue")
    right.dataframe(pd.DataFrame(config["devices"]), hide_index=True, width="stretch")
    try:
        result = scheduler.compare(*scheduler.load(config))
    except (ValueError, RuntimeError) as e:
        st.error(str(e))
    else:
        good = {k: v for k, v in result["policies"].items() if v["feasible"]}
        st.write(f"No schedule within this budget can finish before **{result['lower_bound_s']:,.0f} s**.")
        st.dataframe(pd.DataFrame([{"policy": k, "finishes at, s": round(v["makespan_s"]), "above the bound": f"{v['gap_to_bound']:.1%}", "rated TDP used, kW": v["tdp_w"] / 1000, **v["counts"]}
                                   if v["feasible"] else {"policy": k, "above the bound": f"cannot run: {v['reason']}"} for k, v in result["policies"].items()]), hide_index=True, width="stretch")
        pick = st.selectbox("Show the allocation for", list(good), index=len(good) - 1)
        plan = pd.DataFrame(good[pick]["assignments"])
        if plan.slot.nunique() <= 24:
            plan["unit"] = plan.device + " #" + (plan.slot + 1).astype(str)
            show(alt.Chart(plan).mark_bar(stroke="#ffffff", strokeWidth=2, cornerRadius=3).encode(y=alt.Y("unit:N", title=None), x=alt.X("start_s:Q", title="Seconds"), x2="end_s",
                 color=alt.Color("job:N", title=None, scale=alt.Scale(range=[BLUE, ORANGE, AQUA, YELLOW])), tooltip=["job", "unit", "start_s", "end_s"]), 40 * plan.slot.nunique() + 60)
        else:
            use = plan.assign(busy=plan.end_s - plan.start_s).groupby("device").agg(jobs=("job", "size"), units=("slot", "nunique"), busy=("busy", "sum")).reset_index()
            use["share of time busy"] = (use.busy / (use.units * good[pick]["makespan_s"])).map("{:.0%}".format)
            st.dataframe(use.drop(columns="busy"), hide_index=True, width="stretch")
    sens = last("policy-sensitivity")
    if sens:
        st.subheader("When does an accelerator earn its watts?")
        cells = pd.DataFrame(sens["result"]["cells"])
        cells["locked"] = cells.cpu_locked_share.map("{:.0%}".format)
        h = alt.Chart(cells).encode(x=alt.X("speedup:O", title="Accelerator speed-up over one large CPU", axis=alt.Axis(labelAngle=0)), y=alt.Y("locked:O", title="Work that must stay on CPUs", sort=["0%", "10%", "25%", "50%"], axis=alt.Axis(labelOverlap=False)))
        show(h.mark_rect(stroke="#ffffff", strokeWidth=2).encode(color=alt.Color("gain_vs_cpu_only:Q", title="Gain over rate-optimised CPU-only fleet", scale=alt.Scale(type="log", range=["#efefef", "#84b9f3", "#0e3d7e"], interpolate="rgb")),
             tooltip=["speedup", "locked", alt.Tooltip("gain_vs_cpu_only:Q", format=".2f"), alt.Tooltip("accelerator_tdp_share:Q", format=".0%"), alt.Tooltip("gap_to_bound:Q", format=".1%")])
             + h.mark_text(fontSize=13).encode(text=alt.Text("gain_vs_cpu_only:Q", format=".2f"), color=alt.condition("datum.gain_vs_cpu_only > 2.4", alt.value("#ffffff"), alt.value(INK))), 330)
        st.caption(f"Invented 700 W accelerator against a 400 W CPU: it must be more than {sens['params']['break_even_speedup']:.2f}x faster to break even on rated TDP in this large fleet.")
    small = last("policy-exact")
    if small:
        st.subheader("Distance from the proven best plan, small random cases")
        st.dataframe(pd.DataFrame([{"policy": k, "median": f"{g['median']:.1%}", "90th percentile": f"{g['p90']:.1%}", "worst": f"{g['max']:.1%}", "could not cover all jobs": small["result"]["infeasible"][k]}
                                   for k, g in report.in_policy_order(small["result"]["gap_to_optimum"])]), hide_index=True, width="stretch")

with tabs[4]:
    everything = records.read(LOG)
    st.success(f"Log integrity check passed: {message}")
    st.write("Measured watts and joules: **unavailable**. No validated power instrument was used, and rated TDP is never converted into energy.")
    st.dataframe(pd.DataFrame([{"time (UTC)": r["time_utc"], "kind": r["kind"], "status": r["status"], "code commit": r["environment"].get("git_commit"),
                                "code modified": r["environment"].get("git_dirty"), "reason if failed": r["error"], "hash": r["record_hash"][:12]} for r in reversed(everything)]), hide_index=True, width="stretch")
    st.write("Machine used for the newest record")
    st.json(everything[-1]["environment"], expanded=False)
    a, b = st.columns(2)
    a.download_button("Download the report (Markdown)", report.markdown(LOG), "report.md")
    b.download_button("Download the full log (JSONL)", LOG.read_text(), LOG.name)
