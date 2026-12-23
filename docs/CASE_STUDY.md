# Case study: choosing compute when rated power is the limit

Akshat Jagdev · December 2026 · independent project, not affiliated with Ferrari, any team or the FIA

## Why this regulation

From 2028 the published F1 rules allow GPUs for aerodynamic simulation and cap the combined *rated* power of the installed processors
at 125 kW ([references](REGULATION_RESEARCH.md)). In 2027 the limit is on core-hours used. From 2028 an idle processor takes up as
much budget as a busy one, so choosing hardware becomes an engineering decision that is slow to reverse.

## The question

**When is a GPU worth its share of a rated-power budget, if every answer must be equally accurate?**

## What I built

* A Poisson solver with a known exact answer and a small Navier-Stokes solver (lid-driven cavity).
* A benchmark that times CPU and GPU only when both reach the same accuracy, and records failures.
* A scheduler that picks hardware under a rated-power budget, compared with simple rules, exact optima and a lower bound.
* A separate check that rejects installed hardware over the cap, even if the extra devices sit idle.
* A dashboard and a tamper-evident log of every run.

## What I measured (Apple M1 laptop)

| Question | Result |
|---|---|
| Is the flow solver right? | Extrapolated peak velocities agree with a published spectral solution to within 0.00001 at Re = 100 |
| Did the GPU win at equal accuracy? | **No.** Slower up to 1023², tied at 2047² (1.01 times) |
| And in single precision only? | Mixed. At a looser shared target the GPU won slightly at 511² (1.15 times) and 2047² (1.13 times), and lost at 127², 255² and 1023². A cold start cancels the win for short runs |
| What did help? | The algorithm: multigrid was 21 times faster than conjugate gradient on the same CPU at 255², both in double precision |
| Is single precision enough? | Not at 1023² or 2047², and only just at 511², unless corrected with double-precision residuals |
| Did the schedules run as planned? | Not when planned from jobs timed alone: they took 2.2 to 2.9 times longer. Timing jobs under load cut the error to 3 to 17% |
| Did adding the GPU to the CPU speed up the batch? | No measurable benefit |

In a separate **model of a large fleet with invented hardware**, a 700 W accelerator had to be more than 1.75 times faster than a 400 W CPU to be worth
installing. With a tenfold speed-up, keeping 10% of the work on CPUs cut the gain from 5.9 to 3.3 times.

## What I learned

1. Fix the accuracy first. A raw GPU speed figure would have hidden both the precision failure and how small any win was.
2. Try a better algorithm before better hardware.
3. Time jobs under realistic load. My first schedules looked excellent on paper and were wrong by almost three times.
4. A strong baseline protects you from yourself. My optimiser "beat" a greedy rule by more than 200 times in some cases, which only
   showed that the greedy rule was poor. Against a well-chosen CPU-only fleet, the gain was sometimes zero.

## Who did what

I chose the problem, the regulation and the constraints: equal accuracy, no team data and no invented results. **AI assistants
(Claude) did most of the research, code, tests and drafting.** I am working through a study guide so that I can explain and change
each part, and I expect to be questioned on it.

## NVIDIA update, 23 December

A separate Windows GTX 960 log now records an **8.82×** gain over the fastest recorded iterative CPU method at 2047²
and matched accuracy (711.85 versus 6,278.26 ms). Direct CPU DST is faster still at **493.38 ms**. This reinforces the
lesson to choose the algorithm before the hardware. The Windows log lacks an exact source commit and CPU product name;
see the [evidence limits](BENCHMARK_PROVENANCE.md) and [GTX tables](../reports/gtx960/report.md).

A second run on a cloud **Tesla T4** closes those gaps: exact commit, machine and commands are recorded, and all accuracy checks passed first. At 2047² the GPU was
**8.84×** as fast as the fastest iterative CPU method using all four CPU threads. It also finished 1.28× sooner than the direct solver, but that solver ran on one
thread, so this is not yet a win over the best CPU method. Below 511² the GPU lost. [Summary](../reports/kaggle-20261223T094853Z/summary.md).

## Not shown

* No NVIDIA convergence/reference-validation study or live scheduling measurement in the supplied GTX log.
* No energy or power measurement.
* No 3D, turbulent or vehicle flow, and no claim about any team's systems or about FIA compliance.

**Next:** test a multi-threaded direct CPU solver and repeat the Tesla T4 run in a second full session.
Details: [technical report](TECHNICAL_REPORT.md). Newer 3D, sparse-matrix and dispatch results: [technical note](TECHNICAL_NOTE.md).
