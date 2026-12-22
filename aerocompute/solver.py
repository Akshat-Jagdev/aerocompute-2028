"""2D Poisson -lap(u) = f on the unit square, Dirichlet boundary, 5-point stencil.

Manufactured solution u = sin(3 pi x) sin(2 pi y) + x*y (non-zero boundary, not a single
eigenvector of the Jacobi iteration on the whole problem). Generic maths; no car, no flow data.

One implementation runs on NumPy and on PyTorch (cpu / mps / cuda): the stencil is the same
slicing expression for both, so backends differ only in the array library and the device.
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


def l2_error(u, exact):
    """Discrete RMS error against the manufactured solution (interior points)."""
    d = np.asarray(u, dtype=np.float64)[1:-1, 1:-1] - exact[1:-1, 1:-1]
    return float(np.sqrt(np.mean(d * d)))


def true_relative_residual(u, b, u0):
    """Recomputed in float64: the recurrence residual inside CG can drift from this."""
    u, b, u0 = (np.asarray(a, dtype=np.float64) for a in (u, b, u0))
    return float(np.linalg.norm(residual(u, b)) / np.linalg.norm(residual(u0, b)))
