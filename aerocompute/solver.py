"""2D Poisson -lap(u) = f on the unit square, Dirichlet boundary, 5-point stencil.

Manufactured solution u = sin(3 pi x) sin(2 pi y) + x*y (non-zero boundary, not a single
eigenvector of the Jacobi iteration on the whole problem). Generic maths; no car, no flow data.

One implementation runs on NumPy and on PyTorch (cpu / mps / cuda): the stencil is the same
slicing expression for both, so backends differ only in the array library and the device.

Solvers, weakest to strongest: Jacobi (kernel benchmark only), CG, geometric multigrid, multigrid
with float64 refinement, and two direct solvers (DST, and dense "fast diagonalisation").
"""
import math

import numpy as np

DTYPES = ("float32", "float64")


class Backend:
    """name: 'numpy', 'torch-cpu', 'torch-mps' or 'torch-cuda'."""

    def __init__(self, name="numpy", dtype="float64"):
        if dtype not in DTYPES:
            raise ValueError(f"dtype must be one of {DTYPES}")
        self.name, self.dtype = name, dtype
        if name == "numpy":
            self.torch = None
            return
        import torch
        self.torch = torch
        device = name.removeprefix("torch-")
        if device not in available_devices():
            raise RuntimeError(f"{name} is not available on this machine")
        if device == "mps" and dtype == "float64":
            raise ValueError("Apple MPS has no float64; use float32 or a CPU backend")
        self.device = device

    def array(self, a):
        a = np.asarray(a, dtype=self.dtype)
        return a.copy() if self.torch is None else self.torch.from_numpy(a.copy()).to(self.device)

    def numpy(self, a):
        return a if self.torch is None else a.detach().cpu().numpy()

    def zeros(self, shape):
        if self.torch is None:
            return np.zeros(shape, dtype=self.dtype)
        return self.torch.zeros(shape, dtype=getattr(self.torch, self.dtype), device=self.device)

    def clone(self, a):
        return a.copy() if self.torch is None else a.clone()

    def dot(self, a, b):
        """Scalar result; on a GPU this waits for the device (a synchronisation point)."""
        return float((a * b).sum())

    def sync(self):
        """Block until queued device work has finished. Without this GPU timings are fiction."""
        if self.torch is None or self.device == "cpu":
            return
        getattr(self.torch, self.device).synchronize()


def available_devices():
    """Devices PyTorch can really use here. Nothing is assumed."""
    import torch
    out = ["cpu"]
    if torch.backends.mps.is_available():
        out.append("mps")
    if torch.cuda.is_available():
        out.append("cuda")
    return out


def problem(n):
    """n interior points per side. Returns (boundary+zero-interior u0, f*h^2, exact u)."""
    if not isinstance(n, int) or n < 3:
        raise ValueError("n must be an integer >= 3")
    x = np.linspace(0.0, 1.0, n + 2)
    X, Y = np.meshgrid(x, x, indexing="ij")
    exact = np.sin(3 * math.pi * X) * np.sin(2 * math.pi * Y) + X * Y
    f = 13 * math.pi**2 * np.sin(3 * math.pi * X) * np.sin(2 * math.pi * Y)
    h = 1.0 / (n + 1)
    u0 = exact.copy()
    u0[1:-1, 1:-1] = 0.0
    return u0, f * h * h, exact


def residual(u, b):
    """b - A u on interior points, A scaled by h^2 (A u = 4u - neighbours)."""
    return b[1:-1, 1:-1] + (u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]) - 4 * u[1:-1, 1:-1]


def jacobi_sweeps(u, new, b, iterations):
    """Fixed number of sweeps, no convergence test, so no hidden synchronisation."""
    for _ in range(iterations):
        new[1:-1, 1:-1] = 0.25 * (
            u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:] + b[1:-1, 1:-1])
        u, new = new, u
    return u


