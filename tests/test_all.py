import itertools
import json
import math
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from aerocompute import bench, cavity, records, report, scheduler, solver, study
from aerocompute.scheduler import Device, Infeasible, Job

ROOT = Path(__file__).resolve().parent.parent
GPUS = [f"torch-{d}" for d in solver.available_devices() if d != "cpu"]


def np64():
    return solver.Backend("numpy", "float64")


# ---- solver ----
def test_second_order_convergence():
    errors = []
    for n in (31, 63, 127):
        u0, b, exact = solver.problem(n)
        u, _, converged, _ = solver.cg(np64(), u0, b, tol=1e-12)
        assert converged
        errors.append(solver.l2_error(u, exact))
    orders = [math.log2(a / c) for a, c in zip(errors, errors[1:])]
    assert all(1.9 < o < 2.1 for o in orders), orders


def test_cg_matches_dense_direct_solve():
    n = 8
    u0, b, _ = solver.problem(n)
    A = np.zeros((n * n, n * n))
    for i, j in itertools.product(range(n), range(n)):
        A[i * n + j, i * n + j] = 4
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if 0 <= i + di < n and 0 <= j + dj < n:
                A[i * n + j, (i + di) * n + j + dj] = -1
    direct = np.linalg.solve(A, solver.residual(u0, b).ravel()).reshape(n, n)
    u, *_ = solver.cg(np64(), u0, b, tol=1e-13)
    np.testing.assert_allclose(u[1:-1, 1:-1], direct, atol=1e-10)


def test_jacobi_approaches_discrete_solution_and_keeps_boundary():
    u0, b, exact = solver.problem(15)
    u = solver.jacobi_sweeps(u0.copy(), u0.copy(), b, 2000)
    ref, *_ = solver.cg(np64(), u0, b, tol=1e-13)
    np.testing.assert_allclose(u, ref, atol=1e-10)
    np.testing.assert_array_equal(u[0], exact[0])
    # small residual does NOT mean small error against the true solution: discretisation error remains
    assert solver.true_relative_residual(u, b, u0) < 1e-10 < solver.l2_error(u, exact)


@pytest.mark.parametrize("name", ["torch-cpu"] + GPUS)
def test_backend_parity_float32(name):
    _, a = bench.jacobi_benchmark("numpy", 64, "float32", 50, 1, 0)
    _, c = bench.jacobi_benchmark(name, 64, "float32", 50, 1, 0)
    np.testing.assert_allclose(a, c, atol=2e-5)
    v0, f, _ = solver.problem(127)
    ref = solver.dst_direct(v0, f)
    w, _, ok, _ = solver.multigrid_refined(solver.Backend(name, "float32"), v0, f, tol=1e-10)
    assert ok
    np.testing.assert_allclose(w, ref, atol=1e-9)      # float64 answer from a float32 device
    u0, b, _ = solver.problem(64)
    x, _, ok1, _ = solver.cg(solver.Backend("numpy", "float32"), u0, b, tol=1e-4)
    y, _, ok2, _ = solver.cg(solver.Backend(name, "float32"), u0, b, tol=1e-4)
    assert ok1 and ok2
    np.testing.assert_allclose(x, y, atol=1e-3)


@pytest.mark.parametrize("bad", [2, 0, -5, 4.5, "8"])
def test_invalid_grid(bad):
    with pytest.raises(ValueError):
        solver.problem(bad)


def test_invalid_backend_settings():
    with pytest.raises(ValueError):
        solver.Backend("numpy", "float16")
    with pytest.raises(ValueError):
        solver.cg(np64(), *solver.problem(4)[:2], tol=0)
    with pytest.raises(ValueError):
        bench.jacobi_benchmark("numpy", 8, "float32", repeats=0)
    if "mps" in solver.available_devices():
        with pytest.raises(ValueError):
            solver.Backend("torch-mps", "float64")
    if "cuda" not in solver.available_devices():
        with pytest.raises(RuntimeError):
            solver.Backend("torch-cuda", "float32")


