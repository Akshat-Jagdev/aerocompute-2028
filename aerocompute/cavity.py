"""2D laminar lid-driven cavity: incompressible Navier-Stokes, vorticity-streamfunction form.

    dw/dt + u dw/dx + v dw/dy = (1/Re) lap w,   -lap psi = w,   u = dpsi/dy,  v = -dpsi/dx

Unit square, lid at y = 1 moving with u = 1. Second-order central differences, Thom's wall
vorticity, explicit Euler in time to steady state, direct Poisson solve every step.
This is a real (small, 2D, laminar, steady) flow solver. It has no turbulence model, no complex
geometry and no compressibility, and says nothing about a car.
"""
import math

import numpy as np

from .solver import Backend, dense_direct

# Ghia, Ghia & Shin (1982), J. Comput. Phys. 48:387-411, Tables I and II, doi:10.1016/0021-9991(82)90058-4.
# Read from the machine-readable copies at gist.github.com/ivan-pi (3e9326d1..., caa6c673...), not the paper.
GHIA_Y = np.array([1, .9766, .9688, .9609, .9531, .8516, .7344, .6172, .5, .4531, .2813, .1719, .1016, .0703, .0625, .0547, 0])
GHIA_X = np.array([1, .9688, .9609, .9531, .9453, .9063, .8594, .8047, .5, .2344, .2266, .1563, .0938, .0781, .0703, .0625, 0])
GHIA_U = {
    100: np.array([1, .84123, .78871, .73722, .68717, .23151, .00332, -.13641, -.20581, -.21090, -.15662, -.10150, -.06434, -.04775, -.04192, -.03717, 0]),
    400: np.array([1, .75837, .68439, .61756, .55892, .29093, .16256, .02135, -.11477, -.17119, -.32726, -.24299, -.14612, -.10338, -.09266, -.08186, 0])}
GHIA_V = {
    100: np.array([0, -.05906, -.07391, -.08864, -.10313, -.16914, -.22445, -.24533, .05454, .17527, .17507, .16077, .12317, .10890, .10091, .09233, 0]),
    # x = 0.9063 is annotated "probably wrong" in the source used, so it is left out of the comparison
    400: np.array([0, -.12146, -.15663, -.19254, -.22847, np.nan, -.44993, -.38598, .05186, .30174, .30203, .28124, .22965, .20920, .19713, .18360, 0])}

# Re = 100 centreline extrema of Botella & Peyret (1998, spectral), as tabulated by Khalid et al. (2025),
# J. Mech. Eng. Sci. 19(2), doi:10.15282/jmes.19.2.2025.2.0830. Ghia's u_min (-0.21090) is 1.5% off these.
SPECTRAL_RE100 = {"u_min": -0.21404, "v_max": 0.17957, "v_min": -0.25380}


def extrema(result):
    """Centreline extrema from a cubic spline, so they are not limited to grid nodes."""
    from scipy.interpolate import CubicSpline
    mid, s, fine = result["cells"] // 2, np.linspace(0, 1, result["cells"] + 1), np.linspace(0, 1, 20001)
    u, v = CubicSpline(s, result["u"][mid, :])(fine), CubicSpline(s, result["v"][:, mid])(fine)
    return {"u_min": float(u.min()), "v_max": float(v.max()), "v_min": float(v.min()),
            "psi_min": float(result["psi"].min())}


