# AeroCompute 2028

**Question: when computing is capped by rated power, how should it be spent without losing numerical accuracy?**

From 2028, Formula 1's rules let teams use GPUs as well as CPUs for aerodynamic simulation, and cap the *rated thermal design
power* of the installed processors at 125 kW ([what the rules say, with page references](docs/REGULATION_RESEARCH.md)).
That makes hardware choice an optimisation problem, and it is why I built this: if rated power is the limit, a GPU has to earn its
share of it. The project studies the question with open, generic problems:

1. **Verified solvers**: a 2D Poisson equation with a known answer, and a small Navier-Stokes solver for the lid-driven cavity.
2. **Fair measurements**: CPU and GPU are timed only when they reach the same accuracy.
3. **A scheduler** that picks hardware under a rated-power budget and places jobs, judged against strong baselines, proven
   optima and a certified bound.

4. **Measured dispatch**: predicts and runs a batch on real hardware, and reports when its prediction interval fails.

**Reviewing this? Start here:** [v1.0 technical note](docs/TECHNICAL_NOTE.md) (findings, architecture, limits) · [evidence table](docs/EVIDENCE.md) · [two-minute demonstration](docs/DEMO_SCRIPT.md)

```bash
.venv/bin/python -m aerocompute doctor     # what works on this machine, and how to fix what does not
.venv/bin/python -m aerocompute claims     # recompute 25 headline numbers from the logs, in seconds
```

Earlier results: [technical report](docs/TECHNICAL_REPORT.md) · [generated tables](reports/report.md) · [two-page case study](docs/CASE_STUDY.md)

> Independent research prototype by Akshat Jagdev, built with heavy AI assistance. Not affiliated with or endorsed by Ferrari, the
> FIA or any team. No car geometry, team data or aerodynamic results. Not a compliance tool.

## Newest results (Apple M1, v1.0 candidate)

| Question | Answer at equal accuracy |
|---|---|
| 3D variable-coefficient diffusion, 95³, set-up included | Simple CPU solver 0.72 s, M1 GPU 1.47 s, PETSc 1.65 s |
| The same, solve only | PETSc 0.25 s, simple CPU solver 0.71 s, M1 GPU 1.44 s |
| Published unstructured matrix (thermal1), set-up included | PETSc 0.20 s, best simple CPU solver 0.76 s. Plain float32 PCG fails |
| Does the optimised plan beat earliest finish? | Usually: ahead on 11 of 14 batches, median time 12 to 16% lower. Longest-first is about as good |
| Do predicted time ranges hold? | **No.** Aimed for 90%; held 16 of 20 and 10 of 20 times |

None of this has run on an NVIDIA GPU yet.

## Recorded GPU results

The dashboard lets you choose Apple M1, NVIDIA GTX 960 or Kaggle Tesla T4 results.

**Tesla T4, full provenance** (23 December 2026, commit `989f07d`, [summary](reports/kaggle-20261223T094853Z/summary.md)). Every ranked answer met the same error target:

| Grid | GPU against the fastest iterative CPU [95%] | GPU against the direct CPU solver, one thread [95%] |
|---|---|---|
| 511² | 2.46× [2.33, 3.87] | 0.52× [0.44, 0.64] |
| 1023² | 10.45× [9.93, 11.39] | 0.91× [0.80, 1.07] |
| 2047² | 8.84× [8.62, 9.08] with all 4 CPU threads; 9.27× with the default 2 | 1.28× [1.25, 1.31] |
| 4095² | 16.51× [16.42, 16.60], default 2 threads only | 1.54× [1.53, 1.56] |

Below 511² the GPU lost. The direct solver only suits this simple problem, and a multi-threaded version of it was not measured, so the last column is not a
claim that the GPU beats the best possible CPU code. The two largest grids were measured in one session.

**GTX 960.** At 2047² and matched accuracy, the GTX 960
is **8.82× faster than the fastest recorded iterative CPU method** (711.85 versus 6,278.26 ms; 95% interval
7.25–9.32×). The direct CPU DST solver still finishes sooner at **493.38 ms**. The M1 result remains a near tie
against iterative CPU at this accuracy. Hardware gains depend on the algorithm and accuracy target.

[GTX 960 tables](reports/gtx960/report.md) · [Evidence limits and future run protocol](docs/BENCHMARK_PROVENANCE.md).
The GTX run lacks an exact CPU product name and source commit; its recorded environment and timings are supplied
experiment evidence, not an independently reproduced Windows run. No power or energy measurement is included.