def test_non_convergence_is_reported():
    u0, b, _ = solver.problem(32)
    _, its, converged, _ = solver.cg(np64(), u0, b, tol=1e-12, max_iter=3)
    assert its == 3 and not converged


def test_direct_solvers_and_multigrid_agree():
    u0, b, _ = solver.problem(63)
    ref = solver.dst_direct(u0, b)
    assert solver.true_relative_residual(ref, b, u0) < 1e-12
    dense = solver.dense_direct(np64(), 63)(solver.residual(u0, b))
    np.testing.assert_allclose(dense, ref[1:-1, 1:-1], atol=1e-12)
    u, *_ = solver.multigrid(np64(), u0, b, tol=1e-12)
    np.testing.assert_allclose(u, ref, atol=1e-10)


def test_multigrid_rate_does_not_depend_on_grid():
    counts = []
    for n in (63, 127, 255, 511):
        u0, b, _ = solver.problem(n)
        _, its, ok, history = solver.multigrid(np64(), u0, b, tol=1e-8)
        assert ok and history[-1] / history[-2] < 0.25
        counts.append(its)
    assert max(counts) - min(counts) <= 2, counts


def test_float32_misses_the_accuracy_target_and_refinement_recovers_it():
    u0, b, exact = solver.problem(1023)
    floor = solver.l2_error(solver.dst_direct(u0, b), exact)
    be = solver.Backend("numpy", "float32")
    assert bench.calibrate("mg", be, u0, b, exact, floor)[0] is None and bench.cycles_for_target(be, u0, b, exact, floor) is None
    assert bench.calibrate("mg-refined", be, u0, b, exact, floor)[0] is not None


def test_fixed_cycles_reach_a_target_the_residual_test_misses():
    u0, b, exact = solver.problem(511)
    floor, be = solver.l2_error(solver.dst_direct(u0, b), exact), solver.Backend("numpy", "float32")
    assert bench.calibrate("mg", be, u0, b, exact, floor)[0] is None
    k = bench.cycles_for_target(be, u0, b, exact, floor)
    assert solver.l2_error(bench.run_solver("mg", be, u0, b, None, k)[0], exact) <= bench.ACCURACY * floor


def test_one_bad_timed_answer_is_not_hidden_by_a_good_last_one(monkeypatch):
    u0, b, _ = solver.problem(31)
    answers = iter([u0, u0, solver.dst_direct(u0, b)])
    monkeypatch.setattr(bench, "float32_solve", lambda *_: next(answers))
    assert bench.float32_launch("numpy", 31, 1, 2)["error"] == pytest.approx(1.0)


def test_multigrid_rejects_unusable_input():
    with pytest.raises(ValueError):
        solver.multigrid(np64(), *solver.problem(64)[:2])
    with pytest.raises(ValueError):
        solver.multigrid_refined(np64(), *solver.problem(63)[:2])


# ---- cavity flow ----
def test_cavity_matches_spectral_benchmark_after_extrapolation():
    rows = [cavity.extrema(cavity.solve(c, 100)) for c in (16, 32, 64)]
    for key, value in cavity.SPECTRAL_RE100.items():
        g = cavity.grid_convergence(*[row[key] for row in rows])
        assert 1.7 < g["order"] < 2.4, (key, g)
        assert g["extrapolated"] == pytest.approx(value, rel=0.01)


def test_cavity_close_to_ghia_and_physical():
    r = cavity.solve(64, 100)
    d = cavity.compare_with_ghia(r)
    assert r["converged"] and d["u_max_diff"] < 0.01 and d["v_max_diff"] < 0.01
    assert r["psi"].max() < 1e-3 and (r["psi"][0] == 0).all()       # one main vortex, no flow through walls


def test_cavity_reports_failure_and_rejects_bad_input():
    assert not cavity.solve(16, 100, max_time=1)["converged"]
    for bad in ((15, 100), (4, 100), (32, 0)):
        with pytest.raises(ValueError):
            cavity.solve(*bad)


