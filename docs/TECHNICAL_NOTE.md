# AeroCompute 2028, v1.0 candidate: technical note

Akshat Jagdev · 23 December 2026 · independent research prototype. Built with heavy AI assistance: Claude wrote most of the code, tests and text.
Not affiliated with or endorsed by Ferrari, the FIA or any team. No vehicle geometry, no team data, not a compliance tool.

**Purpose.** Help an engineer decide which processor and which algorithm to use for a sparse linear solve, and in what order to run a batch, when every answer must
be equally accurate. Numbers below are recomputed from logs in the [evidence table](EVIDENCE.md). Earlier results: [technical report](TECHNICAL_REPORT.md).

## Findings

1. **The algorithm mattered more than the processor.** On an M1 at 95³, Jacobi-preconditioned conjugate gradient (PCG) on the CPU was fastest for a single right-hand side
   (0.73 s, against 1.51 s for PETSc). For many right-hand sides PETSc's algebraic multigrid was fastest (0.25 s against 0.73 s per solve), because its
   expensive set-up is paid once. The M1 GPU was never the fastest choice on these workloads.
2. **Single precision is a property of the problem, not of the hardware.** It met the target on the smooth 3D problem and missed it by a factor of 17 on the unstructured
   matrix. Double-precision residual corrections recovered the accuracy, but on that matrix they made it slower than plain float64.
3. **A finish-time prediction is only as good as the run times behind it.** With every size timed under load, the optimised plan beat earliest-finish on all five batches
   (median time 0.81 of it). With some sizes estimated, it was 38% slower on one batch.
4. **The NVIDIA evidence is still incomplete.** The recorded T4 run beats iterative CPU solvers and a one-thread direct solver. The direct solver gains 2.75× from
   threads on an M1. If it gained even 1.3× on the T4's host, the T4 would lose that comparison at 2047². This is the first thing the next T4 run measures.

## Workloads

