# Technical report

AeroCompute 2028 · 22 December 2026 · measured on one Apple M1 MacBook Air (8 GB, 7-core GPU), on battery power, then repeated on mains

## Summary

From 2028 the F1 rules cap the rated thermal design power (TDP) of installed CFD processors at 125 kW and allow GPUs
([sources](REGULATION_RESEARCH.md)). I asked how to spend a budget like that without giving up accuracy.

1. **The GPU did not win on this machine.** At equal accuracy the M1 GPU was slower than the best CPU multigrid on grids up to
   1023², and tied at 2047² (1.01 times, 95% interval 1.00 to 1.02). At a looser target that float32 can reach alone, it won
   slightly on two grids (1.17 times at 511², 1.11 at 2047²) and lost on the other three.
2. **The algorithm mattered far more than the processor.** On the same CPU at 255², multigrid was 39 times faster than plain
   conjugate gradient. A direct sine-transform solver on the CPU beat the GPU's multigrid 5.1 times at 2047².
3. **Single precision alone was not accurate enough** from 511² upwards. Correcting it with double-precision residuals fixed that.
4. **Runtimes measured one job at a time made bad plans.** With four CPU workers busy, large jobs ran about three times slower, so
   those plans finished 2.2 to 2.9 times later than predicted. Runtimes measured under load were within 3 to 17%.
5. **In a model with invented hardware**, an accelerator pays off only when its speed-up exceeds its TDP ratio to the CPU, and
   the gain shrinks quickly when some work must stay on CPUs.

Items 1 to 4 are measurements. Item 5 is a model.

## 1. Method

**Equations.** The 2D Poisson equation with a manufactured exact solution, and steady 2D lid-driven cavity flow in
vorticity and stream-function form. Second-order finite differences on uniform grids.

**Equal accuracy.** The error left by the grid itself is the floor. Each solver uses the loosest power-of-ten tolerance that ends
within 1.05 times that floor. One that cannot is recorded as failed, not timed.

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
| 127² | 1.44 | 8.78 | 0.16 [0.16, 0.17] | 0.31 |
| 255² | 5.27 | 15.61 | 0.34 [0.32, 0.35] | 1.04 |
| 511² | 26.99 | 43.51 | 0.62 [0.61, 0.63] | 4.41 |
| 1023² | 135.01 | 152.57 | 0.88 [0.87, 0.90] | 20.68 |
| 2047² | 633.88 | 629.46 | 1.01 [1.00, 1.02] | 122.78 |

Between sessions, 38 of 40 cases changed by 5% or less. The interval covers variation within one session only, so I call 2047² a
tie, not a win.

**Why no win?** One cycle at 2047² takes 46.5 ms on the GPU and 53.4 ms on the CPU, a ratio of 1.15. The double-precision step must
run on the CPU because the Apple GPU has no float64. It adds 17 ms per cycle to both, and copying adds about 4 ms for the GPU.
Small coarse grids also suit a GPU badly: a 63² cycle takes 1.0 ms on the GPU and 0.1 ms on the CPU.

**Precision.** Float32 multigrid ended at 1.06, 4.17 and 20.73 times the grid's own error at 511², 1023² and 2047², on every backend.
The 511² failure is marginal, and the error wanders from cycle to cycle once the residual stalls. The larger ones are clear.

**Flow solver.** The 128-cell cavity in float32 took 2.2 s with NumPy and 5.0 s on the GPU: small grids and many steps.

**Float32 on both sides.** The table above includes double-precision correction on the CPU. To compare the processors in single
precision only, I used the CPU float64 answer as the reference and stopped every solver within 1e-4 of it (relative L2). Both sides
needed the same number of cycles and ended with the same error. Each case ran in six new processes, one at a time, in shuffled order.

| Grid | Fastest CPU float32, ms | GPU float32, ms | GPU speed-up [95%] | GPU copies, ms | First solve in a new process: CPU, GPU, ms |
|---|---|---|---|---|---|
| 127² | 1.43 | 9.09 | 0.16 [0.15, 0.16] | 0.87 | 1.6, 124 |
| 255² | 5.21 | 11.81 | 0.44 [0.39, 0.50] | 0.86 | 5.5, 131 |
| 511² | 18.58 | 15.88 | 1.17 [1.16, 1.18] | 1.06 | 19, 142 |
| 1023² | 62.83 | 70.07 | 0.90 [0.89, 0.91] | 3.12 | 75, 187 |
| 2047² | 316.03 | 284.96 | 1.11 [1.11, 1.11] | 9.65 | 331, 410 |

GPU times include copies. A second session gave the same speed-ups to within 1%. **Warm-up decides short runs**: from a cold start
the GPU needs about 4 solves at 2047², and about 47 at 511², before it is ahead. The loss at 1023² repeated and I cannot explain it.
This target is loose: at 2047² it is about 75 times the grid's own error, so it does not replace the table above.

The direct solver works only for constant coefficients on a simple box, so it cannot replace multigrid in general. It is included
because leaving out the strongest baseline would flatter the GPU.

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

**At 125 kW**, with an invented 700 W accelerator and 400 W CPU, the gain over the best CPU-only fleet was:

| Accelerator speed-up | All work can use it | 10% stays on CPUs | 50% stays on CPUs |
|---|---|---|---|
| 1.5 | 1.00 | 1.00 | 1.00 |
| 3 | 1.77 | 1.62 | 1.30 |
| 10 | 5.91 | 3.25 | 1.62 |

Break-even is 700 / 400 = 1.75. In the included 125 kW example, CPU-only already reaches the lower bound, so the optimiser gains
nothing. The local search did not help at this scale either.

I do not headline gains over greedy. Some are above 200 times, but only because greedy leaves almost no CPUs for CPU-only work.

**Wrong estimates.** With large runtime errors (sigma 0.6), a fixed plan took 14,251 s, and choosing a device as each job came up
took 11,976 s. With perfect estimates both took 4,800 s. Part of the increase is not a planning failure: this noise also makes the
average job about 20% longer.

## 6. Limitations

* **One small machine with shared memory.** Nothing here predicts a data-centre GPU, which has float64 and its own fast memory.
* **CUDA is written but untested.** I had no NVIDIA hardware.
* **Laptop conditions.** The tables come from battery sessions. One repeat on mains power the same day (`results/mains.jsonl`) gave
  0.17, 0.34, 0.61, 0.87 and 1.02 at full accuracy, and 0.16, 0.45, 1.17, 0.90 and 1.12 in float32 only. The 2047² result at full
  accuracy was 1.02 [1.01, 1.03] there, still too small to call a useful win. Temperature and clock speed were not recorded.
* **Power and energy are unavailable.** TDP is a rating, not consumption, and is never converted.
* **Small, simple physics.** 2D, laminar, uniform grids. Production CFD is 3D and turbulent, on irregular meshes.
* **Not the fastest possible code.** NumPy and PyTorch, not hand-tuned C++, Metal or CUDA. Better GPU kernels could change section 3.
* **The model omits** networks, multi-device jobs, queues over time, failures, and memory contention between jobs. Section 4 shows
  that contention matters.
* **Rules.** Only the form of one TDP inequality is used. This is not a compliance tool.

## 7. Next experiment

Run the same commands on one NVIDIA GPU with float64. That removes the two limits identified above, host-side double precision and
shared memory, and replaces the invented speed-up in section 5 with a measured one. The result that would change my mind: a speed-up
at equal accuracy below the device's TDP ratio to its host CPU.

## Reproduce

See the [README](../README.md). Data: `results/experiments.jsonl`, with all tables in `reports/report.md` and `reports/benchmarks.csv`.