def test_grid_convergence_on_known_sequence_and_non_monotone_data():
    g = cavity.grid_convergence(*[2 + 3 * h**2 for h in (0.4, 0.2, 0.1)])
    assert g["order"] == pytest.approx(2) and g["extrapolated"] == pytest.approx(2)
    assert cavity.grid_convergence(1.0, 2.0, 1.5)["order"] is None


# ---- statistics ----
def test_median_interval_covers_the_median():
    rng, hits = np.random.default_rng(0), 0
    for _ in range(1000):
        lo, hi = bench.median_ci(list(rng.lognormal(0, 1, 15)))
        hits += lo <= 1.0 <= hi
    assert hits >= 940
    assert bench.median_ci([1, 2, 3]) is None


# ---- scheduler ----
CPU = Device("c", "cpu", 100, 64, 3)
ACC = Device("a", "noncpu", 250, 16, 2)
SMALL = Job("s", 6, 8, {"c": 10, "a": 2})


def test_cap_is_never_exceeded_and_boundary_is_inclusive():
    for cap in (100, 249, 250, 350, 599, 600, 800):
        counts, _ = scheduler.optimise_inventory([CPU, ACC], [SMALL], cap)
        assert scheduler.weighted_tdp([CPU, ACC], counts) <= cap
    assert scheduler.optimise_inventory([CPU, ACC], [SMALL], 500)[0]["a"] == 2  # exactly at cap
    assert scheduler.optimise_inventory([CPU, ACC], [SMALL], 499.9)[0]["a"] == 1


def test_over_budget_inventory_fails_even_when_every_extra_device_is_idle():
    one_job = Job("one", 1, 8, {"c": 10})                    # only one CPU can ever be busy
    assert scheduler.check_inventory([CPU, ACC], {"c": 3, "a": 1}, 550) == 550      # exactly at the cap
    r = scheduler.schedule_installed([CPU, ACC], {"c": 3, "a": 1}, [one_job], 550)
    assert r["idle_devices"] == 3 and r["tdp_w"] == 550      # idle devices still use budget
    for counts in ({"c": 3, "a": 2}, {"c": 1, "a": 2}):      # the busy CPU alone is only 100 W
        with pytest.raises(scheduler.OverBudget, match="idle devices count"):
            scheduler.schedule_installed([CPU, ACC], counts, [one_job], 550)
    with pytest.raises(scheduler.OverBudget):                # 125 kW: 178 x 700 W + 1 x 401 W is 1 W too much
        scheduler.check_inventory([Device("g", "noncpu", 700, 96, 200), Device("p", "cpu", 401, 64, 1)], {"g": 178, "p": 1}, 125_000)
    for bad in ({"unlisted": 1}, {"c": 4}, {"c": -1}, {"c": 1.5}):
        with pytest.raises(ValueError):
            scheduler.check_inventory([CPU, ACC], bad, 1e6)


def test_invalid_weights_and_duplicate_jobs_cannot_bypass_the_cap():
    for y in (-1, math.nan, math.inf):
        for call in (lambda: scheduler.check_inventory([CPU, ACC], {"c": 1, "a": 1}, 125, y),
                     lambda: scheduler.optimise_inventory([CPU, ACC], [SMALL], 125, y), lambda: scheduler.greedy_inventory([CPU, ACC], [SMALL], 125, y)):
            with pytest.raises(ValueError, match="y must be"):
                call()
    with pytest.raises(ValueError):
        scheduler.check_inventory([CPU], {"c": 1}, math.inf)
    twins = [Job("x", 1, 1, {"c": 100}), Job("x", 1, 1, {"c": 1})]
    for call in (lambda: scheduler.schedule_installed([CPU], {"c": 1}, twins, 100), lambda: scheduler.exact([CPU], twins, 100),
                 lambda: scheduler.optimise_dispatch([CPU], {"c": 1}, twins), lambda: scheduler.compare([CPU], twins, 100)):
        with pytest.raises(ValueError, match="unique"):
            call()