| | Generic 3D diffusion | thermal1 |
|---|---|---|
| Equation | -div(k grad u) = f on a cube, k varies by a factor of about 20 | Steady heat conduction, unstructured finite elements |
| Source | Manufactured exact solution | [SuiteSparse](https://sparse.tamu.edu/Schmid/thermal1), D. Schmid, University of Oslo, CC-BY 4.0, SHA-256 pinned |
| Unknowns | 29,791 to 857,375 | 82,654 |
| Accuracy target | At most 1.05 × the grid's own error | At most 1e-6 from a float64 reference |

Three checks are independent of each other: the **operator** (stencil against an assembled matrix; source term against finite differences), the **residual** (computed in float64
from the assembled matrix) and the **solution** (exact solution, and PETSc's answer, which agrees to 9e-12). Observed order is 2.08, then 2.04.

Memory at 95³: float32 PCG 60 bytes per unknown, float64 104, refined 132 (solver allocations). PETSc with multigrid used 984 on one rank, counted differently (whole process), so
compare the trend and not the ratio.

## Dispatch

Selecting an inventory under a rated-power cap (`scheduler.py`, **invented** devices) is separate from placing jobs on hardware that exists (`placement.py`, `runtime.py`, **measured** run times).
Nothing measured feeds the invented fleet. Jobs are timed while all workers are busy: plans made from jobs timed alone took 1.23 to 1.56 times as long as predicted.

| Run on the M1, in order | Interval aimed for | Inside it | Prediction error, median / worst | Optimised over earliest finish, median [best, worst batch] |
|---|---|---|---|---|
| 1. Calibrated on timed sizes only, tested on unseen sizes | 80% | **9 of 20: failed** | 5.5% / 28% | 0.93 [0.77, 0.94] |
| 2. Calibrated on estimated sizes and all rules | 90% | 19 of 20, but wide (0.84 to 1.87 × prediction) | 8.5% / 57% | 0.96 [0.55, 1.38] |
| 3. Every size timed | 90% | 19 of 20 (0.85 to 1.16 × prediction) | 5.4% / 15% | 0.81 [0.63, 0.91] |

Runs 2 and 3 were designed after seeing the run before, with new random batches each time. They are not three independent confirmations. The likely reason for run 2's errors is in the profile itself: the M1
GPU took 1.8 times *longer* at 47³ than at 63³, so a neighbouring size is a poor guide. Why the GPU does this was not investigated. `plan` now names every job whose time is only estimated.

## Architecture

```mermaid
flowchart LR
  cfg[configs/*.json<br/>schema-checked] --> W[workloads.py<br/>equal-accuracy timing]
  E[elliptic.py<br/>3D diffusion, sparse, PCG] --> W
  P[petsc.py<br/>separate process, MPI] --> W
  E --> R[runtime.py<br/>profile, predict, execute]
  P --> R
  PL[placement.py<br/>eligibility, memory, order] --> R
  PL --> S[scheduler.py<br/>inventory under a cap<br/>invented devices]
  W --> L[(hash-chained log<br/>versioned records)]
  R --> L
  L --> C[claims.py, report.py]
```

| Decision | Reason | Cost |
|---|---|---|
| Time only answers that meet one accuracy target | Otherwise the least accurate method wins | Cases that miss are logged and not ranked |
| New PCG instead of stretching the 2D multigrid | That multigrid assumes constant coefficients on a square | PCG iterations grow with the grid; the GPU has no multigrid in 3D |
| PETSc in its own environment and process | An established reference with no library clashes | Large extra install; optional |
| Fastest of 1, 2 and 4 MPI ranks is the baseline | 4 ranks were slower on this laptop; fixing a count would favour the GPU | More runs |
| Report set-up and solve separately | The winner changes with the number of right-hand sides | Two tables instead of one headline |
| Intervals from calibration batches (split conformal) | Few assumptions, and it can fail visibly | Valid only for similar batches on a similarly loaded machine |
| Refuse to extrapolate; flag interpolation | Both hid real errors | Unprofiled sizes above the range must be timed first |

## Reproduce

```bash
uv venv --python 3.12 .venv && uv pip install -r requirements.lock     # macOS; Linux and PETSc: env/README.md
.venv/bin/python -m aerocompute doctor                                 # what works here, and how to fix what does not
.venv/bin/python -m aerocompute claims                                 # every headline number, from the logs, in seconds
.venv/bin/python -m pytest -q                                          # about 30 seconds
.venv/bin/python -m aerocompute --log results/mine.jsonl workload configs/workloads_quick.json          # needs PETSc
.venv/bin/python -m aerocompute --log results/mine.jsonl measure-dispatch configs/dispatch_quick.json
```

Full M1 session: use `workloads_m1.json` (7 minutes) and `dispatch_m1_profiled.json` (about 10 minutes). `claims` shows that a number follows from its log. Only a rerun shows that it holds elsewhere.

## Where not to use it

* **Not** a CFD code: diffusion and heat-conduction matrices only. No turbulence, no convection-dominated flow, no non-symmetric systems.
* **Not** a prediction for another machine. A profile holds for the machine, software and load it was measured on.
* **Not** a cluster scheduler: one machine, a fixed batch, no job arrivals, priorities, failures or data transfer.
* **Not** an energy tool. Rated power is not measured power, and no energy was measured.
* GPU against PETSc compares unlike methods. A GPU multigrid (hypre, AmgX, PETSc on CUDA) was not tested and could change the result.
* One M1 on battery power, one session. 95³ is small by industrial standards.

## Status

| Item | State |
|---|---|
| New workloads and dispatch on Apple M1 | Measured |
| New workloads, dispatch and threaded direct solver on a T4 | **Not run.** Notebook prepared |
| Repeat of the first T4 session | **Not run** |
| Linux CPU installation and CI | Written, syntax-checked, **never executed** |
| GPU in CI | Unavailable |
