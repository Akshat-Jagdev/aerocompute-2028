"""PETSc baseline. Runs in its own Python (env/petsc.yml) and needs only NumPy and petsc4py, nothing from this package.

    mpiexec -n 4 python petsc_worker.py '{"dir": ..., "tols": [...], "limit": ..., "repeats": 1}'     one JSON line of results
    python petsc_worker.py serve                                                                      one JSON request per line

Conjugate gradient with algebraic multigrid, the usual choice for symmetric elliptic problems. The stopping test uses the true
residual norm, like this project's solver, so a tolerance means the same thing in both.
"""
import json
import resource
import sys
import time

import numpy as np
from petsc4py import PETSc

COMM = PETSc.COMM_WORLD
PRECONDITIONERS = {"gamg": {}, "hypre": {"pc_hypre_type": "boomeramg", "pc_hypre_boomeramg_strong_threshold": "0.5"}}
CACHE = {}


def load(folder):
    if folder not in CACHE:
        indptr, indices, data, b, ref = (np.load(f"{folder}/{k}.npy", mmap_mode="r") for k in ("indptr", "indices", "data", "b", "ref"))
        n = b.size
        rows = PETSc.Vec().createMPI(n, comm=COMM)
        lo, hi = rows.getOwnershipRange()
        a, z = int(indptr[lo]), int(indptr[hi])
        A = PETSc.Mat().createAIJ(((hi - lo, n), (hi - lo, n)), comm=COMM, csr=(
            np.asarray(indptr[lo:hi + 1] - a, PETSc.IntType), np.asarray(indices[a:z], PETSc.IntType), np.asarray(data[a:z])))
        A.setOption(PETSc.Mat.Option.SPD, True)
        A.assemble()
        vb, vr = A.createVecRight(), A.createVecRight()
        vb.setArray(b[lo:hi])
        vr.setArray(ref[lo:hi])
        CACHE[folder] = (A, vb, vr, float(np.load(f"{folder}/scale.npy")))
    return CACHE[folder]


def run(q):
    A, b, ref, scale = load(q["dir"])
    pc, x, out = q.get("pc", "gamg"), A.createVecRight(), []
    options = PETSc.Options()
    for k, v in PRECONDITIONERS[pc].items():
        options[k] = v

    def solve(tol):
        COMM.barrier()
        t = time.perf_counter()
        ksp = PETSc.KSP().create(COMM)
        ksp.setOperators(A)
        ksp.setType("cg")
        ksp.getPC().setType(pc)
        ksp.setNormType(PETSc.KSP.NormType.UNPRECONDITIONED)
        ksp.setTolerances(rtol=tol, atol=0, max_it=2000)
        ksp.setFromOptions()
        ksp.setUp()
        COMM.barrier()
        setup = time.perf_counter() - t
        t = time.perf_counter()
        x.set(0)
        ksp.solve(b, x)
        COMM.barrier()
        took = time.perf_counter() - t
        residual = A.createVecRight()            # from b and A, not the solver's running value; outside the timing
        A.mult(x, residual)
        residual.aypx(-1, b)
        d = x.copy()
        d.axpy(-1, ref)
        r = {"tol": tol, "setup_s": setup, "solve_s": took, "iterations": ksp.getIterationNumber(),
             "converged": ksp.getConvergedReason() > 0, "error": d.norm() / scale, "true_residual": residual.norm() / b.norm()}
        ksp.destroy()
        return r

    for tol in q["tols"]:
        for _ in range(q.get("repeats", 1)):
            r = solve(tol)
            out.append(r)
        if q.get("stop_when_accurate") and r["converged"] and r["error"] <= q["limit"]:
            break
    if q.get("save"):
        scatter, whole = PETSc.Scatter.toZero(x)
        scatter.scatter(x, whole)
        if COMM.rank == 0:
            np.save(q["save"], whole.getArray())
    rss = PETSc.Vec().createMPI(COMM.size, comm=COMM)
    rss.setValue(COMM.rank, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024))
    rss.assemble()
    return {"runs": out, "ranks": COMM.size, "peak_rss_bytes": int(rss.sum()), "petsc": ".".join(map(str, PETSc.Sys.getVersion())), "pc": pc}


if __name__ == "__main__":
    if sys.argv[1] == "serve":                   # one rank; waiting for a line does not spin a core
        for line in sys.stdin:
            print(json.dumps(run(json.loads(line))), flush=True)
    else:
        answer = run(json.loads(sys.argv[1]))
        if COMM.rank == 0:
            print(json.dumps(answer), flush=True)