def test_shared_queue_cannot_see_the_future():
    jobs = [{"device": "d"}] * 3                             # two devices: job 3 starts when the first of jobs 1 and 2 ends
    assert study.shared_queues(jobs, [1, 5, 2], {"d": 2, "unused": 0}) == 5
    assert study.shared_queues(jobs, [100, 5, 2], {"d": 2}) == 100


def test_fixed_inventory_schedule_is_valid_bounded_and_no_worse_than_fifo():
    import random
    rng = random.Random(11)
    for _ in range(8):
        devices, jobs, cap = study.random_instance(rng)
        counts = scheduler.select("optimised", devices, jobs, cap)
        r = scheduler.schedule_installed(devices, counts, jobs, cap)
        best = scheduler.exact([replace(d, available=counts[d.name]) for d in devices], jobs, cap)["makespan_s"]
        assert r["counts"] == counts and r["lower_bound_s"] <= best * (1 + 1e-6)
        assert best * (1 - 1e-6) <= r["optimised_s"] <= r["fifo"]["min_s"] * (1 + 1e-9)
        times = {j.name: j.runtime_s for j in jobs}
        slots = [d.name for d in devices for _ in range(counts[d.name])]
        assert sorted(a["job"] for a in r["assignments"]) == sorted(j.name for j in jobs for _ in range(j.count))
        for i, name in enumerate(slots):
            end = 0.0
            for a in sorted((a for a in r["assignments"] if a["slot"] == i), key=lambda a: a["start_s"]):
                assert a["device"] == name and a["start_s"] >= end - 1e-9
                assert a["end_s"] - a["start_s"] == pytest.approx(times[a["job"]][name])
                end = a["end_s"]


@pytest.mark.parametrize("scale", [1e-3, 1500, 1e6])
def test_plan_and_bound_do_not_depend_on_the_time_unit(scale):
    devices, jobs, cap, y = scheduler.load(json.loads((ROOT / "configs" / "demo_400w.json").read_text()))
    slow = [replace(j, runtime_s={d: t * scale for d, t in j.runtime_s.items()}) for j in jobs]
    assert scheduler.lower_bound(devices, slow, cap, y) == pytest.approx(scale * scheduler.lower_bound(devices, jobs, cap, y), rel=1e-6)


def test_y_factor_weights_non_cpu_only():
    counts = {"c": 1, "a": 1}
    assert scheduler.weighted_tdp([CPU, ACC], counts, y=2.0) == 600


def test_milp_matches_brute_force_single_job():
    devs = [Device("p", "cpu", 90, 64, 4), Device("q", "cpu", 130, 64, 4), Device("r", "noncpu", 310, 64, 3)]
    job = Job("j", 1, 1, {"p": 7.0, "q": 4.5, "r": 1.1})
    for cap in (200, 420, 700, 1000):
        best = max(sum(n / job.runtime_s[d.name] for n, d in zip(c, devs))
                   for c in itertools.product(*(range(d.available + 1) for d in devs))
                   if sum(n * d.tdp_w for n, d in zip(c, devs)) <= cap)
        assert scheduler.optimise_inventory(devs, [job], cap)[1] == pytest.approx(best, rel=1e-6)


def test_memory_constraint_forces_a_capable_device():
    huge = Job("h", 1, 32, {"c": 50, "a": 1})
    counts, _ = scheduler.optimise_inventory([CPU, ACC], [SMALL, huge], 350)
    assert counts["c"] >= 1
    result = scheduler.compare([CPU, ACC], [SMALL, huge], 350)["policies"]["optimised"]
    assert all(x["device"] == "c" for x in result["assignments"] if x["job"] == "h")