def cg(backend, u0, b, tol=1e-10, max_iter=100_000):
    """Conjugate gradient. Returns (u, iterations, converged, relative residual history)."""
    if tol <= 0 or max_iter < 1:
        raise ValueError("tol must be > 0 and max_iter >= 1")
    u = backend.array(u0)
    b = backend.array(b)
    r = residual(u, b)
    p = backend.clone(u) * 0
    p[1:-1, 1:-1] = r
    rs = backend.dot(r, r)
    rs0 = rs
    history = [1.0]
    if rs0 == 0:
        return backend.numpy(u), 0, True, history
    for k in range(1, max_iter + 1):
        ap = 4 * p[1:-1, 1:-1] - (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
        alpha = rs / backend.dot(p[1:-1, 1:-1], ap)
        u[1:-1, 1:-1] += alpha * p[1:-1, 1:-1]
        r -= alpha * ap
        rs_new = backend.dot(r, r)
        history.append(math.sqrt(rs_new / rs0))
        if history[-1] < tol:
            return backend.numpy(u), k, True, history
        p[1:-1, 1:-1] = r + (rs_new / rs) * p[1:-1, 1:-1]
        rs = rs_new
    return backend.numpy(u), max_iter, False, history


def eigenvalues(n):
    """1D eigenvalues of the h^2-scaled second difference; the 2D ones are sums lam_i + lam_j."""
    return 2 - 2 * np.cos(np.arange(1, n + 1) * math.pi / (n + 1))


def dst_direct(u0, b, workers=None):
    """Discrete solution to roundoff by fast sine transform, O(n^2 log n), CPU float64.

    The strongest baseline here, but it only works for constant coefficients on a rectangle. `workers`: transform threads.
    """
    from scipy.fft import dstn, idstn
    lam = eigenvalues(u0.shape[0] - 2)
    u = u0.copy()
    u[1:-1, 1:-1] += idstn(dstn(residual(u0, b), type=1, workers=workers) / (lam[:, None] + lam[None, :]), type=1, workers=workers)
    return u


def dense_direct(be, n):
    """Returns solve(rhs) for A x = rhs using four dense n x n products, O(n^3), any backend."""
    k = np.arange(1, n + 1)
    S = be.array(math.sqrt(2 / (n + 1)) * np.sin(np.outer(k, k) * math.pi / (n + 1)))
    lam = eigenvalues(n)
    inverse = be.array(1 / (lam[:, None] + lam[None, :]))
    return lambda rhs: S @ ((S @ rhs @ S) * inverse) @ S


class Multigrid:
    """Geometric V(2,2) cycle: damped Jacobi, full weighting, bilinear prolongation, direct coarse solve.

    n must be 2^k - 1 so that every coarse grid is nested in the finer one.
    """
    OMEGA = 0.8

    def __init__(self, be, n, coarsest=31, sweeps=2):
        if n < 3 or (n + 1) & n:
            raise ValueError("multigrid needs n = 2^k - 1")
        self.be, self.sweeps, self.coarsest = be, sweeps, min(n, coarsest)
        self.coarse_solve = dense_direct(be, self.coarsest)

    def smooth(self, u, b):
        for _ in range(self.sweeps):
            u[1:-1, 1:-1] += 0.25 * self.OMEGA * residual(u, b)

    def cycle(self, u, b):
        """Improve u in place for A u = b."""
        n = u.shape[0] - 2
        if n <= self.coarsest:
            u[1:-1, 1:-1] += self.coarse_solve(residual(u, b))
            return
        self.smooth(u, b)
        r = residual(u, b)                      # interior only, so fine node 2I sits at index 2I-1
        nc = (n - 1) // 2
        bc, e = self.be.zeros((nc + 2, nc + 2)), self.be.zeros((nc + 2, nc + 2))
        rows = 0.25 * (r[:-2:2] + 2 * r[1:-1:2] + r[2::2])
        # full weighting, then x4 because the stencil is scaled by h^2 and h doubles
        bc[1:-1, 1:-1] = rows[:, :-2:2] + 2 * rows[:, 1:-1:2] + rows[:, 2::2]
        self.cycle(e, bc)
        fine = self.be.zeros((n + 2, n + 2))
        fine[::2, ::2] = e
        fine[1::2, ::2] = 0.5 * (e[:-1] + e[1:])
        fine[:, 1::2] = 0.5 * (fine[:, :-2:2] + fine[:, 2::2])
        u += fine
        self.smooth(u, b)


def multigrid(be, u0, b, tol=1e-10, max_iter=50):
    """V-cycles in the backend's own precision. Same return values as cg()."""
    if tol <= 0 or max_iter < 1:
        raise ValueError("tol must be > 0 and max_iter >= 1")
    mg = Multigrid(be, u0.shape[0] - 2)
    u, b = be.array(u0), be.array(b)
    r = residual(u, b)
    rs0 = be.dot(r, r)
    history = [1.0]
    if rs0 == 0:
        return be.numpy(u), 0, True, history
    for k in range(1, max_iter + 1):
        mg.cycle(u, b)
        r = residual(u, b)
        history.append(math.sqrt(be.dot(r, r) / rs0))
        if history[-1] < tol:
            return be.numpy(u), k, True, history
    return be.numpy(u), max_iter, False, history


def multigrid_refined(be, u0, b, tol=1e-10, max_iter=50):
    """Mixed precision: float64 residual on the host, one float32 V-cycle per correction on `be`.

    The solution and residual live in float64, so the answer is not limited by float32 even on a
    device that has no float64 (Apple MPS). The price is one round trip over the host per cycle.
    """
    if be.dtype != "float32":
        raise ValueError("refinement is for a float32 inner backend")
    if tol <= 0 or max_iter < 1:
        raise ValueError("tol must be > 0 and max_iter >= 1")
    mg = Multigrid(be, u0.shape[0] - 2)
    u, r = u0.astype(np.float64), np.zeros_like(u0, dtype=np.float64)
    r[1:-1, 1:-1] = residual(u, b)
    norm0 = float(np.linalg.norm(r))
    history = [1.0]
    if norm0 == 0:
        return u, 0, True, history
    for k in range(1, max_iter + 1):
        scale = float(np.abs(r).max())          # keeps the float32 correction problem at order one
        e = be.zeros(u0.shape)
        mg.cycle(e, be.array(r / scale))
        u += scale * be.numpy(e).astype(np.float64)
        r[1:-1, 1:-1] = residual(u, b)
        history.append(float(np.linalg.norm(r)) / norm0)
        if history[-1] < tol:
            return u, k, True, history
    return u, max_iter, False, history


def l2_error(u, exact):
    """Discrete RMS error against the manufactured solution (interior points)."""
    d = np.asarray(u, dtype=np.float64)[1:-1, 1:-1] - exact[1:-1, 1:-1]
    return float(np.sqrt(np.mean(d * d)))


def true_relative_residual(u, b, u0):
    """Recomputed in float64: the recurrence residual inside CG can drift from this."""
    u, b, u0 = (np.asarray(a, dtype=np.float64) for a in (u, b, u0))
    return float(np.linalg.norm(residual(u, b)) / np.linalg.norm(residual(u0, b)))
