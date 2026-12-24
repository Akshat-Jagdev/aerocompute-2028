"""Symmetric elliptic systems without a rectangle-and-constant-coefficient shortcut, and one Krylov solver for them.

Workload 1: -div(k grad u) = f on the unit cube, k smooth and variable (contrast e^3, about 20), Dirichlet data, 7-point
finite volumes, manufactured solution. A sine transform cannot solve it directly.
Workload 2: a published unstructured finite-element matrix (configs/thermal*.json) with its own right-hand side.

Both use conjugate gradient with a diagonal (Jacobi) preconditioner. It is simple, runs unchanged on every backend and assumes nothing
about the mesh, but its iteration count grows with the grid. solver.Multigrid is not reused: it assumes constant coefficients in 2D.
"""
import hashlib
import math
import tarfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import scipy.sparse as sp

from . import solver


@dataclass
class System:
    """A x = b with the yardstick for 'accurate enough': norm(x - ref) / scale <= limit."""
    name: str
    A: sp.csr_matrix        # float64, used by PETSc and by every independent check
    b: np.ndarray
    ref: np.ndarray
    scale: float
    limit: float = math.nan
    faces: tuple = None     # matrix-free coefficients (kx, ky, kz) on a cube

    def error(self, x):
        return float(np.linalg.norm(np.asarray(x, dtype=np.float64).ravel() - self.ref) / self.scale)

    def residual(self, x):
        """True relative residual from the assembled matrix, in float64: independent of the solver's own operator."""
        residual = self.b - self.A @ np.asarray(x, dtype=np.float64).ravel()
        peak = float(np.max(np.abs(self.b)))
        if peak == 0:
            return 0.0 if not np.any(residual) else math.inf
        return float(np.linalg.norm(residual / peak) / np.linalg.norm(self.b / peak))


def coefficient(x, y, z):
    return np.exp(1.5 * np.sin(2 * np.pi * x) * np.sin(2 * np.pi * y) * np.sin(2 * np.pi * z))


def solution(x, y, z):
    return np.sin(np.pi * x) * np.sin(2 * np.pi * y) * np.sin(np.pi * z) + x * y * z


def source(x, y, z):
    """f = -k (grad g . grad u + lap u) with k = exp(g). Derived by hand; the tests check it by finite differences."""
    s, c, p = np.sin, np.cos, np.pi
    gx = 3 * p * c(2 * p * x) * s(2 * p * y) * s(2 * p * z)
    gy = 3 * p * s(2 * p * x) * c(2 * p * y) * s(2 * p * z)
    gz = 3 * p * s(2 * p * x) * s(2 * p * y) * c(2 * p * z)
    ux = p * c(p * x) * s(2 * p * y) * s(p * z) + y * z
    uy = 2 * p * s(p * x) * c(2 * p * y) * s(p * z) + x * z
    uz = p * s(p * x) * s(2 * p * y) * c(p * z) + x * y
    lap = -6 * p**2 * s(p * x) * s(2 * p * y) * s(p * z)
    return -coefficient(x, y, z) * (gx * ux + gy * uy + gz * uz + lap)


def diffusion(n):
    """n^3 interior unknowns. Equations are scaled by h^2."""
    if not isinstance(n, int) or n < 3:
        raise ValueError("n must be an integer >= 3")
    h = 1 / (n + 1)
    x, face = h * np.arange(1, n + 1), h * (np.arange(n + 1) + 0.5)
    grid = lambda *a: np.meshgrid(*a, indexing="ij", sparse=True)
    kx, ky, kz = (coefficient(*grid(*(face if i == axis else x for i in range(3)))) for axis in range(3))
    X, Y, Z = grid(x, x, x)
    b = h * h * source(X, Y, Z)
    for axis, k in enumerate((kx, ky, kz)):      # known boundary values move to the right-hand side
        for side, wall in ((0, 0.0), (-1, 1.0)):
            at = [slice(None)] * 3
            at[axis] = side
            points = [x, x, x]
            points[axis] = np.array([wall])
            b[tuple(at)] += k[tuple(at)] * np.squeeze(solution(*grid(*points)), axis)
    diag = kx[:-1] + kx[1:] + ky[:, :-1] + ky[:, 1:] + kz[:, :, :-1] + kz[:, :, 1:]
    lower = []
    for axis, k in enumerate((kx, ky, kz)):      # coupling to the next node, zero across the edge of the cube
        c = np.zeros((n, n, n))
        at = [slice(None)] * 3
        at[axis] = slice(0, n - 1)
        inner = [slice(None)] * 3
        inner[axis] = slice(1, n)
        c[tuple(at)] = -k[tuple(inner)]
        lower.append(c.ravel()[:n**3 - n**(2 - axis)])
    offsets = [n * n, n, 1]
    A = sp.diags([diag.ravel(), *lower, *lower], [0, *offsets, *(-o for o in offsets)], format="csr")
    A.eliminate_zeros()
    exact = np.broadcast_to(solution(X, Y, Z), (n, n, n)).ravel().copy()
    return System(f"diffusion3d-{n}", A, b.ravel(), exact, math.sqrt(n**3), faces=(kx, ky, kz))


