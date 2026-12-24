# AeroCompute 2028, v1.0 candidate: technical note

Akshat Jagdev · 24 December 2026 · independent research prototype. Built with heavy AI assistance: Claude wrote most of the code, tests and text.
Not affiliated with or endorsed by Ferrari, the FIA or any team. No vehicle geometry, no team data, not a compliance tool.

**Purpose.** Help an engineer decide which processor and which algorithm to use for a sparse linear solve, and in what order to run a batch, when every answer must
be equally accurate. The headline numbers are recomputed from logs in the [evidence table](EVIDENCE.md). Earlier results: [technical report](TECHNICAL_REPORT.md).

## Findings

1. **The algorithm mattered more than the processor.** On an M1 at 95³, Jacobi-preconditioned conjugate gradient (PCG) on the CPU was fastest including set-up
   (0.72 s, against 1.65 s for PETSc). Without set-up, PETSc's algebraic multigrid was fastest (0.25 s against 0.71 s). That suggests PETSc for many right-hand
   sides, but reuse of one set-up across different right-hand sides was not measured. The M1 GPU was never the fastest choice on these workloads.
2. **Whether single precision is enough depends on the problem.** Plain float32 PCG met the target on the smooth 3D problem. On the unstructured matrix its best checkpoint missed by a
   factor of 17. Double-precision residual corrections recovered the accuracy there, but took longer than plain float64.
3. **Better placement helped; the time ranges did not hold.** The optimised plan had a median time 12 to 16% below earliest-finish and was ahead on 11 of 14 batches, at worst 3% behind. A simple
   longest-first rule was about as good at the median. Ranges meant to hold 90% of the time held 16 of 20 times, then 10 of 20. **Do not rely on them on a shared laptop.**
4. **The NVIDIA evidence is still incomplete.** The recorded T4 run beats iterative CPU solvers and a one-thread direct solver. The direct solver gains 2.75× from
   threads on an M1. If it gained even 1.3× on the T4's host, the T4 would lose that comparison at 2047². This is the first thing the next T4 run measures.

## Workloads