## Run it

The local setup below uses Python 3.12 and [uv](https://docs.astral.sh/uv/) on macOS with an Apple M1 (8 GB).
The separate Windows GTX 960 log records Python 3.13.14 and different package versions; see its [provenance notes](docs/BENCHMARK_PROVENANCE.md).

```bash
uv venv --python 3.12 .venv
uv pip install -r requirements.lock          # exact versions used for the results
.venv/bin/python -m pytest -q                # about 30 seconds
.venv/bin/streamlit run app.py               # dashboard on the included results
```

Reproduce the experiments (about 10 minutes on an M1). Use a new log so the published one stays intact:

```bash
L="--log results/mine.jsonl"
.venv/bin/python -m aerocompute $L detect      # what hardware is really here
.venv/bin/python -m aerocompute $L converge    # Poisson error on five grids
.venv/bin/python -m aerocompute $L cavity      # flow solver against published values
.venv/bin/python -m aerocompute $L study       # scheduling experiments (modelled)
.venv/bin/python -m aerocompute $L schedule configs/illustrative_125kw.json
.venv/bin/python -m aerocompute $L dispatch configs/illustrative_125kw.json --installed hypo-cpu-96c=200 hypo-acc=64   # hardware fixed
.venv/bin/python -m aerocompute $L float32     # CPU and GPU, both float32, float64 reference
.venv/bin/python -m aerocompute $L bench       # time to equal accuracy, CPU and GPU
.venv/bin/python -m aerocompute $L kernel      # raw stencil rate, cavity per backend
.venv/bin/python -m aerocompute $L profile     # where a multigrid cycle spends its time
.venv/bin/python -m aerocompute $L live        # run real schedules on CPU cores plus GPU
.venv/bin/python -m aerocompute $L verify
.venv/bin/python -m aerocompute $L report --out reports/mine
```

In zsh, write `${=L}` instead of `$L`, or paste the option by hand.

### NVIDIA results and reproduction
The included GTX 960 log records CUDA benchmarks, float32 comparisons and cavity timing. It does not contain a
convergence/reference-validation study or live scheduling runs. This establishes recorded execution on that device,
not coverage of every NVIDIA configuration. Use the [Windows run protocol](docs/BENCHMARK_PROVENANCE.md#record-a-future-nvidia-run)
to record the source commit, exact CPU model, environment and commands before collecting a fresh log.
For a free cloud GPU, use the [Kaggle notebook](notebooks/aerocompute_kaggle.ipynb) and its [instructions](KAGGLE_RUN.md). The recorded run is in `results/kaggle-20261223T094853Z.jsonl`.

## How it fits together

```mermaid
flowchart LR
  subgraph numerics[Numerics]
    solver[solver.py<br/>Poisson: CG, multigrid,<br/>refinement, direct] --> cavity[cavity.py<br/>Navier-Stokes cavity]
  end
  subgraph measure[Measured on this machine]
    bench[bench.py<br/>equal-accuracy timing]
    live[live.py<br/>real schedules, contention]
  end
  subgraph model[Modelled on invented hardware]
    scheduler[scheduler.py<br/>MILP, dispatch,<br/>exact, bound] --> study[study.py<br/>policies, sensitivity]
  end
  solver --> bench
  cavity --> bench
  solver --> live
  scheduler --> live
  bench --> log[(results/experiments.jsonl<br/>hash-chained log)]
  live --> log
  study --> log
  log --> report[report.py<br/>tables, manifest]
  log --> app[app.py<br/>dashboard]
```

Measured and modelled results never mix: no measured runtime feeds the hypothetical fleet, and no invented device appears in a
benchmark. The GTX and Kaggle measurements remain separate from the invented fleet inputs.

## Audit trail

Measurement commands (`converge`, `converge3d`, `cavity`, `bench`, `kernel`, `profile`, `live`, `study`, `float32`, `workload`, `measure-dispatch`) append every run, including failures that Python can catch, to the log chosen with `--log`, with its parameters, environment, code commit when available, and a hash
of the previous record. The imported GTX records have no source commit; a valid chain verifies their internal consistency, not their provenance. A process killed by the system leaves no record. `verify` detects edits, reordering and deletions in the middle. It cannot detect someone rewriting the whole
file, or removing the newest lines unless the last hash was noted elsewhere (`reports/manifest.json` records it).

## More

[Study guide](docs/STUDY_GUIDE.md) · [Two-minute demo script](docs/DEMO_SCRIPT.md) · [Review handoff](HANDOVER.md)
