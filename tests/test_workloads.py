import hashlib
import io
import math
import subprocess
import tarfile

import numpy as np
import pytest
import scipy.sparse as sp
from scipy.io import mmwrite
from scipy.sparse.linalg import spsolve

from aerocompute import elliptic, petsc, records, solver, workloads

BACKENDS = ["numpy"] + [f"torch-{d}" for d in solver.available_devices()]
GPU = [b for b in BACKENDS if b.endswith(("mps", "cuda"))]


@pytest.fixture(scope="module")
def cube():
    return elliptic.diffusion(15)


def system(A, b=None):
    A = sp.csr_matrix(A, dtype=np.float64)
    b = np.ones(A.shape[0]) if b is None else b
    return elliptic.System("small", A, b, np.zeros_like(b), 1.0)


def solve(s, tol=1e-12, method="pcg", dtype="float64", backend="numpy", **kw):
    return elliptic.Solver(method, backend, dtype, s).solve(tol, **kw)


def test_source_matches_finite_differences_of_the_flux():
    p, h, flux = np.random.default_rng(1).uniform(0.05, 0.95, (3, 40)), 1e-3, 0
    k, u = elliptic.coefficient, elliptic.solution
    for axis in range(3):
        d = np.zeros((3, 1))
        d[axis] = h
        flux += (k(*(p + d / 2)) * (u(*(p + d)) - u(*p)) - k(*(p - d / 2)) * (u(*p) - u(*(p - d)))) / h**2
    np.testing.assert_allclose(-flux, elliptic.source(*p), atol=2e-3)


def test_second_order_in_3d(tmp_path):
    rows = workloads.order_study(tmp_path / "l.jsonl", (15, 23, 31))      # below 15 the error is not yet in its h squared range
    assert all(r["converged"] and r["true_residual"] < 1e-10 for r in rows)
    assert all(1.9 < r["order"] < 2.1 for r in rows[1:]), [r["order"] for r in rows]
    assert records.verify(tmp_path / "l.jsonl")[0]


@pytest.mark.parametrize("name", BACKENDS)
def test_matrix_free_operator_equals_assembled_matrix(cube, name):
    dtype = "float32" if name == "torch-mps" else "float64"
    op = elliptic.Operator(solver.Backend(name, dtype), cube)
    v = np.random.default_rng(2).normal(size=cube.b.size)
    y = np.asarray(op.be.numpy(op.apply(op.be.array(v.reshape(op.shape))))).ravel()
    np.testing.assert_allclose(y, cube.A @ v, atol=2e-5 if dtype == "float32" else 1e-12)


def test_matrix_is_symmetric_positive_definite():
    A = elliptic.diffusion(5).A.toarray()
    np.testing.assert_array_equal(A, A.T)
    assert np.linalg.eigvalsh(A).min() > 0


@pytest.mark.parametrize("name", ["numpy", "torch-cpu"])
def test_pcg_matches_a_direct_solve_matrix_free_and_sparse(name):
    s = elliptic.diffusion(9)
    exact = spsolve(s.A.tocsc(), s.b)
    for faces in (s.faces, None):
        x, _, met = solve(elliptic.System(s.name, s.A, s.b, s.ref, s.scale, faces=faces), backend=name)
        assert met
        np.testing.assert_allclose(x, exact, atol=1e-10)


@pytest.mark.parametrize("name", ["numpy", "torch-cpu"] + GPU)
def test_refinement_reaches_float64_accuracy_and_float32_does_not(cube, name):
    exact = solve(cube)[0]
    distance = lambda x: np.linalg.norm(x - exact) / np.linalg.norm(exact)
    x, _, met = solve(cube, 1e-11, "pcg-refined", "float32", name)
    assert met and distance(x) < 1e-9 and cube.residual(x) < 1e-10
    x, _, _ = solve(cube, 1e-11, "pcg", "float32", name)
    assert distance(x) > 1e-8 and cube.residual(x) > 1e-9


