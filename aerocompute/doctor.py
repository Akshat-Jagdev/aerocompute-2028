"""Is this installation able to produce trustworthy results? One line per check, with the fix. Fails only on what blocks the core."""
import importlib.metadata
import json
import os
import shutil
import subprocess
import sys

from . import petsc, records, solver

ROOT = records.SCHEMAS.parent


def python():
    ok = (3, 12) <= sys.version_info
    return "OK" if ok else "FAIL", sys.version.split()[0], "use Python 3.12 or newer"


def packages():
    found = {}
    for name in ("numpy", "scipy", "torch", "jsonschema"):
        try:
            found[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            return "FAIL", f"{name} is missing", "uv pip install -r requirements.lock"
    return "OK", ", ".join(f"{k} {v}" for k, v in found.items()), ""


def devices():
    """A sum as well as an allocation: a build without kernels for the GPU can allocate and still fail on a reduction."""
    import torch
    names, broken = solver.available_devices(), []
    for d in names:
        try:
            a = torch.arange(4096, dtype=torch.float32, device=d).reshape(64, 64)
            if float((a[1:] - a[:-1]).sum()) != 64.0 * 64 * 63:
                broken.append(f"{d}: wrong sum")
        except RuntimeError as e:
            broken.append(f"{d}: {str(e).splitlines()[0][:120]}")
    if broken:
        return "FAIL", "; ".join(broken), "install a PyTorch build that supports this GPU, or hide it with CUDA_VISIBLE_DEVICES=''"
    return ("OK" if len(names) > 1 else "WARN"), ", ".join(names), "no GPU here: CPU results only, GPU comparisons will be skipped"


def petsc_baseline():
    if petsc.home() is None:
        return "WARN", "not found", petsc.HELP
    r = subprocess.run([str(petsc.home() / "bin" / "mpiexec"), "-n", "2", str(petsc.home() / "bin" / "python"), "-c",
                        "from petsc4py import PETSc; assert PETSc.COMM_WORLD.size == 2; PETSc.Sys.Print(*PETSc.Sys.getVersion(), sep='.')"],
                       capture_output=True, text=True, timeout=60, env={**os.environ, **petsc.ENV})
    if r.returncode:
        return "FAIL", (r.stderr.strip().splitlines() or ["mpiexec failed"])[-1][:120], "recreate .petsc from env/petsc.yml"
    return "OK", f"PETSc {r.stdout.strip()} on 2 MPI ranks", ""


def resources():
    ram, disk = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9, shutil.disk_usage(ROOT).free / 1e9
    return "OK" if ram >= 7.5 and disk >= 2 else "WARN", f"{ram:.1f} GB RAM, {disk:.1f} GB disk free", "use the *_quick.json configs below 8 GB RAM; free 2 GB of disk"


def source():
    r = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        return "WARN", "not a Git checkout", "clone the repository, so that results record their commit"
    changed = len(r.stdout.splitlines())
    return "WARN" if changed else "OK", f"{changed} uncommitted file(s)" if changed else "clean", "commit before recording results that others should reproduce"


def schemas():
    names = ("record.v1", "workloads.v1", "dispatch.v1", "matrix.v1", "batch.v1")
    for name in names:
        records.validator(name).check_schema(records.validator(name).schema)
    bad = []
    for path in sorted((ROOT / "configs").glob("*.json")):
        if "schema" in json.loads(path.read_text()):         # the two older scenario files are checked by scheduler.load
            try:
                records.read_config(path)
            except ValueError as e:
                bad.append(str(e))
    return "FAIL" if bad else "OK", "; ".join(bad) or f"{len(names)} schemas, all configs valid", "correct the named field"


def logs():
    results = [(p.name, *records.verify(p)) for p in sorted((ROOT / "results").glob("*.jsonl"))]
    bad = [f"{name}: {message}" for name, ok, message in results if not ok]
    return "FAIL" if bad else "OK", "; ".join(bad) or f"{len(results)} logs intact", "restore the log with 'git checkout -- results'"


def run():
    worst = 0
    for name, check in (("python", python), ("packages", packages), ("devices", devices), ("petsc", petsc_baseline), ("resources", resources),
                        ("source", source), ("schemas", schemas), ("logs", logs)):
        try:
            status, detail, fix = check()
        except Exception as e:                   # a check that crashes is itself a finding
            status, detail, fix = "FAIL", f"{type(e).__name__}: {e}", "see the message"
        print(f"{status:4s} {name:10s} {detail}" + (f"\n                fix: {fix}" if status != "OK" else ""))
        worst |= status == "FAIL"
    return int(worst)
