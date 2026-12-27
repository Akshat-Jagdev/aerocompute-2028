# Environments

## Linux CPU (x86_64, Python 3.12)

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements-linux-cpu.lock
.venv/bin/python -m pytest -q
.venv/bin/python -m aerocompute claims
```

Use `pip` here, not `uv pip`: the lock takes only PyTorch from PyTorch's CPU index, and `uv` gives an extra index priority for every package.
On an Apple M1, use `requirements.lock` as in the main README.

## PETSc baseline (Linux or macOS)

PETSc has its own Python, so its libraries cannot affect PyTorch's. Install [micromamba](https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html), then:

```bash
micromamba create -y -p ./.petsc -f env/petsc.yml
```

For another location, set `AEROCOMPUTE_PETSC` to that environment's folder.

## CUDA, as recorded

From [`metadata.json`](../reports/kaggle-20261223T094853Z/metadata.json) of the Kaggle run on 23 December 2026:

| Item | Recorded |
|---|---|
| GPU | Tesla T4, compute capability 7.5, one used |
| Driver | 580.178.04, CUDA 13.0 |
| PyTorch | 2.11.0+cu130, built for sm_75 and newer |
| Python, NumPy, SciPy | 3.13.16, 2.1.3, 1.16.3 |
| System | Linux 6.18, glibc 2.39, Intel Xeon at 2.00 GHz, 4 logical CPUs |

Every package is in `packages_used.txt` beside that file. There is no CUDA lock file: the notebook uses the PyTorch that Kaggle supplies.

**Tesla P100:** that build has no kernels for it (sm_60). `torch.cuda.is_available()` can still be true and simple allocations can work, then a sum fails. The notebook runs
real operations first and falls back to PyTorch 2.14.1+cu126. That fallback has not been tested on a P100.

## What was tested where

| Environment | Status |
|---|---|
| macOS, Apple M1, `requirements.lock` | Test suite run |
| macOS, Apple M1, PETSc 3.26.2 from `petsc.yml` | Installed and run |
| Linux, Tesla T4, Kaggle's packages | One full recorded run of commit `989f07d`; later code has not run on CUDA |
| Linux CPU, `requirements-linux-cpu.lock` | Resolved for Linux on a Mac; **not executed** until CI runs |
| CI workflow | Checked for syntax; **not run** until pushed |
| GPU in CI | Unavailable |