def test_every_policy_gives_a_valid_schedule_within_the_cap():
    out = scheduler.compare([CPU, ACC], [SMALL], 600)
    for result in out["policies"].values():
        assert result["feasible"] and result["tdp_w"] <= 600 and len(result["assignments"]) == 6
        for slot in {x["slot"] for x in result["assignments"]}:
            mine = sorted((x for x in result["assignments"] if x["slot"] == slot), key=lambda x: x["start_s"])
            assert all(a["end_s"] <= b["start_s"] + 1e-12 for a, b in zip(mine, mine[1:]))
        assert out["lower_bound_s"] <= result["makespan_s"] + 1e-9


def brute_force(devices, jobs, cap):
    """Every inventory within the cap and every assignment."""
    todo, best = [j for j in jobs for _ in range(j.count)], math.inf
    for c in itertools.product(*(range(d.available + 1) for d in devices)):
        if scheduler.weighted_tdp(devices, {d.name: k for d, k in zip(devices, c)}) > cap:
            continue
        slots = [d for d, k in zip(devices, c) for _ in range(k)]
        for assign in itertools.product(range(len(slots)), repeat=len(todo)):
            if all(scheduler.eligible(j, slots[s]) for j, s in zip(todo, assign)):
                load = [0.0] * len(slots)
                for j, s in zip(todo, assign):
                    load[s] += j.runtime_s[slots[s].name]
                best = min(best, max(load))
    return best


def test_exact_milp_matches_brute_force_and_bounds_every_policy():
    devices = [Device("c", "cpu", 100, 64, 2), Device("a", "noncpu", 250, 16, 1)]
    jobs = [Job("s", 3, 8, {"c": 10, "a": 3}), Job("m", 2, 8, {"c": 7, "a": 5}), Job("h", 1, 32, {"c": 6})]
    for cap in (100, 200, 350, 450):
        best = scheduler.exact(devices, jobs, cap)["makespan_s"]
        assert best == pytest.approx(brute_force(devices, jobs, cap))
        out = scheduler.compare(devices, jobs, cap)
        assert out["lower_bound_s"] <= best + 1e-6
        assert all(r["makespan_s"] >= best - 1e-6 for r in out["policies"].values() if r["feasible"])


def test_local_search_never_makes_a_plan_worse():
    import random
    rng = random.Random(5)
    for _ in range(10):
        p = scheduler.compare(*study.random_instance(rng))["policies"]
        assert p["optimised + local search"]["makespan_s"] <= p["optimised"]["makespan_s"] + 1e-9


def test_accelerator_is_chosen_only_above_the_tdp_ratio():
    for speed, wanted in ((1.5, False), (3.0, True)):       # 700 W against 400 W: break-even at 1.75x
        devices, jobs = study.fleet(speed, 0.0, 200)
        counts, _ = scheduler.optimise_inventory(devices, jobs, 125_000)
        assert (counts["hypo-acc"] > 0) == wanted


def test_infeasible_and_invalid_inputs():
    with pytest.raises(Infeasible):
        scheduler.optimise_inventory([CPU, ACC], [Job("x", 1, 999, {"c": 1})], 600)
    with pytest.raises(Infeasible):
        scheduler.optimise_inventory([CPU], [SMALL], 50)
    with pytest.raises(ValueError):
        scheduler.optimise_inventory([CPU], [SMALL], 0)
    for bad in (lambda: Device("d", "gpu", 1, 1, 1), lambda: Device("d", "cpu", -1, 1, 1),
                lambda: Device("d", "cpu", float("nan"), 1, 1), lambda: Job("j", 0, 1, {"c": 1}),
                lambda: Job("j", 1, 1, {}), lambda: Job("j", 1, 1, {"c": 0})):
        with pytest.raises(ValueError):
            bad()


@pytest.mark.parametrize("cfg", sorted(p for p in (ROOT / "configs").glob("*.json") if "devices" in json.loads(p.read_text())), ids=lambda p: p.stem)
def test_shipped_scenarios(cfg):
    result = scheduler.compare(*scheduler.load(json.loads(cfg.read_text())))
    best = result["policies"]["optimised"]
    assert best["feasible"] and best["tdp_w"] <= result["cap_w"] and best["gap_to_bound"] < 0.2


