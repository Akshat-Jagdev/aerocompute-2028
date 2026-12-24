# Study guide: defend every claim yourself

Work through one section a day. You own a section when you can answer its questions aloud without notes.
Do the exercises: they are what turns "the AI wrote it" into "I understand it".

## 1. The equation (solver.py)

We solve the **Poisson equation**, −∇²u = f, on a square with known edge values. Incompressible flow solvers need
one like it, for pressure or for the stream function, at every time step, and it often dominates their run time.

**Finite differences.** Replace the second derivative by neighbours: 4u(i,j) − up − down − left − right = h²f.
A Taylor expansion shows the error shrinks as h². Halve the spacing and the error drops by four.

**Manufactured solution.** Choose the answer first (`sin(3πx)·sin(2πy) + xy`), work out the f that produces it, then
check that the solver returns it. If the measured order is near 2, the discretisation is coded correctly.

**Two different errors.**
* *Discretisation error*: the grid is too coarse. More iterations never fix it.
* *Algebraic error*: the solver stopped early. The residual tracks it.

* Q: Your residual is 1e-10. Is the answer right to ten digits? *(No. The grid error remains. A test shows this.)*
* Q: Why stop at 1.05 times the grid's best error? *(Going further costs time without a better answer.)*
* Exercise: change the 13 in `problem()` to 12, run `python -m aerocompute converge`, and explain what the order does.

## 2. The solvers

| Method | Idea | Work for N unknowns |
|---|---|---|
| Jacobi | Average the neighbours, repeat | about N² |
| Conjugate gradient | Best step in a growing search space | about N^1.5 |
| Multigrid | Fix smooth error on coarser grids, where it is cheap | about N |
| Sine transform (DST) | The equation is diagonal in sine waves | N log N, but only on simple boxes |

**Multigrid in one minute.** Jacobi removes jagged error quickly and smooth error slowly. Smooth error looks jagged on a
coarser grid. So: smooth, move the residual to a coarser grid, solve there the same way, bring the correction back, smooth
again. That is a V-cycle. Here each cycle cuts the residual about sixfold *whatever the grid size*. That is the property
to remember.

* Q: Why damp Jacobi with 0.8? *(Undamped Jacobi barely reduces the most jagged error.)*
* Q: Why multiply by 4 when moving to the coarse grid? *(The stencil is scaled by h², and h doubles.)*
* Q: The DST wins. Why bother with multigrid? *(DST needs a box and constant coefficients. Real flow problems have neither.)*
* Exercise: set `OMEGA = 1.0` and look at the number of cycles.

## 3. Precision

Float32 carries about 7 digits, float64 about 16. The Apple GPU has no float64. As the grid grows, rounding error is
amplified, so float32 alone stops reaching the accuracy the grid could give.

**Iterative refinement**: compute the residual in float64 on the CPU, solve for the *correction* in float32 on the GPU,
add it in float64, repeat. The correction only needs a few right digits, because the next round fixes the rest.

* Q: Why scale the residual before converting it? *(To keep the float32 problem near size one.)*
* Q: What does it cost? *(One round trip between CPU and GPU per cycle.)*

## 4. The flow solver (cavity.py)

A square box of fluid whose lid slides sideways. The incompressible **Navier-Stokes equations** describe it, and the
**Reynolds number** (speed × size / viscosity) sets the flow. Taking the curl removes pressure and leaves two unknowns:

* vorticity ω, how fast the fluid spins, which is carried along and spreads out
* stream function ψ, with −∇²ψ = ω, which gives the velocity and keeps the flow divergence-free automatically