def matrix(spec, cache):
    """A published matrix, downloaded once and accepted only with the SHA-256 written in the config."""
    from scipy.io import mmread
    archive = Path(cache) / Path(spec["url"]).name
    if not archive.exists():
        archive.parent.mkdir(parents=True, exist_ok=True)
        partial = archive.with_suffix(".part")
        urllib.request.urlretrieve(spec["url"], partial)
        partial.replace(archive)
    found = hashlib.sha256(archive.read_bytes()).hexdigest()
    if found != spec["sha256"]:
        raise ValueError(f"{archive} has SHA-256 {found}, expected {spec['sha256']}. Delete it to download again; do not use it.")
    name = spec["name"]
    try:
        with tarfile.open(archive) as t:         # read members in memory: nothing is unpacked to disk
            A = sp.csr_matrix(mmread(t.extractfile(f"{name}/{name}.mtx")), dtype=np.float64)
            b = np.asarray(mmread(t.extractfile(f"{name}/{name}_b.mtx")), dtype=np.float64).ravel()
    except KeyError as e:
        raise ValueError(f"{archive} does not hold a matrix and a right-hand side: {e}") from e
    A.sort_indices()
    if A.shape[0] != A.shape[1] or b.size != A.shape[0] or abs(A - A.T).max() > 1e-12 * abs(A).max() or A.diagonal().min() <= 0:
        raise ValueError(f"{name} is not symmetric with a positive diagonal and a matching right-hand side")
    return System(name, A, b, np.zeros_like(b), 1.0)


PARTS = ("indptr", "indices", "data", "b", "ref", "scale", "limit")


def save(system, folder):
    """Plain arrays on disk, so that a solver in another process or another Python reads exactly the same system."""
    folder = Path(folder) / system.name
    folder.mkdir(parents=True, exist_ok=True)
    A = system.A
    for name, value in zip(PARTS, (A.indptr, A.indices, A.data, system.b, system.ref, np.float64(system.scale), np.float64(system.limit))):
        np.save(folder / f"{name}.npy", value)
    for axis, k in enumerate(system.faces or ()):
        np.save(folder / f"face{axis}.npy", k)
    return folder


def load(folder):
    folder = Path(folder)
    indptr, indices, data, b, ref, scale, limit = (np.load(folder / f"{name}.npy") for name in PARTS)
    faces = tuple(np.load(folder / f"face{i}.npy") for i in range(3)) if (folder / "face0.npy").exists() else None
    return System(folder.name, sp.csr_matrix((data, indices, indptr), shape=(b.size, b.size)), b, ref, float(scale), float(limit), faces)


class Operator:
    """y = A x on one backend: matrix-free on a cube, compressed sparse rows otherwise."""

    def __init__(self, be, system):
        self.be, self.shape = be, system.b.shape
        diag = system.A.diagonal()
        if system.faces:
            n = system.faces[0].shape[1]
            self.shape = (n, n, n)
            self.couplings = [be.array(k[tuple(slice(1, n) if i == axis else slice(None) for i in range(3))]) for axis, k in enumerate(system.faces)]
            self.apply = self._stencil
        elif be.torch is None:
            self.matrix = system.A.astype(be.dtype)
            self.apply = self.matrix.__matmul__
        elif be.device == "mps":
            raise ValueError("PyTorch has no sparse matrices on Apple MPS")
        else:
            t, A = be.torch, system.A
            self.matrix = t.sparse_csr_tensor(t.from_numpy(A.indptr), t.from_numpy(A.indices), t.from_numpy(A.data.astype(be.dtype)),
                                              size=A.shape, check_invariants=True).to(be.device)
            self.apply = self.matrix.__matmul__
        self.diag = be.array(diag.reshape(self.shape))
        self.inverse_diag = 1 / self.diag

    def _stencil(self, v):
        kx, ky, kz = self.couplings
        y = self.diag * v
        y[1:] -= kx * v[:-1]
        y[:-1] -= kx * v[1:]
        y[:, 1:] -= ky * v[:, :-1]
        y[:, :-1] -= ky * v[:, 1:]
        y[:, :, 1:] -= kz * v[:, :, :-1]
        y[:, :, :-1] -= kz * v[:, :, 1:]
        return y