# ---- audit log ----
def test_log_detects_edit_delete_and_reorder(tmp_path):
    log = tmp_path / "l.jsonl"
    for i in range(3):
        records.append(log, "t", {"i": i}, {"v": i}, env={})
    assert records.verify(log)[0]
    lines = log.read_text().splitlines()
    for tampered in ([lines[0].replace('"v": 0', '"v": 9'), *lines[1:]], [lines[0], lines[2]], [lines[1], lines[0], lines[2]]):
        log.write_text("\n".join(tampered) + "\n")
        assert not records.verify(log)[0]
        with pytest.raises(RuntimeError):
            records.append(log, "t", {}, env={})


def test_log_cannot_see_truncated_tail_without_saved_head(tmp_path):
    log = tmp_path / "l.jsonl"
    records.append(log, "t", {}, env={})
    records.append(log, "t", {}, env={})
    saved = records.head(log)
    log.write_text(log.read_text().splitlines()[0] + "\n")
    assert records.verify(log)[0] and records.head(log) != saved  # documented limitation


def test_failures_are_recorded_and_exported(tmp_path):
    log = tmp_path / "l.jsonl"
    bench.run_matched(log, (31,), repeats=2)
    records.append(log, "benchmark", {"test": "matched", "method": "mg", "backend": "x", "n": 31, "dtype": "float32"},
                   status="failed", error="accuracy target not reached")
    out = report.export(log, tmp_path / "out")
    assert "FAILED: accuracy target not reached" in (out / "report.md").read_text()
    assert json.loads((out / "manifest.json").read_text())["failed_records"] == 1


def fake_run(log, backend, repeats, seconds):
    params = {"test": "matched", "method": "mg", "backend": backend, "n": 31, "dtype": "float32", "repeats": repeats}
    records.append(log, "benchmark", params, bench.stats([seconds] * repeats) | {"repeats": repeats}, env={})


def test_rerun_counts_as_newest(tmp_path):
    log = tmp_path / "l.jsonl"
    for i, v in ((1, "old"), (2, "other"), (1, "new")):
        records.append(log, "k", {"i": i}, v, env={})
    assert [r["result"] for r in report.latest(log, "k")] == ["other", "new"]


def test_headline_ignores_quick_trials(tmp_path):
    log = tmp_path / "l.jsonl"
    fake_run(log, "numpy", 15, 2.0)
    fake_run(log, "torch-mps", 15, 4.0)
    fake_run(log, "torch-mps", 3, 1.0)                       # a lucky short trial must not become the headline
    head = report.headline(report.benchmark_rows(log))[0]
    assert head["gpu"]["repeats"] == head["cpu"]["repeats"] == 15 and head["gpu_speedup"] == 0.5


def test_crashed_command_is_recorded_and_still_raises(tmp_path, monkeypatch):
    from aerocompute import __main__ as cli

    def boom(*_a, **_k):
        raise RuntimeError("out of memory")

    for command, target, name in (("live", cli.live, "run"), ("profile", bench, "run_profile"), ("kernel", bench, "run_kernel"), ("cavity", bench, "cavity_study")):
        log = tmp_path / f"{command}.jsonl"
        monkeypatch.setattr(target, name, boom)
        with pytest.raises(RuntimeError, match="out of memory"):
            cli.main(["--log", str(log), command])
        last = records.read(log)[-1]
        assert last["status"] == "failed" and last["params"]["cmd"] == command and "out of memory" in last["error"]
        report.export(log, tmp_path / command)


@pytest.mark.skipif(not GPUS, reason="no GPU")
def test_float32_comparison_meets_one_target_on_every_backend(tmp_path):
    log = tmp_path / "l.jsonl"
    bench.run_float32(log, (63,), launches=1, repeats=2)
    r = records.read(log)[-1]
    assert r["status"] == "ok" and {x["backend"] for x in r["result"]["rows"]} == set(bench.available_backends())
    assert all(0 < x["error"] <= bench.TARGET and x["copy_s"] > 0 for x in r["result"]["rows"])
    assert "Float32 on CPU against float32 on GPU" in (report.export(log, tmp_path / "o") / "report.md").read_text()