Each step: solve for ψ, set wall vorticity from the no-slip condition (Thom's formula), advance ω in time.

**Stability.** An explicit step must be small: below about h²·Re/4. Doubling the grid needs four times the steps.

**Three-grid check.** From grids of 32, 64 and 128 cells, compute the observed order, extrapolate to zero spacing
(Richardson) and give an error band (GCI). The extrapolated values are compared with a published spectral solution.

* Q: Is this CFD? *(Yes: small, two-dimensional, laminar and steady. It is far from a car: no turbulence model, no real geometry, no 3D.)*
* Q: Why do you disagree with Ghia's famous table at Re = 100? *(My result converges to the later spectral values, not to the 1982 number.)*
* Exercise: double the time-step factor 0.8 in `solve()` and watch what happens. Explain it.

## 5. GPU computing

* A GPU has many simple cores. It wins when there is a lot of identical work, and each launch has a fixed cost.
* Multigrid's coarse grids are tiny, so a GPU spends time launching work rather than doing it.
* GPU calls return *before* the work is done. Timing without waiting (synchronising) measures nothing.
* The first call is slower because kernels are compiled. It is recorded separately.
* Medians and intervals are used because run times are skewed. The order of runs is shuffled so that heat or background
  load hits every method alike.

* Q: Why not report the raw stencil speed? *(It ignores accuracy, convergence and transfers. It is logged, but labelled as a kernel rate.)*
* Q: The GPU is 1.13 times faster at 2047² in float32. When is that worth it? *(After about 4 solves. The first one pays for shader compilation.)*
* Q: What did the GTX 960 change? *(At 2047² and strict matched accuracy it is 8.82 times faster than the fastest recorded iterative CPU method, but CPU DST is still faster: 493.38 versus 711.85 ms. These results are from a different host than the M1.)*
* Q: Can we reproduce that Windows run exactly? *(Not from its metadata alone: the source commit and exact CPU product name are missing. A new run must capture both; see the [run protocol](BENCHMARK_PROVENANCE.md).)*
* Q: What did the Tesla T4 run add? *(Complete provenance, and a GPU win over iterative CPU solvers from 511² up: 8.84 times at 2047² with all CPU threads. Small grids still lose.)*
* Q: Did the T4 beat the best CPU method? *(Not shown. It finished 1.28 times sooner than the direct solver at 2047², but that solver used one CPU thread.)*
* Q: Why did float64 win on the T4 when float32 cycles are faster? *(Float32 needs a float64 correction on the host every cycle: about 99 ms of CPU work against 12 ms for the GPU cycle at 2047². Pure float64 stays on the GPU.)*
* Exercise: explain why the 8.82× strict-accuracy ratio and 8.19× warm float32 ratio answer different questions. Then explain why neither establishes an energy saving.

## 6. Memory contention

One core working alone gets all the memory bandwidth. Four cores share it. If the data fits in cache, they do not notice.
If not, each slows down. This is the likely reason why plans built from one-at-a-time timings were badly wrong. Slower cores and heat
were not ruled out.

* Q: Is it memory or slower cores? *(Probably memory. Small in-cache jobs on the same four workers barely slowed down. It is strong evidence, not proof: no hardware counters were read.)*

## 7. The scheduler (scheduler.py)

**Budget:** Σ TDP(CPU) + Y · Σ TDP(other) ≤ X, counted over installed hardware.
**Objective:** finish a fixed batch as early as possible.

1. *Inventory*: a mixed-integer linear program (MILP) picks whole numbers of devices to maximise the steady rate of work.
2. *Local search*: tries small swaps on the real batch, because a steady rate is a loose model for few jobs.
3. *Dispatch*: longest job first, each to the device that would finish it earliest.

**Hardware already installed?** `check_inventory` adds up the ratings and never looks at the jobs, so an idle device over the cap
still fails. `schedule_installed` then keeps the hardware fixed: it splits job types between device types with a small MILP, and
moves or swaps jobs off the last device to finish until nothing improves.

* Q: Why does FIFO look so bad? *(It takes the first free device, however slow. Greedy earliest-finish is the fairer baseline.)*

**Lower bound.** Any schedule finishing in time T achieves rate 1/T. The MILP gives the best possible rate, so no
schedule can beat 1/rate. That turns "looks good" into "at most this far from perfect".
**Exact baseline.** For small cases one MILP finds the true optimum. Brute force confirms it in the tests.

* Q: When is a GPU worth nominating? *(In a large fleet with many jobs: only if its speed-up exceeds its TDP ratio to the CPU, and enough of the work can use it. With few devices, a slower accelerator can still help by running a job that would otherwise wait.)*
* Q: Your optimiser beats greedy by 100x in some cells. Impressive? *(No. Greedy bought one CPU for all the CPU-only work. The fair comparison is a CPU-only fleet chosen for the highest rate.)*
* Q: Does 125 kW mean 125 kW from the wall? *(No. It is the sum of datasheet ratings.)*
* Exercise: change `y` to 1.5 in a config file, predict the change in the mix, then run it.

## 8. The v1.0 workloads and dispatch (elliptic.py, workloads.py, runtime.py)

Read the [technical note](TECHNICAL_NOTE.md) first, then answer these without looking:

* **Why harmonic or midpoint coefficients at faces?** Flux leaves one cell and enters the next, so both must use the same face value. That keeps the matrix symmetric. Here k is smooth, so its midpoint value is second-order accurate.
* **Why does PCG need symmetry and positive definiteness?** It minimises an energy that only exists for such matrices. That is why non-symmetric matrices are rejected.
* **Why does PETSc need 6 iterations and Jacobi-PCG 257?** Multigrid removes slow, smooth errors on coarser grids. Jacobi only sees each unknown's neighbours. Multigrid pays with an expensive set-up.
* **Why can float32 stall?** Its rounding error is about 6e-8 and is amplified by the matrix's condition number.
* **What does the 90% interval mean?** With 19 calibration ratios, a new batch falls between the smallest and largest with probability 18/20, *if* batch and machine behave as they did in calibration.
* **Then why did it hold only 10 of 20 times?** The assumption broke: most misses were late finishes, so the machine had probably slowed since calibration. The mathematics is right; the condition was not met.
* **What did the review find in the first design?** It calibrated on single runs but scored medians of three, so the two were never comparable.

## 9. Words to use carefully

| Say | Do not say |
|---|---|
| "rated TDP budget" | "power consumption", "energy saving" |
| "modelled, on invented hardware" | "would save a team X" |
| "built with heavy AI assistance; I can explain and change it" | "I wrote every line" |
| "a small 2D laminar flow solver" | "an F1 CFD code" |
| "8.84 times faster than the best iterative CPU solver at 2047², on one Tesla T4 host" | "GPUs are 9 times faster for CFD" |
| "CUDA timing recorded on GTX 960; source provenance incomplete" | "validated on all NVIDIA GPUs" |
