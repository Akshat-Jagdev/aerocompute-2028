# Technical report

AeroCompute 2028 · 22 December 2026 · measured on one Apple M1 MacBook Air (8 GB, 7-core GPU), on mains power for section 3's timing tables, on battery for the rest

The original sections below describe the M1 study. A separate Windows GTX 960 snapshot was added on
23 December; its [generated report](../reports/gtx960/report.md) is kept separate from the M1 tables.
At 2047² and the strict matched-accuracy target, the GTX solve is 711.85 ms versus 6,278.26 ms for the fastest
recorded iterative CPU: **8.82× [7.25, 9.32]**. Direct CPU DST still wins at **493.38 ms**.
The GTX source commit and exact CPU product name were not captured; see [provenance and run protocol](BENCHMARK_PROVENANCE.md).
This addition is recorded evidence, not an independent rerun on NVIDIA hardware.
A Kaggle Tesla T4 run with complete provenance followed the same day: see section 3a.

## Summary

From 2028 the F1 rules cap the rated thermal design power (TDP) of installed CFD processors at 125 kW and allow GPUs
([sources](REGULATION_RESEARCH.md)). I asked how to spend a budget like that without giving up accuracy.

1. **The GPU did not win on this machine.** At equal accuracy the M1 GPU was slower than the best CPU multigrid on grids up to
   1023², and tied at 2047² (1.01 times). At a looser target that float32 can reach alone, it won
   slightly on two grids (1.15 times at 511², 1.13 at 2047²) and lost on the other three.
2. **The algorithm mattered far more than the processor.** On the same CPU at 255², multigrid was 21 times faster than plain
   conjugate gradient in the same precision, and 39 times faster when multigrid also used float32. A direct sine-transform solver on the CPU beat the GPU's multigrid 5.2 times at 2047².
3. **Single precision alone was not accurate enough** at 1023² and 2047², and only just at 511². Correcting it with
   double-precision residuals fixed that.
4. **Runtimes measured one job at a time made bad plans.** With four CPU workers busy, large jobs ran about three times slower, so
   those plans finished 2.2 to 2.9 times later than predicted. Runtimes measured under load were within 3 to 17%.
5. **In a model with invented hardware**, with a large, divisible fleet, an accelerator pays off only when its speed-up exceeds its TDP ratio to the CPU, and
   the gain shrinks quickly when some work must stay on CPUs.

Items 1 to 4 are measurements. Item 5 is a model.

## 1. Method

**Equations.** The 2D Poisson equation with a manufactured exact solution, and steady 2D lid-driven cavity flow in
vorticity and stream-function form. Second-order finite differences on uniform grids.

**Equal accuracy.** The error left by the grid itself is the floor. Each solver uses the loosest power-of-ten tolerance that ends
within 1.05 times that floor, or, if none does, the fewest multigrid cycles that do. One that still misses is recorded as failed, not
timed. Every timed answer is checked.

**Timing.** Fifteen repeats in shuffled order after a warm-up, with GPU synchronisation and with copies to and from the GPU
included. I report medians, order-statistic 95% intervals, and bootstrap intervals for ratios. The benchmark ran in two
sessions.

**Solvers.** Conjugate gradient, geometric multigrid, float32 multigrid with float64 refinement, and a sine-transform direct
solver. CPU multigrid was run with both NumPy and PyTorch (four threads), and the faster one is the baseline.

**Scheduling.** Two separate decisions. *Inventory* chooses which processors to install under Σ TDP(CPU) + Y · Σ TDP(other) ≤ X.
*Dispatch* places jobs on them. A mixed-integer program picks the inventory, a local search refines it, and longest-job-first
dispatch places the work. When the hardware is already installed, a separate step first checks its total rating against the cap,
with idle devices counted, and then only schedules jobs. Baselines: CPU-only, first-in-first-out, greedy by speed per watt, the exact optimum on small cases, and
a lower bound that no schedule can beat.

## 2. Is the numerics right?

Poisson: observed order 2.06, 2.03, 2.01, 2.01 from 15² to 255² (theory: 2).

Cavity at Re = 100, extrapolated from 32, 64 and 128 cells:

| Quantity | This solver | Published spectral value | Observed order |
|---|---|---|---|
| Lowest u on the vertical centreline | −0.21403 | −0.21404 | 2.04 |
| Highest v on the horizontal centreline | 0.17957 | 0.17957 | 2.03 |
| Lowest v on the horizontal centreline | −0.25379 | −0.25380 | 2.03 |

At Re = 400 the largest differences from Ghia et al. (1982) are 0.0053 in u and 0.0035 in v, with lid speed 1. The estimated grid
uncertainty there is 1.4 to 2.0%. I had no spectral reference for Re = 400, so that case is less strongly validated.

## 3. CPU against GPU at equal accuracy

| Grid | Best CPU multigrid, ms | Best GPU multigrid, ms | GPU speed-up [95%] | CPU direct solver, ms |
|---|---|---|---|---|
| 127² | 1.46 | 8.85 | 0.17 [0.16, 0.17] | 0.30 |
| 255² | 5.29 | 15.79 | 0.33 [0.32, 0.35] | 1.04 |
| 511² | 27.73 | 35.36 | 0.78 [0.75, 0.82] | 4.35 |
| 1023² | 135.87 | 156.66 | 0.87 [0.86, 0.87] | 20.73 |
| 2047² | 639.02 | 632.88 | 1.01 [1.00, 1.01] | 122.28 |

Between the last two sessions, 42 of 43 cases changed by 5% or less. **The 511² GPU figure is the least certain**: the corrected solve
jumped between about 29 and 44 ms within one session, and an earlier version of this table, which did not try fixed cycle counts, gave 0.62. The interval covers variation within one session only, so I call 2047² a
tie, not a win.

**Why no win?** One cycle at 2047² takes 46.5 ms on the GPU and 53.4 ms on the CPU, a ratio of 1.15. The double-precision step must
run on the CPU because the Apple GPU has no float64. It adds 17 ms per cycle to both, and copying adds about 4 ms for the GPU.
Small coarse grids also suit a GPU badly: a 63² cycle takes 1.0 ms on the GPU and 0.1 ms on the CPU.

**Precision.** At 1023² and 2047² float32 multigrid never met the target in 20 cycles, and stopping on the residual left 4.17 and
20.73 times the grid's own error. At 511² it met the target after 9 cycles, but the error wanders from cycle to cycle and some later
cycles miss it again, so I would not rely on it.

**Flow solver.** The 128-cell cavity in float32 took 2.2 s with NumPy and 5.0 s on the GPU: small grids and many steps.

**Float32 on both sides.** The table above includes double-precision correction on the CPU. To compare the processors in single
precision only, I used the CPU float64 answer as the reference and stopped every solver within 1e-4 of it (relative L2). Both sides
needed the same number of cycles and ended with the same error. Each case ran in six new processes, one at a time, in shuffled order.

| Grid | Fastest CPU float32, ms | GPU float32, ms | GPU speed-up [95%] | GPU copies, ms | First solve in a new process: CPU, GPU, ms |
|---|---|---|---|---|---|
| 127² | 1.42 | 9.23 | 0.15 [0.15, 0.16] | 0.79 | 1.56, 125 |
| 255² | 5.19 | 11.67 | 0.44 [0.40, 0.49] | 0.91 | 5.41, 133 |
| 511² | 18.57 | 16.12 | 1.15 [1.14, 1.17] | 1.04 | 18.9, 143 |
| 1023² | 63.24 | 69.76 | 0.91 [0.90, 0.92] | 2.99 | 75.4, 189 |
| 2047² | 317.33 | 279.73 | 1.13 [1.13, 1.14] | 8.71 | 332, 431 |

GPU times include copies. Four sessions, two on battery and two on mains, agreed to within 2.3%. **Warm-up decides short runs**: from a cold start
the GPU needs about 4 solves at 2047², and about 50 at 511², before it is ahead. The loss at 1023² repeated every time. Part of it is the baseline:
PyTorch overtakes NumPy on the CPU at that size, and the GPU still beats NumPy there. The rest is unexplained.
This target is loose: at 2047² it is nearly 80 times the grid's own error, so it does not replace the table above.

The direct solver works only for constant coefficients on a simple box, so it cannot replace multigrid in general. It is included
because leaving out the strongest baseline would flatter the GPU.