| | Generic 3D diffusion | thermal1 |
|---|---|---|
| Equation | -div(k grad u) = f on a cube, k varies by a factor of about 20 | Steady heat conduction, unstructured finite elements |
| Source | Manufactured exact solution | [SuiteSparse](https://sparse.tamu.edu/Schmid/thermal1), D. Schmid, University of Oslo, CC-BY 4.0, SHA-256 pinned |
| Unknowns | 29,791 to 857,375 | 82,654 |
| Accuracy target | At most 1.05 × the grid's own error | At most 1e-6 from a float64 reference (no analytical solution is supplied) |

Three checks are independent of each other: the **operator** (stencil against an assembled matrix; source term against finite differences), the **residual** (computed in float64
from the assembled matrix) and the **solution** (exact solution, and PETSc's answer, which agrees to 9e-12). Observed order is 2.08, then 2.04.

Memory at 95³: float32 PCG 60 bytes per unknown, float64 104, refined 132 (solver allocations). PETSc with multigrid used 984 on one rank, counted differently (whole process), so
compare the trend and not the ratio.

## Dispatch

Selecting an inventory under a rated-power cap (`scheduler.py`, **invented** devices) is separate from placing jobs on hardware that exists (`placement.py`, `runtime.py`, **measured** run times).
Nothing measured feeds the invented fleet. Each run profiles the machine, calibrates a 90% interval on 19 random batches, tests it on 20 fresh ones run once each, and compares rules on 7 more.
The design and both random seeds were committed before the runs.

| M1 run | Inside the 90% interval | Interval, × prediction | Error, median / worst | Optimised over earliest finish, median [best, worst batch] | Longest-first over earliest finish |
|---|---|---|---|---|---|
| Some sizes only estimated | **16 of 20** | 0.93 to 1.41 | 8.3% / 58% | 0.84 [0.73, 1.03] | 0.86 [0.57, 2.16] |
| Every size timed | **10 of 20** | 0.97 to 1.15 | 8.1% / 44% | 0.88 [0.79, 1.02] | 0.86 [0.83, 1.01] |

* **Why the ranges failed.** They assume the machine behaves as it did during calibration. 12 of the 14 misses were late finishes. Another program was probably active during the second run, but that was not recorded
  and is not proven to be the cause. No rerun was made to get a better number.
* **Time jobs under load.** Plans made from jobs timed alone, then executed, took 1.34 to 1.54 times as long as predicted, against 1.05 to 1.09 for plans made from times under load.
* **Neighbouring sizes can mislead.** The M1 GPU took 1.8 times *longer* alone at 47³ than at 63³. The cause was not investigated. `plan` names every job whose time is only estimated.
* **Limited choice of solvers.** CPU workers always use one-rank PETSc and the GPU float32 PCG. The CPU PCG that won the single-solve comparison is not offered to the dispatcher.
* **Superseded.** `results/m1-v1.jsonl` holds three earlier dispatch runs. Independent review found that they calibrated on single runs but scored medians, and that their solo-timing figure compared two
  different plans. Their coverage and solo figures are withdrawn; the log is kept.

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
| Report set-up and solve separately | The winner changes when set-up is excluded | Two tables instead of one headline |
| Intervals from calibration batches (split conformal), always shown with their test result | Few assumptions, and failure is visible: it did fail | Valid only for similar batches on a machine in the same state |
| Refuse to extrapolate; flag interpolation | Neighbouring sizes were sometimes a poor guide | Unprofiled sizes above the range must be timed first |

## Reproduce

```bash
uv venv --python 3.12 .venv && uv pip install -r requirements.lock     # macOS; Linux and PETSc: env/README.md
.venv/bin/python -m aerocompute doctor                                 # what works here, and how to fix what does not
.venv/bin/python -m aerocompute claims                                 # 25 headline numbers, from the logs, in seconds
.venv/bin/python -m pytest -q                                          # about 30 seconds
.venv/bin/python -m aerocompute --log results/mine.jsonl workload configs/workloads_quick.json          # needs PETSc
.venv/bin/python -m aerocompute --log results/mine.jsonl measure-dispatch configs/dispatch_quick.json
```

Full M1 session: use `workloads_m1.json` (7 minutes) and `dispatch_m1_profiled.json` (11 minutes). Keep the machine otherwise idle, on mains power and awake. `claims` shows that a number follows from its log. Only a rerun shows that it holds elsewhere.

## Where not to use it

* **Not** a CFD code: diffusion and heat-conduction matrices only. No turbulence, no convection-dominated flow, no non-symmetric systems.
* **Not** a prediction for another machine. A profile holds for the machine, software and load it was measured on.
* **Not** a cluster scheduler: one machine, a fixed batch, no job arrivals, priorities, failures or data transfer.
* **Not** an energy tool. Rated power is not measured power, and no energy was measured.
* GPU against PETSc compares unlike methods. A GPU multigrid (hypre, AmgX, PETSc on CUDA) was not tested and could change the result.
* Brackets on speed-ups are bootstrap intervals within one session, computed after the fastest case was picked. They ignore session-to-session change and are somewhat optimistic.
* One M1 on battery power. 95³ is small by industrial standards. The 2047² timings in `results/m1-v1b.jsonl` span a period of laptop sleep and are not used; those claims use `results/m1-v1.jsonl`.
* In the dispatch model, an unmeasured size takes the memory of the next larger measured one. That is an estimate, not an upper bound.

## Independent review

Codex, a second AI system, reviewed this candidate. It recomputed the headline numbers with its own code, checked the 3D operator, source term and one PCG answer independently, and at first advised against release. Its findings led to
the redesigned dispatch test, two withdrawn claims and about a dozen fixes with tests. No human expert has reviewed this work.

## Status

| Item | State |
|---|---|
| New workloads and dispatch on Apple M1 | Measured |
| New workloads, dispatch and threaded direct solver on a T4 | **Not run.** Notebook rehearsed locally without CUDA |
| Repeat of the first T4 session | **Not run** |
| Linux CPU installation and CI | Written, syntax-checked, **never executed** |
| GPU in CI | Unavailable |