def solve(cells, re, backend=None, tol=1e-7, max_time=100.0):
    """March to steady state on a (cells+1)^2 grid. Index order is [x, y].

    Steady means psi changed by less than tol (max norm) over one time unit.
    Returns a dict of NumPy fields and run facts; `converged` is False if max_time ran out.
    """
    if not isinstance(cells, int) or cells < 8 or cells % 2 or not re > 0:
        raise ValueError("cells must be an even integer >= 8 and re > 0")
    be = backend or Backend()
    h = 1.0 / cells
    dt = 0.8 * min(h * h * re / 4, 2 / re)      # diffusive limit; central-advection limit with |U| <= 1
    per_unit = math.ceil(1 / dt)
    dt = 1 / per_unit
    poisson = dense_direct(be, cells - 1)
    w, psi = be.zeros((cells + 1, cells + 1)), be.zeros((cells + 1, cells + 1))
    history, converged = [], False
    for unit in range(1, int(max_time) + 1):
        before = be.clone(psi)
        for _ in range(per_unit):
            psi[1:-1, 1:-1] = poisson(h * h * w[1:-1, 1:-1])
            w[0, :] = -2 * psi[1, :] / h**2
            w[-1, :] = -2 * psi[-2, :] / h**2
            w[:, 0] = -2 * psi[:, 1] / h**2
            w[:, -1] = -2 * psi[:, -2] / h**2 - 2 / h
            u = (psi[1:-1, 2:] - psi[1:-1, :-2]) / (2 * h)
            v = -(psi[2:, 1:-1] - psi[:-2, 1:-1]) / (2 * h)
            c = w[1:-1, 1:-1]
            advection = (u * (w[2:, 1:-1] - w[:-2, 1:-1]) + v * (w[1:-1, 2:] - w[1:-1, :-2])) / (2 * h)
            diffusion = (w[2:, 1:-1] + w[:-2, 1:-1] + w[1:-1, 2:] + w[1:-1, :-2] - 4 * c) / (re * h * h)
            w[1:-1, 1:-1] = c + dt * (diffusion - advection)
        change = float(abs(psi - before).max())
        history.append(change)
        if not math.isfinite(change):
            break
        if change < tol:
            converged = True
            break
    psi_np = np.asarray(be.numpy(psi), dtype=np.float64)
    u, v = np.zeros_like(psi_np), np.zeros_like(psi_np)
    u[1:-1, 1:-1] = (psi_np[1:-1, 2:] - psi_np[1:-1, :-2]) / (2 * h)
    v[1:-1, 1:-1] = -(psi_np[2:, 1:-1] - psi_np[:-2, 1:-1]) / (2 * h)
    u[:, -1] = 1.0
    return {"psi": psi_np, "u": u, "v": v, "cells": cells, "re": re, "converged": converged,
            "time_units": unit, "steps": unit * per_unit, "dt": dt, "history": history}


def compare_with_ghia(result):
    """Differences from Ghia et al. on the two centrelines (cubic interpolation between nodes)."""
    from scipy.interpolate import CubicSpline
    re, mid = result["re"], result["cells"] // 2
    if re not in GHIA_U:
        raise ValueError(f"reference data only for Re in {sorted(GHIA_U)}")
    s = np.linspace(0, 1, result["cells"] + 1)
    du = CubicSpline(s, result["u"][mid, :])(GHIA_Y) - GHIA_U[re]
    dv = CubicSpline(s, result["v"][:, mid])(GHIA_X) - GHIA_V[re]
    dv = dv[~np.isnan(dv)]
    return {"u_max_diff": float(abs(du).max()), "v_max_diff": float(abs(dv).max()),
            "u_rms_diff": float(np.sqrt(np.mean(du**2))), "v_rms_diff": float(np.sqrt(np.mean(dv**2)))}


def grid_convergence(f_coarse, f_medium, f_fine, ratio=2.0, safety=1.25):
    """Roache's procedure on three grids: observed order, Richardson value, fine-grid GCI (relative)."""
    a, b = f_coarse - f_medium, f_medium - f_fine
    if a * b <= 0 or abs(a) <= abs(b):
        return {"order": None, "extrapolated": None, "gci_fine": None}   # not monotone: no claim possible
    p = math.log(a / b) / math.log(ratio)
    return {"order": p, "extrapolated": f_fine + (f_fine - f_medium) / (ratio**p - 1),
            "gci_fine": safety * abs((f_fine - f_medium) / f_fine) / (ratio**p - 1)}