## 3a. Tesla T4 on Kaggle, with complete provenance

23 December 2026, run `20261223T094853Z`, unmodified commit `989f07d`. Intel Xeon at 2.00 GHz (4 logical CPUs, 2 PyTorch threads by default), one Tesla T4,
driver 580.178.04, PyTorch 2.11.0+cu130. All 51 tests, both reference studies and the CUDA checks against the CPU float64 answer passed before timing.
No CPU steal was recorded. [Full summary](../reports/kaggle-20261223T094853Z/summary.md).

| Grid | Best iterative CPU, ms | Best GPU, ms | GPU speed-up [95%] | CPU direct solver, ms | GPU against direct [95%] |
|---|---|---|---|---|---|
| 127² | 5.24 | 12.14 | 0.43 [0.37, 0.44] | 1.16 | 0.10 [0.08, 0.10] |
| 255² | 18.00 | 22.43 | 0.80 [0.68, 0.97] | 4.44 | 0.20 [0.15, 0.24] |
| 511² | 91.26 | 37.04 | 2.46 [2.33, 3.87] | 19.17 | 0.52 [0.44, 0.64] |
| 1023² | 797.48 | 76.33 | 10.45 [9.93, 11.39] | 69.60 | 0.91 [0.80, 1.07] |
| 2047² | 2,610.18 | 281.62 | 9.27 [9.17, 9.33] | 359.76 | 1.28 [1.25, 1.31] |
| 4095² | 19,771.44 | 1,197.21 | 16.51 [16.42, 16.60] | 1,844.61 | 1.54 [1.53, 1.56] |

**CPU threads.** With all 4 threads the 2047² speed-up falls to **8.84 [8.62, 9.08]**, which is the figure to quote. 4095² was not repeated with 4 threads.

**Direct solver.** This is the first recorded case where the GPU finished before it. The project runs the sine transform on one CPU thread, and a
multi-threaded version was not measured, so this does not show that the GPU beats the best CPU method.

**Precision decides the result.** The winning GPU solver uses float64 throughout. Float32 with float64 correction on the host was only 2.03 times faster on the GPU than
on the CPU at 2047², because one host step takes 99 ms against 12 ms for the GPU cycle. Float32 alone missed the target from 1023² upwards on every backend.

**Loose float32 target.** At 2047², 7.86 [7.62, 8.27] warm and 1.88 [1.85, 1.94] for the first solve in a new process. This is a different, easier target.

**Real schedules.** GPU only finished the batch in 9.41 s, the best hybrid plan in 12.16 s and the best CPU-only plan in 14.77 s. Unlike on the M1, the GPU helped, and sharing
the work with the CPUs was worse than leaving them out. Plans from one-at-a-time timings that used CPU workers were again 2.3 to 3.0 times too optimistic. With four
workers a 127² job slowed 8.95 times; the cause was not investigated.

**Repeatability.** An earlier, partial session on another T4 gave 2.6 at 511² and 10.0 at 1023². It is known only from its printed output and is not in the log.
2047² and 4095² were measured in one session.

## 4. Schedules executed on the machine

A batch of Poisson jobs ran on four CPU workers and the GPU, five rounds per plan.

| Plan | Predicted, s | Measured, s |
|---|---|---|
| CPU only, runtimes measured alone | 1.24 | 3.56 |
| CPU only, runtimes measured under load | 3.52 | 3.62 |
| CPU and GPU, first-in-first-out | 1.64 | 3.66 |
| CPU and GPU, longest first, measured alone | 1.24 | 3.58 |
| CPU and GPU, longest first, measured under load | 3.14 | 3.69 |
| GPU only | 4.91 | 4.92 |

**Adding the GPU, or a better dispatch rule, brought no useful gain here.** Better runtimes improved the prediction, not the
finish time.

The likely cause is shared memory bandwidth. With four CPU workers, a 127² job slowed 1.18 times and a 2047² job 3.09 times.
Small jobs fit in cache and large ones do not. This is strong evidence, not proof, because I read no hardware counters.

## 5. Scheduling model (invented hardware)

