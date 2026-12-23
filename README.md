# AeroCompute 2028

**Question: when computing is capped by rated power, how should it be spent without losing numerical accuracy?**

From 2028, Formula 1's rules let teams use GPUs as well as CPUs for aerodynamic simulation, and cap the *rated thermal design
power* of the installed processors at 125 kW ([what the rules say, with page references](docs/REGULATION_RESEARCH.md)).
That makes hardware choice an optimisation problem. This project studies it with open, generic problems:

1. **Verified solvers**: a 2D Poisson equation with a known answer, and a small Navier-Stokes solver for the lid-driven cavity.
2. **Fair measurements**: CPU and GPU are timed only when they reach the same accuracy.
3. **A scheduler** that picks hardware under a rated-power budget and places jobs, judged against strong baselines, proven
   optima and a certified bound.

Results and limitations: [technical report](docs/TECHNICAL_REPORT.md) · [generated tables](reports/report.md) · [two-page case study](docs/CASE_STUDY.md)

> Independent research prototype by Akshat Jagdev, built with heavy AI assistance. Not affiliated with or endorsed by Ferrari, the
> FIA or any team. No car geometry, team data or aerodynamic results. Not a compliance tool.

## Recorded GPU results

The dashboard lets you choose Apple M1 or NVIDIA GTX 960 results. At 2047² and matched accuracy, the GTX 960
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
.venv/bin/python -m pytest -q                # about 15 seconds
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
For a free cloud GPU, use the [Kaggle notebook](notebooks/aerocompute_kaggle.ipynb) and its [instructions](KAGGLE_RUN.md). No Kaggle result has been recorded yet.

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
benchmark. The GTX measurements remain separate from the invented fleet inputs.

## Audit trail

Every run, including failures that Python can catch, is appended to `results/experiments.jsonl` with its parameters, environment, code commit when available, and a hash
of the previous record. The imported GTX records have no source commit; a valid chain verifies their internal consistency, not their provenance. A process killed by the system leaves no record. `verify` detects edits, reordering and deletions in the middle. It cannot detect someone rewriting the whole
file, or removing the newest lines unless the last hash was noted elsewhere (`reports/manifest.json` records it).

## More

[Study guide](docs/STUDY_GUIDE.md) · [Two-minute demo script](docs/DEMO_SCRIPT.md) · [Review handoff](HANDOVER.md)
