"""Finds and calls the PETSc baseline, which lives in its own Python (env/petsc.yml)."""
import json
import os
import subprocess
from pathlib import Path

WORKER = Path(__file__).with_name("petsc_worker.py")
HELP = "create it with 'micromamba create -y -p ./.petsc -f env/petsc.yml', or set AEROCOMPUTE_PETSC to an environment that has petsc4py"
ENV = {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}      # ranks are the parallelism


def home():
    folder = Path(os.environ.get("AEROCOMPUTE_PETSC") or WORKER.parent.parent / ".petsc")
    return folder if (folder / "bin" / "python").exists() else None


def command(ranks=None):
    folder = home()
    if folder is None:
        raise RuntimeError(f"PETSc environment not found: {HELP}")
    launch = [str(folder / "bin" / "mpiexec"), "-n", str(ranks)] if ranks else []
    return [*launch, str(folder / "bin" / "python"), str(WORKER)]


def solve(ranks, timeout=1800, **request):
    r = subprocess.run([*command(ranks), json.dumps(request, default=str)], capture_output=True, text=True, env={**os.environ, **ENV}, timeout=timeout)
    if r.returncode:
        raise RuntimeError(f"PETSc failed on {ranks} rank(s): {r.stderr.strip()[-400:]}")
    return json.loads(r.stdout.strip().splitlines()[-1])