def test_no_false_success(cube):
    op = elliptic.Operator(solver.Backend(), cube)
    b = cube.b.reshape(op.shape)
    assert elliptic.pcg(op, b, 1e-12, max_iter=3)[1:] == (3, None)
    assert solve(system([[1, 3], [3, 1]], np.array([1.0, -1.0])))[2] is None           # indefinite
    x, _, met = solve(cube, accept=lambda x: False)                                     # never accurate enough
    assert met is None
    for bad in (0, 1, -1, math.nan):
        with pytest.raises(ValueError):
            elliptic.pcg(op, b, bad)


@pytest.mark.parametrize("method,dtype", [("pcg", "float64"), ("pcg-refined", "float32")])
def test_zero_right_hand_side(method, dtype):
    x, its, met = solve(system(np.eye(4), np.zeros(4)), 1e-8, method, dtype)
    assert its == 0 and met == 1e-8 and not x.any()


def test_accept_returns_the_loosest_accurate_tolerance(cube):
    cube.limit = 1.05 * cube.error(solve(cube)[0])
    x, _, tol = solve(cube, accept=lambda x: cube.error(x) <= cube.limit)
    assert cube.error(x) <= cube.limit and cube.error(solve(cube, tol)[0]) <= cube.limit
    assert cube.error(solve(cube, 10 * tol)[0]) > cube.limit


def archive(tmp_path, A, b, sha=None):
    path = tmp_path / "m.tar.gz"
    with tarfile.open(path, "w:gz") as t:
        for name, value in (("m", sp.coo_matrix(A)), ("m_b", b)):
            if value is not None:
                buffer = io.BytesIO()
                mmwrite(buffer, value)
                info = tarfile.TarInfo(f"m/{name}.mtx")
                info.size = buffer.tell()
                buffer.seek(0)
                t.addfile(info, buffer)
    return {"name": "m", "url": path.as_uri(), "sha256": sha or hashlib.sha256(path.read_bytes()).hexdigest()}


def test_published_matrix_is_checked_before_use(tmp_path):
    A, b = np.array([[2.0, -1, 0], [-1, 2, -1], [0, -1, 2]]), np.ones((3, 1))
    s = elliptic.matrix(archive(tmp_path, A, b), tmp_path / "ok")
    np.testing.assert_array_equal(s.A.toarray(), A)
    np.testing.assert_allclose(solve(s)[0], np.linalg.solve(A, b).ravel())
    with pytest.raises(ValueError, match="SHA-256"):
        elliptic.matrix(archive(tmp_path, A, b, "0" * 64), tmp_path / "sha")
    with pytest.raises(ValueError, match="not symmetric"):
        elliptic.matrix(archive(tmp_path, np.triu(A), b), tmp_path / "sym")
    with pytest.raises((ValueError, KeyError), match="m_b"):
        elliptic.matrix(archive(tmp_path, A, None), tmp_path / "rhs")


def test_save_and_load_round_trip(cube, tmp_path):
    cube.limit = 0.5
    s = elliptic.load(elliptic.save(cube, tmp_path))
    assert (s.name, s.scale, s.limit) == (cube.name, cube.scale, 0.5) and abs(s.A - cube.A).max() == 0
    for a, c in zip((s.b, s.ref, *s.faces), (cube.b, cube.ref, *cube.faces)):
        np.testing.assert_array_equal(a, c)


@pytest.mark.skipif(petsc.home() is None, reason="PETSc environment not installed")
def test_petsc_agrees(tmp_path):
    s = elliptic.diffusion(15)
    _, ref = workloads.reference(s, tmp_path, "numpy")      # raises when they differ by more than 1e-8
    assert ref["petsc_distance"] < 1e-9 and ref["true_residual"] < 1e-11


def test_workload_run_records_only_accurate_results_as_ok(tmp_path):
    log = tmp_path / "l.jsonl"
    workloads.run_system(log, elliptic.diffusion(15), 6, [1] if petsc.home() else [], 60, 1, {})
    assert records.verify(log)[0]
    ok = [r for r in records.read(log) if r["kind"] == "workload" and r["status"] == "ok"]
    assert {"numpy", "torch-cpu"} | ({"petsc-1"} if petsc.home() else set()) <= {r["params"]["backend"] for r in ok}
    assert all(r["result"]["converged"] and r["result"]["true_residual"] < 0.1 for r in ok)
    for r in ok:
        assert 0 < r["result"]["error_over_limit"] <= 1 and len(r["result"]["total"]["times_s"]) == 6
    (row,) = workloads.comparison(log)
    assert row["unknowns"] == 15**3
    for phase in ("total", "solve"):
        assert row[phase]["cpu"] and bool(row[phase]["gpu"]) == bool(GPU)
        if GPU:
            assert row[phase]["ci"][0] <= row[phase]["ratio"] <= row[phase]["ci"][1]


