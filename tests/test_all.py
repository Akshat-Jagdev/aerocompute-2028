import itertools
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from aerocompute import bench, records, report, scheduler, solver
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
    result = scheduler.compare([CPU, ACC], [SMALL, huge], 350)
    assert all(x["device"] == "c" for x in result["optimised"]["assignments"] if x["job"] == "h")


def test_schedule_is_valid():
    result = scheduler.compare([CPU, ACC], [SMALL], 600)["optimised"]
    assert len(result["assignments"]) == 6
    for slot in {x["slot"] for x in result["assignments"]}:
        mine = sorted((x for x in result["assignments"] if x["slot"] == slot), key=lambda x: x["start_s"])
        assert all(a["end_s"] <= b["start_s"] + 1e-12 for a, b in zip(mine, mine[1:]))
    assert result["lower_bound_s"] <= result["makespan_s"] + 1e-12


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


@pytest.mark.parametrize("cfg", sorted((ROOT / "configs").glob("*.json")), ids=lambda p: p.stem)
def test_shipped_scenarios(cfg):
    result = scheduler.compare(*scheduler.load(json.loads(cfg.read_text())))
    assert result["optimised"]["feasible"] and result["optimised"]["tdp_w"] <= result["cap_w"]
    if result["naive"]["feasible"]:
        assert result["optimised"]["makespan_s"] <= result["naive"]["makespan_s"]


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
    bench.run_suite(log, (8,), 5, 1, ("float32", "float64"))
    out = report.export(log, tmp_path / "out")
    assert (out / "benchmarks.csv").read_text().count("\n") >= 3
    if "mps" in solver.available_devices():
        assert any(r["status"] == "failed" for r in records.read(log))


def test_cli_smoke(tmp_path):
    def run(*args):
        return subprocess.run([sys.executable, "-m", "aerocompute", "--log", str(tmp_path / "l.jsonl"), *args],
                              cwd=ROOT, capture_output=True, text=True, timeout=300)

    assert run("detect").returncode == 0
    assert run("bench", "--sizes", "16", "--iterations", "5", "--repeats", "1", "--no-cg").returncode == 0
    assert run("schedule", "configs/demo_400w.json").returncode == 0
    assert run("report", "--out", str(tmp_path / "r")).returncode == 0
    assert run("verify").returncode == 0
    assert run("schedule", "tests/no_such_file.json").returncode != 0