def test_cli_smoke(tmp_path):
    def run(*args):
        return subprocess.run([sys.executable, "-m", "aerocompute", "--log", str(tmp_path / "l.jsonl"), *args],
                              cwd=ROOT, capture_output=True, text=True, timeout=300)

    assert run("detect").returncode == 0
    assert run("bench", "--sizes", "31", "--repeats", "1").returncode == 0
    assert run("converge").returncode == 0
    assert run("schedule", "configs/demo_400w.json").returncode == 0
    assert run("dispatch", "configs/demo_400w.json", "--installed", "demo-cpu-a=2").returncode == 0
    refused = run("dispatch", "configs/demo_400w.json", "--installed", "demo-cpu-a=2", "demo-cpu-b=1")   # 425 W
    assert refused.returncode != 0 and "idle devices count" in refused.stderr
    assert run("report", "--out", str(tmp_path / "r")).returncode == 0
    assert run("verify").returncode == 0
    assert run("schedule", "tests/no_such_file.json").returncode != 0


def test_kaggle_import_adds_a_run_once_and_rejects_changed_files(tmp_path):
    import hashlib
    import zipfile
    sys.path.insert(0, str(ROOT / "scripts"))
    from import_kaggle import install
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    records.append(tmp_path / "l.jsonl", "benchmark", {"test": "kernel", "n": 3}, {"median_s": 1.0}, env={})
    files = {"experiments.jsonl": (tmp_path / "l.jsonl").read_bytes(), "checks.json": b'{"gate_open": true}',
             "metadata.json": json.dumps({"source": {"commit": commit}, "source_clean_after": True}).encode()}

    def pack(name, content, run_id="20261223T000000Z"):
        manifest = {"run_id": run_id, "quick_check_only": False, "commit": commit, "patches": [],
                    "files": {k: {"sha256": hashlib.sha256(v).hexdigest()} for k, v in files.items()}}
        with zipfile.ZipFile(tmp_path / name, "w") as z:
            for k, v in (content | {"manifest.json": json.dumps(manifest).encode()}).items():
                z.writestr(f"{run_id}/{k}", v)
        return tmp_path / name

    log, out, *_ = install(pack("good.zip", files), tmp_path)
    assert records.verify(log)[0] and (out / "metadata.json").exists()
    with pytest.raises(FileExistsError):
        install(tmp_path / "good.zip", tmp_path)
    for name, content, run_id in (("edited.zip", files | {"checks.json": b'{"gate_open": 1}'}, "20261223T000001Z"),
                                  ("extra.zip", files | {"../escape": b""}, "20261223T000002Z"), ("path.zip", files, "../../x")):
        with pytest.raises(ValueError):
            install(pack(name, content, run_id), tmp_path)
    assert len(list((tmp_path / "results").iterdir())) == 1


# ---- dashboard ----
def test_dashboard_shows_a_failed_run_without_an_error_ratio(monkeypatch):
    from streamlit.testing.v1 import AppTest
    oom = dict.fromkeys([*report.COLUMNS, "times_s"]) | {"test": "matched", "method": "mg-refined", "dtype": "float32", "backend": "torch-cuda",
                                                         "n": 2047, "status": "failed", "error": "CUDA out of memory"}
    real = report.benchmark_rows
    monkeypatch.setattr(report, "benchmark_rows", lambda log: [*real(log), oom])
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
    assert any("reason" in d.value and "CUDA out of memory" in list(d.value["reason"]) for d in app.dataframe)


def test_dashboard_renders_and_survives_an_impossible_budget():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception and not app.error and len(app.metric) == 3
    app.number_input[0].set_value(50.0).run()
    assert not app.exception and "no hardware selection" in app.error[0].value