def test_inaccurate_answer_is_recorded_as_failed(tmp_path, monkeypatch):
    real = workloads.Case.run
    monkeypatch.setattr(workloads, "cases", lambda ranks: [("pcg", "numpy", "float64")])
    monkeypatch.setattr(workloads.Case, "run", lambda self, tol: (*real(self, tol)[:3], 2 * self.system.limit, 0.0, True))
    workloads.run_system(tmp_path / "l.jsonl", elliptic.diffusion(7), 2, [], 60, 1, {})
    assert records.read(tmp_path / "l.jsonl")[-1]["status"] == "failed" and not workloads.comparison(tmp_path / "l.jsonl")


@pytest.mark.parametrize("size", [1e-25, 1e25])
def test_pcg_is_not_fooled_by_the_size_of_the_numbers(size):
    s = elliptic.diffusion(7)
    s.b, s.ref = s.b * size, s.ref * size
    x, its, met = elliptic.Solver("pcg", "numpy", "float32", s).solve(1e-4)
    assert met == 1e-4 and its > 1 and s.residual(x) < 1e-3
    s.b[0] = np.nan
    with pytest.raises(ValueError, match="not finite"):
        elliptic.Solver("pcg", "numpy", "float64", s).solve(1e-4)


@pytest.mark.parametrize("failure", ["device lost", "timed out", "non-finite"])
def test_one_broken_case_is_recorded_and_does_not_lose_the_others(tmp_path, monkeypatch, failure):
    real = workloads.Case.run

    def run(self, tol):
        if self.dtype == "float32":
            if failure == "non-finite":
                return (*real(self, tol)[:4], math.nan, True)
            if failure == "timed out":
                raise subprocess.TimeoutExpired("worker", 1)
            raise RuntimeError("device lost")
        return real(self, tol)

    monkeypatch.setattr(workloads.Case, "run", run)
    monkeypatch.setattr(workloads, "cases", lambda ranks: [("pcg", "numpy", "float64"), ("pcg", "numpy", "float32")])
    workloads.run_system(tmp_path / "l.jsonl", elliptic.diffusion(7), 2, [], 60, 1, {})
    found = {r["params"]["dtype"]: r for r in records.read(tmp_path / "l.jsonl") if r["kind"] == "workload"}
    assert found["float64"]["status"] == "ok" and found["float32"]["status"] == "failed" and failure in found["float32"]["error"]


def test_failure_reports_the_best_checkpoint_not_the_last(tmp_path, monkeypatch):
    s, errors = elliptic.diffusion(7), iter([9.0, 3.0, 5.0])
    monkeypatch.setattr(elliptic.System, "error", lambda self, x: next(errors, 7.0))
    s.limit = 1.0
    assert workloads.Case(("pcg", "numpy", "float64"), s, tmp_path).calibrate() == (None, 3.0)


def test_log_without_a_final_newline_survives_an_append(tmp_path):
    log = tmp_path / "l.jsonl"
    assert not records.verify(log)[0]
    records.append(log, "x", {}, env={})
    log.write_text(log.read_text().rstrip("\n"))
    records.append(log, "x", {}, env={})
    assert records.verify(log)[0] and len(records.read(log)) == 2


@pytest.mark.parametrize("magnitude", [1e-200, 1e-50, 1e50, 1e200])
@pytest.mark.parametrize("method", ["pcg", "pcg-refined"])
def test_scale_before_conversion_and_check_in_original_units(magnitude, method):
    s = system(np.eye(2), magnitude * np.array([1., 2.]))
    x, iterations, met = solve(s, method=method, dtype="float32", accept=lambda y: s.residual(y) < 1e-6)
    assert met and iterations == 1
    assert s.residual(x) < 1e-6
    assert s.residual(np.zeros(2)) == pytest.approx(1)