**Fixed hardware, scheduling only.** An installed fleet of 300 CPUs and 10 accelerators is rated 127 kW and is rejected before any
job is considered, because idle devices count. On 100 random small cases with the hardware fixed and within the cap:

| Scheduling | Median gap to optimum | 90th percentile | Worst |
|---|---|---|---|
| FIFO, first free device | 50.0% | 208.8% | 556.6% |
| Greedy, earliest finish | 0.0% | 11.8% | 58.1% |
| Optimised | 0.0% | 0.0% | 2.9% |

FIFO is a weak baseline because it ignores how fast each device is. Greedy is the fairer one. In the 125 kW example FIFO took 1.50
times as long as the optimised schedule, greedy took 1.25 times, and the optimised one reached the lower bound.

**Choosing hardware as well, against the proven optimum**, 100 random small cases not used while writing the local search:

| Policy | Median gap | 90th percentile | Worst | Infeasible |
|---|---|---|---|---|
| CPU only | 42.1% | 135.2% | 334.7% | 0 |
| FIFO | 94.1% | 308.8% | 522.9% | 5 |
| Greedy per watt | 31.3% | 113.0% | 281.2% | 5 |
| Optimised | 0.0% | 29.8% | 98.2% | 0 |
| Optimised + local search | 0.0% | 1.5% | 25.0% | 0 |

**At 125 kW**, with an invented 700 W accelerator and 400 W CPU, the gain over the CPU-only fleet with the highest steady rate was:

| Accelerator speed-up | All work can use it | 10% stays on CPUs | 50% stays on CPUs |
|---|---|---|---|
| 1.5 | 1.00 | 1.00 | 1.00 |
| 3 | 1.77 | 1.62 | 1.30 |
| 10 | 5.91 | 3.25 | 1.62 |

Break-even is 700 / 400 = 1.75. In the included 125 kW example, CPU-only already reaches the lower bound, so the optimiser gains
nothing. The local search did not help at this scale either.

I do not headline gains over greedy. Some are above 200 times, but only because greedy leaves almost no CPUs for CPU-only work.

That fleet is a strong baseline, not a proven optimum for a finite batch. The 1.75 rule needs many devices and many jobs: with a few
of each, a slower accelerator can still help by running a job that would otherwise wait.

**Wrong estimates.** With large runtime errors (sigma 0.6), a fixed plan took 14,020 s. Letting devices of one type share a queue
took 11,171 s. With perfect estimates both took 4,800 s. Part of the increase is not a planning failure: this noise also makes the
average job about 20% longer.

## 6. Limitations

* **Limited hardware coverage.** One M1 laptop, one Windows PC with a GTX 960 and one shared cloud host with a Tesla T4, an older data-centre GPU. None represents current data-centre hardware.
* **Incomplete GTX 960 provenance and coverage.** Its CUDA timing is recorded, but the exact source commit and CPU model are missing. Its log has no convergence/reference-validation study or live scheduling runs.
* **Laptop conditions.** All sessions ran on one day. Battery and mains gave the same picture. At 2047² and full accuracy the GPU's
  1.01 to 1.02 is too small to call a useful win. Temperature and clock speed were not recorded.
* **Power and energy are unavailable.** TDP is a rating, not consumption, and is never converted.
* **Small, simple physics.** 2D, laminar, uniform grids. Production CFD is 3D and turbulent, on irregular meshes.
* **Not the fastest possible code.** NumPy and PyTorch, not hand-tuned C++, Metal or CUDA. Better GPU kernels could change section 3.
* **The model omits** networks, multi-device jobs, queues over time, failures, and memory contention between jobs. Section 4 shows
  that contention matters.
* **Rules.** Only the form of one TDP inequality is used. This is not a compliance tool.

## 7. Next experiment

Run the direct sine-transform solver with several CPU threads, repeat 4095² with all CPU threads, and repeat the T4 run in a second full session. Then the
comparison with the strongest CPU method would be fair at every size. Keep measured timings separate from the invented fleet: the recorded ratios
do not establish the hardware ratings or workload behaviour needed to substitute them into section 5.

## Reproduce

See the [README](../README.md). Data: `results/experiments.jsonl`, with all tables in `reports/report.md` and `reports/benchmarks.csv`.