def pcg(op, b, tol, max_iter=20_000, accept=None):
    """Jacobi-preconditioned conjugate gradient from zero. `b` lives on op's backend.

    Returns (x, iterations, tolerance met or None). With `accept`, x is offered to it each time the residual falls through a power of
    ten, and the first accepted one ends the run: one run then finds the loosest tolerance that is accurate enough.
    """
    if not 0 < tol < 1 or max_iter < 1:
        raise ValueError("tol must be in (0, 1) and max_iter >= 1")
    be = op.be
    peak = float(abs(b).max())
    if not math.isfinite(peak):
        raise ValueError("the right-hand side is not finite")
    if peak and not 1e-10 < peak < 1e10:         # its squares would leave the float32 range: solve a scaled copy
        x, k, met = pcg(op, b / peak, tol, max_iter, accept and (lambda y: accept(y * peak)))
        return x * peak, k, met
    x, r = 0 * b, be.clone(b)
    z = op.inverse_diag * r
    p, rz, norm0, step = be.clone(z), be.dot(r, z), math.sqrt(be.dot(b, b)), 0
    if norm0 == 0:
        return x, 0, tol
    for k in range(1, max_iter + 1):
        ap = op.apply(p)
        curvature = be.dot(p, ap)
        if not curvature > 0:                    # breakdown: float32 exhausted, or the matrix is not positive definite
            return x, k, None
        alpha = rz / curvature
        x += alpha * p
        r -= alpha * ap
        relative = math.sqrt(be.dot(r, r)) / norm0
        if accept:
            while relative < 10.0**-(step + 1):
                step += 1
                if accept(x):
                    return x, k, 10.0**-step
        if relative < tol:
            return x, k, None if accept else tol
        z = op.inverse_diag * r
        rz, old = be.dot(r, z), rz
        p *= rz / old
        p += z
    return x, max_iter, None


INNER = 1e-4      # how far each float32 solve goes before the float64 residual is recomputed


class Solver:
    """method 'pcg' in one precision, or 'pcg-refined': float32 solves corrected by float64 residuals.

    The float64 residual is computed on the same device when it has float64, otherwise on the host (Apple MPS).
    """

    def __init__(self, method, backend, dtype, system):
        self.method, self.system = method, system
        self.be = solver.Backend(backend, dtype)
        self.op = Operator(self.be, system)
        if method == "pcg-refined":
            if dtype != "float32":
                raise ValueError("refinement is for a float32 inner solver")
            self.be64 = solver.Backend("numpy" if backend == "torch-mps" else backend, "float64")
            self.op64 = Operator(self.be64, system)
        elif method != "pcg":
            raise ValueError("method must be 'pcg' or 'pcg-refined'")
        self.be.sync()

    def _inner(self, r):
        """float32 correction for a float64 residual, moved between devices only when they differ."""
        be, be64 = self.be, self.be64
        same = be.torch is not None and be64.torch is not None
        x, k, _ = pcg(self.op, r.to(be.torch.float32) if same else be.array(be64.numpy(r)), INNER)
        return (x.to(be.torch.float64) if same else be64.array(be.numpy(x))), k

    def solve(self, tol, accept=None):
        """Host right-hand side in, host float64 answer out: copies are part of the cost. Returns (x, iterations, tol met or None)."""
        # Scale on the host before a float32 cast can erase a nonzero RHS or overflow.
        rhs = self.system.b.reshape(self.op.shape)
        peak = float(np.max(np.abs(rhs)))
        if not math.isfinite(peak):
            raise ValueError("the right-hand side is not finite")
        scaled = peak != 0 and not 1e-10 < peak < 1e10
        if scaled:
            rhs = rhs / peak

        def host(be, x):
            y = np.asarray(be.numpy(x), dtype=np.float64).ravel()
            return y * peak if scaled else y

        check = lambda be: accept and (lambda x: accept(host(be, x)))
        if self.method == "pcg":
            x, k, met = pcg(self.op, self.be.array(rhs), tol, accept=check(self.be))
            return host(self.be, x), k, met
        be, op, step, total = self.be64, self.op64, 0, 0
        b = be.array(rhs)
        x, r, norm0 = 0 * b, be.clone(b), math.sqrt(be.dot(b, b))
        if norm0 == 0:
            return host(be, x), 0, tol
        for _ in range(30):
            scale = float(abs(r).max())          # keeps the float32 problem at order one
            e, k = self._inner(r / scale)
            total += k
            x += scale * e
            r = b - op.apply(x)
            relative = math.sqrt(be.dot(r, r)) / norm0
            if accept:
                while relative < 10.0**-(step + 1):
                    step += 1
                    if accept(host(be, x)):
                        return host(be, x), total, 10.0**-step
            if relative < tol:
                return host(be, x), total, None if accept else tol
            if not math.isfinite(relative):
                break
        return host(be, x), total, None
