# HANDOVER

**Owner:** Claude Code, 24 December 2026: v1.0 candidate on local branch `v1-candidate`. Codex's branch `codex-improvements` (to 085c52b) is reviewed and merged; Codex holds no files.
**Next:** Akshat approves a push, then runs the second T4 session with the pinned notebook (`KAGGLE_RUN.md`). Then import the ZIP and update claims.
**Rule from Akshat:** commit after every file save. Do not push, publish or send anything without Akshat's approval.

## v1.0 candidate — 23 December 2026

New: `elliptic.py`, `workloads.py`, `petsc*.py` (3D diffusion, thermal1, PETSc baseline), `placement.py` and `runtime.py` (measured dispatch), `claims.py`, `doctor.py`, `schemas/`, CI, Linux lock.
Evidence: `results/m1-v1b.jsonl` (83 records, head 26f02dc23f6a) and, for the 2047² benchmark only, `results/m1-v1.jsonl` (85 records, head 585b7c053eaf). `docs/claims.json` (25), `docs/EVIDENCE.md`. Older logs are unchanged.
121 tests pass on the M1. Not run: second T4 session, threaded direct solver on T4, Linux lock, CI. Nothing pushed. Start with `docs/TECHNICAL_NOTE.md`.

| Codex finding on a4c2dd7 | Answer |
|---|---|
| 1. Interval compared single runs with medians | Redesigned and remeasured. It still missed its aim (16 and 10 of 20); reported |
| 2. Solo-timing plan never executed | Now executed. Old figure withdrawn |
| 3, 7, 10 to 13. Eligibility, tiny numbers, log newline, non-finite results, device counts, timeout | Fixed, with tests |
| 4. Notebook has no source commit | Pinned as the last step before the push |
| 5. Many right-hand sides inferred | Reworded: solve only, reuse not measured |
| 6, 8. Best checkpoint, convergence and PETSc residual | Recorded, remeasured |
| 9. Claims incomplete | Orders derived from errors; 25 selected claims, described as such |
| 14. CI does not prove PETSc ran | Assertion added. CI itself has never run |

## State

Phases 0 to 5 are done on the available hardware. 51 tests pass after integrating the GTX snapshot. All three logs verify. Local commits only, no push or publication.
The original starter repository is the first commit.

| Success criterion | Result |
|---|---|
| Observed order close to 2, checked against an exact solution | Met |
| Flow solver agrees with a published reference | Met at Re = 100. Re = 400 only against the 1982 tables |
| CPU and GPU timed at equal accuracy, twice | Repeated on Apple M1; separate GTX 960 timing snapshot added, with incomplete source provenance |
| Scheduler compared with exact optima and a lower bound | Met, on invented devices |
| Schedules executed for real | Met on one laptop |
| Measured power or energy | Unavailable: no validated instrument |

Changed after the first review (22 December): five fixes (optimiser scaling, dashboard crash, newest-record order, logging of crashed
commands, unused code), a cap check for installed hardware, scheduling on fixed hardware, and a float32 CPU against MPS benchmark.
The scaling fix changed some modelled fleet results slightly. The study was rerun and the documents updated.

## Kaggle benchmark notebook — 23 December 2026

**Run `20261223T094853Z` is imported** (Tesla T4, 59 minutes, every stage ok, gate open, source clean): `results/kaggle-20261223T094853Z.jsonl`, `reports/kaggle-20261223T094853Z/`.
Checklist items 1 to 8 below were done, and README, technical report 3a, provenance, case study and study guide were updated. M1 and GTX files are unchanged.
Quote **8.84 [8.62, 9.08]** at 2047² (all CPU threads) against iterative CPU solvers. Do not claim a win over the best CPU method: `dst_direct` uses one thread.
Open: threaded direct solver, 4095² with all CPU threads, a second full session. The text below was written before the run.

| File | Purpose |
|---|---|
| `notebooks/aerocompute_kaggle.ipynb` | The run. Measures commit `989f07d07eb23e70b68a9deab501e02adfd943df` from public `main`, unpatched, so no push is needed |
| `KAGGLE_RUN.md` | Akshat's steps, offline fallback, how to save quota |
| `scripts/import_kaggle.py` | Adds a returned ZIP as `results/kaggle-<run>.jsonl` and `reports/kaggle-<run>/`; refuses to overwrite |
| `app.py`, one line | The dashboard lists any `results/kaggle-*.jsonl` |
| `notebooks/aerocompute-989f07d.bundle` | Offline source copy, ignored by Git |

**Akshat's steps:** import the notebook on Kaggle, choose a GPU (T4 if offered), internet on, *Save & Run All*, download the ZIP, return it.

**Order of work in the notebook:** source check, CUDA probe that runs real operations, tests, `detect`, `converge`, `cavity`, a small CUDA `bench`, CUDA against the
float64 direct answer, then a gate. Only if it opens: `bench` one grid at a time to 2047², `float32`, `kernel`, `profile`, a repeat with all CPU threads, `live`,
and 4095² if predicted time and memory allow.

**Expected in `aerocompute_kaggle_results.zip`, under one run folder:** `summary.md`, `experiments.jsonl`, `smoke.jsonl`, `threads.jsonl` (if run),
`comparison_strict.csv`, `comparison_float32.csv`, `report/`, `plot_time.png`, `plot_speedup.png`, `metadata.json`, `checks.json`, `stages.jsonl` (commands, exit codes,
time), `pytest.xml`, `reference_check.json`, `cuda_probe_1.json`, `packages_used.txt`, `nvidia_smi*.txt`, `gpu_telemetry.csv`, `git_status_before.txt` and `_after.txt`,
`source_diff.patch` (should be empty), `notebook_cells.py`, `logs/`, `manifest.json` (SHA-256 of each file).

**Checked on this Mac:** all 52 tests pass. The notebook ran from top to bottom twice in a reduced mode (Apple GPU in place of CUDA), and once with real settings, GitHub
blocked and a fake `nvidia-smi`: it used the bundle, tried the fallback PyTorch, blocked timing and still exported. A hung command is killed with its children. The importer
accepted a relabelled test ZIP once, refused a repeat, a quick check and altered files, and the dashboard opened the result. Those runs are not evidence and were not kept.

**Still needs Kaggle:** every CUDA path, the P100 fallback install, package installs in Kaggle's image, real telemetry, CPU steal and throttling readings, the 4095² estimate, `live` on
Linux, and total run time.

**Limits:** 4095² has 7 repeats and no published counterpart. `float32` is one command, so a timeout there loses that table only. Intervals cover one session. On a shared host, CPU steal is
recorded but cannot be removed. The manifest detects damage, not a forged ZIP.

**Review checklist after the ZIP returns**

1. `summary.md`: tests passed, gate open, source unchanged, no patches. Read every failed or skipped stage.
2. `cuda_probe_*.json`: which PyTorch was used, and on which GPU.
3. `checks.json` and `reference_check.json`: all CUDA answers within their limits.
4. `stages.jsonl`: CPU steal or throttling. If a benchmark stage shows more than a few percent, repeat the session before quoting it.
5. Compare the default-thread and all-thread CPU baselines. Quote the GPU against the faster one.
6. Import, open the dashboard, and check that `git status` shows only new files.
7. Then update README, report, case study and study guide. Quote strict and loose ratios separately, always with the direct CPU solver beside them. Keep M1 and GTX numbers as they are.
8. Do not feed any ratio into the invented fleet, and do not call it production CFD or energy efficiency.

## Completed integration checkpoint — 23 December 2026

Owner: Codex alone. User authorised integration and documentation after the snapshot review. Initial working tree was
clean at 81657f0. No Claude runtime or overlapping edits were used. Earlier review ownership and CUDA-unavailable
statements below are historical; this checkpoint describes the current state.

Imported unchanged from the reviewed Gmail archive: app.py, aerocompute/records.py, results/gtx960.jsonl and
reports/gtx960/{benchmarks.csv,manifest.json,report.md}. Source email 1a2a2097e8386240; attachment SHA256
6ba8856ed61678b71c9850573582b89c2170bba9befca011aa96b4b7908903ac, 334193 bytes.
The dashboard selects M1 or GTX results, and environment collection tolerates Windows without os.getloadavg.

Updated README.md, docs/TECHNICAL_REPORT.md, docs/CASE_STUDY.md, docs/STUDY_GUIDE.md and docs/DEMO_SCRIPT.md;
added docs/BENCHMARK_PROVENANCE.md with evidence limits, Windows run commands and an explanation exercise.
At strict matched accuracy and 2047², GTX multigrid is 711.85 ms versus 6278.26 ms for the fastest recorded
iterative CPU (8.82x, 95% interval 7.25–9.32); direct CPU DST is faster at 493.38 ms. The separate loose
float32 comparison is not interchangeable with that result. No source version or exact CPU model was invented
for the historical GTX run. No power, energy, production CFD or modelled fleet result was inferred from it.

Checks actually run on the integrated project: `.venv/bin/python -m pytest -q -p no:cacheprovider`:
**51 passed in 22.58 s**. All logs verify: experiments **223/dc2e085e922b**, mains **50/b43400695187**,
GTX **72/5f64d8037e0e**. GTX report regenerates exactly after universal newline decoding. All six imported
files match the attachment byte for byte. Local README/docs file links pass. Earlier isolated snapshot
Streamlit AppTest selected both machines with zero exceptions; no new hardware timing was run.
Edited source/docs pass git diff --check. The unchanged Windows artifacts retain CRLF and the generated
report's extra final blank line, which the default all-file whitespace check flags; these were preserved
with the original evidence rather than rewritten. A valid log chain establishes consistency, not source provenance.

Every saved project file was committed immediately under the local rule. Integration/documentation commits span
32d2535 through b4e7c79; this final checkpoint is committed immediately afterward. No push, publication, email,
source-metadata backfill or scheduler-model change. Usage telemetry unavailable; meaningful-milestone checkpoint saved.
Next owner: Akshat for study, or the operator of a future NVIDIA run for fresh evidence with complete metadata.

## Reproduce

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m aerocompute verify
.venv/bin/python -m aerocompute --log /tmp/review.jsonl converge
.venv/bin/python -m aerocompute --log /tmp/review.jsonl cavity
.venv/bin/python -m aerocompute --log /tmp/review.jsonl study
.venv/bin/python -m aerocompute --log /tmp/review.jsonl bench      # leave the machine idle
.venv/bin/python -m aerocompute --log /tmp/review.jsonl float32    # same
.venv/bin/python -m aerocompute --log /tmp/review.jsonl profile
.venv/bin/python -m aerocompute --log /tmp/review.jsonl live
```

Always pass `--log`, so the published log is not extended by accident.

## Claims to challenge, most important first

1. **"The M1 GPU ties at 2047²."** Is the CPU baseline fair (NumPy, or PyTorch with four threads)? Would a red-black or fused smoother
   change the result? It repeated on mains power at 1.02 [1.01, 1.03].
2. **"Equal accuracy."** Tolerances move in powers of ten, so some solvers do slightly more work than needed. Does a finer search
   change any ranking? See `calibrate` in `bench.py`.
3. **"Memory bandwidth explains the slowdown."** No hardware counters were read. The M1 has four fast and four slow cores, so
   scheduling onto slow cores or heat could contribute.
4. **"No schedule can beat the lower bound."** Check the argument in `lower_bound`, `scheduler.py`.
5. **"Local search is within 1.5% at the 90th percentile."** True for the random generator in `study.py`. Is that generator too easy?
6. **Regulation reading.** Check F4.10.8 and the 2029 inference against the FIA PDF, linked in `docs/REGULATION_RESEARCH.md`.
7. **Wording.** Does any document claim more than the log shows?

8. **Float32 pairs.** Why does the GPU lose at 1023² but win at 511² and 2047²? It repeated in four sessions and is only partly explained.
9. **`rebalance` in `scheduler.py`.** It was tuned on seeds 1 to 4 and 11, then reported on seed 99. Is that enough?

## Known risks

* M1 timing sessions were on one day, without temperature or clock data. Mains power (`results/mains.jsonl`) gave the same picture as battery. The separate Windows GTX snapshot lacks an exact source commit and CPU product name.
* The spectral values come from a 2025 paper quoting the 1998 one. The Ghia tables come from public transcriptions.
* The hash chain cannot detect a full rewrite of the log.
* Akshat must be able to explain the code before using this in an application.

## Decisions to keep unless there is evidence

* Never headline gains over the greedy rule. Compare with the rate-optimised CPU-only fleet.
* Keep measured and invented hardware separate.
* Never convert TDP into energy.

## Codex review

For each finding: severity, file and line, how to reproduce it, and the suggested fix. List what was checked and found correct too.

### Independent review checkpoint — 22 December 2026

Owner: Codex. Scope: review only; only HANDOVER.md is edited. Claude Code remains the next implementation owner. Review is still in progress.

* Initial working tree was clean (HEAD c6985bf). `.venv/bin/python -m pytest -q` aborted during collection at `tests/test_all.py:16`, importing PyTorch, exit 134. A standalone `.venv/bin/python -c 'import torch'` reproduced `bad err=11 in Xbyak::Error`. No test pass is claimed.
* `.venv/bin/python -m aerocompute verify` passed: 160 records, head 9731398db327. Verification is read-only. The separate mains log also verifies (50 records, b43400695187). `report.markdown(...) + "\n"` exactly equals reports/report.md.
* **High — duplicate job names silently fabricate a schedule.** `aerocompute/scheduler.py:200` overwrites earlier Job objects in `by_name`; `_check` (line 85) never rejects duplicate job names. Reproduce with one `Device('c','cpu',100,64,1)`, jobs `Job('x',1,1,{'c':100})` and `Job('x',1,1,{'c':1})`, then `schedule_installed(devices, {'c':1}, jobs, 100)`. Observed: lower bound 101 s, optimised 2 s, gap -98.02%; both assignments become 1 s. This does not refute the mathematical bound: the returned schedule has lost the original work. Fix: require unique job names at every public entry point or preserve job identities throughout dispatch/rebalance; independently validate job multiplicities and original durations.
* **High — invalid Y bypasses the installed cap.** `aerocompute/scheduler.py:66` validates the cap/counts but never Y; `weighted_tdp` at line 63 accepts negative and NaN weights. Reproduce with devices `Device('c','cpu',400,64,1)` and `Device('g','noncpu',700,64,1)`, counts `{'c':1,'g':1}`, cap 125, Y=-1. `check_inventory` returns -300 W; `schedule_installed(..., [Job('j',1,1,{'c':10,'g':1})], 125, -1)` succeeds with a 1 s schedule. Y=NaN makes `check_inventory` return NaN without rejecting the inventory. Fix: require finite positive Y and finite positive cap/ratings, centrally, before optimisation or inventory checks; add negative/NaN regressions. This does not affect the recorded Y=1 experiments.
* Read PDF pages 47, 64–65, 67–69 and 71 directly using PDFKit. F4.10.7 requires the FIA TDPL, issued each ADP, and FIA-selected values where necessary; F4.10.8 counts installed processors and explicitly lists X=125 kW, Y=1.0 for 2028 and 2030. The document's 2029 carry-forward interpretation is appropriately labelled as inference.

Next: finish adversarial valid-input scheduler checks, audit numerical prose and benchmark methodology, then record the final checked-correct/unchecked list here. Fresh GPU timing is currently blocked by PyTorch import; process inspection is also denied (`ps: operation not permitted`), so machine idleness cannot be established.

### Final independent review — 22 December 2026

Review complete within the limitations below. Codex made no implementation changes. The two **High** findings above remain open; the following findings are additional. Claude Code owns the fixes and subsequent reruns. None of the recorded study numbers was changed.

#### Additional findings

1. **Medium — the float32 benchmark validates only the last solve, not every timed answer.** `aerocompute/bench.py:182–196`, especially line 195; the “Every solve” statement is generated at `aerocompute/report.py:108`. `u` is overwritten on each first/warm solve; only the last answer contributes an error. Reproduce without hardware timing: replace `bench.float32_solve` in memory with a function returning the initial zero-interior array on its first two calls and the DST reference on the third; set `bench.time.perf_counter=lambda:0.0`; call `float32_launch('numpy',31,1,2)`. Observed actual errors `[1.0, 1.0, 0.0]`, returned error `0.0`. Thus an inaccurate cold or warm sample can enter the reported speed-up. This is a validation gap, not evidence that the stored MPS answers were wrong. Fix: compute and retain each answer's error outside its timed interval, reject any non-finite or over-target sample, and log the maximum across all first/warm solves.

2. **Medium — “single precision alone was not accurate enough from 511²” overstates the search.** `docs/TECHNICAL_REPORT.md:15`, `docs/CASE_STUDY.md:31`, and the explanation at `docs/TECHNICAL_REPORT.md:76`; calibration is `aerocompute/bench.py:60–77`. Reproduce with NumPy float32, `u0,b,exact=solver.problem(511)`, `floor=solver.l2_error(solver.dst_direct(u0,b),exact)`, then `solver.multigrid(be,u0,b,tol=1e-30,max_iter=9)[0]`. Observed total error / floor **1.02874**, within 1.05; cycles 10–15, 18 and 19 also meet the target in this run. The power-of-ten residual calibration still reports failure: the residual's minimum is at cycle 8, so merely refining the residual tolerance cannot select cycle 9. The code's carefully qualified “closest stopping point tried” is accurate; impossibility at 511² is not established. Fix: scope prose to the tested residual stopping rule; if claiming all reachable accuracy/work tradeoffs, inspect fixed-cycle answers too and rerun timing at the selected counts. No new CPU/MPS ranking is inferred here. At 1023², none of cycles 1–20 met the target in this check.

3. **Medium — “best CPU-only fleet” is a heuristic finite-batch baseline.** `aerocompute/scheduler.py:393–396`, `aerocompute/study.py:99`, `docs/TECHNICAL_REPORT.md:143`, and `docs/STUDY_GUIDE.md:114`. CPU-only uses the steady-rate MILP followed by LPT, without proving the finite-batch optimum. Reproduce with CPUs `Device('fast','cpu',100,64,1)` and `Device('slow','cpu',10,64,10)`, one `Job('one',1,1,{'fast':1,'slow':2})`, cap 100. `compare(...)["policies"]["cpu-only"]` selects ten slow CPUs and takes **2 s**; `exact(...)` selects the fast CPU and proves **1 s**. Fix: label it “rate-optimised CPU-only + LPT”, or establish a finite-batch CPU-only optimum/bound before calling it best. The sensitivity table's recorded ratios reproduce, and the separate illustrative 125 kW JSON really does have a CPU-only 3,600 s schedule reaching its bound; this counterexample does not overturn that example.

4. **Medium — the TDP-ratio break-even is not a universal nomination rule.** `docs/STUDY_GUIDE.md:113` states “Only if its speed-up exceeds its TDP ratio”. Reproduce with one available 400 W CPU and one available 700 W accelerator, cap 1,100 W, two jobs taking 10 s each on either device. CPU-only takes **20 s**, mixed hardware **10 s**, although accelerator speed-up 1 is below 1.75. Availability, indivisible jobs and eligibility can matter even below the steady-state efficiency threshold. Fix: restrict the 1.75 rule to the particular scalable fleet/steady-state assumptions in `study.fleet`, and teach finite-batch exceptions. The arithmetic 700/400=1.75 and the logged sensitivity cells are correct.

5. **Medium — the runtime-error “dynamic” simulation uses future realised finish times.** `aerocompute/study.py:133–136`; interpreted as run-time dispatch at `docs/TECHNICAL_REPORT.md:156`. All jobs are assigned in one loop with no event clock or idle-device set. Immediately after assignment, `free[i]` includes that job's actual random duration, and the next assignment can use it before the job has finished. Minimal reproduction of this loop: two slots with estimated durations 10 and 11 s for each of two jobs. The first goes to slot 0. With first-job noise 0.1, its known-in-the-simulator finish is 1 s and the second job is also queued on slot 0 (tie at 11); with noise 100, it goes to slot 1. At the instant of the first assignment, an actual dispatcher does not yet know either first-job duration. Fix: simulate completion events and make decisions using only information observable at that event; if queueing on busy devices is allowed, estimate their remaining times rather than reading future actual completions. Retain job-specific noise for fair policy comparisons, then rerun the 11,976 s comparison. That number faithfully matches the current simulator, but its interpretation as an implementable online policy is not established.

6. **Low — the stated 1% repeatability is slightly too strong.** `docs/TECHNICAL_REPORT.md:93`. Reproduce by reading the two `float32-match` records in `results/experiments.jsonl` and comparing their `warm_speedup`: at 127², 0.155325932 versus 0.157234625 is a **1.2288%** change. The latest battery versus mains value at 255², 0.441096779 versus 0.449774255, differs by **1.9673%**. Fix: say “within about 2%” across these recorded sessions, or identify exactly which subset is intended. The two GPU-winning grids repeat, and the headline rounded values remain correct.

7. **Low — the study guide presents the bandwidth explanation as established causation.** `docs/STUDY_GUIDE.md:89–90` (“That is why”), compared with the more careful caveat at `docs/TECHNICAL_REPORT.md:116–117` and HANDOVER claim 3. Reproduce by checking the `live-schedule` records: they contain elapsed times versus worker count, but no cache-miss, bandwidth, core-placement, clock or temperature measurements. Those timings do not distinguish bandwidth contention from heterogeneous-core placement, thermal behaviour or other concurrency costs. Fix: call bandwidth a supported hypothesis throughout; controlled affinity/clock/temperature checks and hardware counters would be needed to discriminate causes.

#### Numbered claims: disposition and checked-correct evidence

* **Claims 1 and 2 (2047² tie; matched accuracy):** regenerated the entire report in memory; it equals `reports/report.md` byte for byte. Recomputed headline ratios/CIs from raw stored samples. Battery 2047² is **1.00701 [0.99915, 1.02344]**; mains is **1.01969 [1.00517, 1.03251]**. Calling this no useful win is reasonable. Both NumPy and four-thread PyTorch CPU runs are present, and all 160 environments record four PyTorch threads. The headline's strongest iterative CPU baseline and separate stronger DST comparison are correctly selected. Copies and synchronisation are present in the solver return paths; no missing GPU wait was found. A different smoother/fusion/thread count could change rankings and was not evaluated. The calibration restriction and 511² caveat are covered above.
* **Claim 3 (bandwidth):** recorded slowdowns **1.18** at 127² and **3.09** at 2047² with four CPU workers are correct. They support, but do not identify, the cause. No hardware-counter evidence exists in these logs.
* **Claim 4 (bound):** the mathematical relaxation argument is sound for valid, uniquely identified jobs: any legal schedule supplies an integer inventory and fractional rate placement at 1/T, and each job also requires at least its fastest eligible runtime. Fixed-hardware use restricts availability to the installed counts; idleness still costs budget. The duplicate-name output above is invalid work substitution, not a feasible schedule beating this argument. Existing brute-force/exact/bound tests passed in the CPU subset. An additional **100** deterministic cases (seed 7919; two device types, 1–3 copies per job type, runtimes independently drawn from 1,2,5,10,100, memory 8 or 48 GB, caps 100/200/250/350/500 W) found no bound violation against exact optima, no over-cap legal inventory, no missing jobs, and no incorrect assignment duration/eligibility in fixed scheduling. Comparisons used 1e-6 numerical tolerance; this is not an exact-arithmetic certificate for arbitrary scales.
* **Claims 5 and 9 (local search, rebalance, holdout):** reproduced the entire `study` CLI with `--log /tmp/review.jsonl`. Because environment collection otherwise imports the crashing PyTorch module, the launcher replaced only `records.environment` in memory with an explicit review-note dictionary. No scheduler code was patched. All **four result payloads and parameter sets match the published latest records exactly**: 100 policy/exact cases, 100 fixed-inventory/exact cases, 28 sensitivity cells, and four noise levels. Local-search p90 is **1.4812857%**, worst **25.0228683%**; fixed dispatch worst **2.9264520%**. `rebalance` only accepts exchanges lowering the affected pair below the previous maximum; for valid unique names it preserves work and cannot increase makespan. However, the generator has only three device types (seven available units), three job types with 1–3 jobs each, all jobs fit all device memories, the same CPU ranking for every job, and one CPU-only type. A seed-99 holdout supports these distribution-specific figures, not general scheduler quality. The git comments state it was held out; the chronology of private tuning cannot be independently certified from runtime evidence. A broader 100-case eligibility/runtime check above is additional functional evidence, not a substitute for broader performance studies.
* **Claim 6 (regulation):** checked local PDF pages 1, 13–14, 17, 47, 59–61, 64–65, 67–71. It has **71 pages**, issue/date/status as documented; its SHA-256 is `c0192c067f7f5b47dc37e3c1de28598f93151487a73cdfaf4dadc73342d97ed8`, matching the abbreviated citation. F4.10.7 requires listed DPUs and FIA TDPL values; when a manufacturer supplies a range, the FIA chooses the value. F4.10.8 explicitly sums installed CPU/non-CPU DPUs with the stated X/Y. “Changes for 2029: None” is present. The 2029 interpretation is appropriately identified as inference. The nominated-resource and commercially-available requirements, the three-month change restriction with exceptions, the coefficient range **70–115%**, **2000 × C** geometry limit and **6 MAUh** 2027 allocation are supported by the checked pages. The model is properly distinguished from an FIA compliance implementation; datasheet ratings are proxies, not a substitute for the TDPL.
* **Claim 7 (wording and every numerical statement in README/docs):** read README and all six docs Markdown files and compared empirical tables/derived claims with both logs and the report. All technical-report tables match their source records to the displayed precision. Poisson orders **2.06, 2.03, 2.01, 2.01**; Re=100 extrapolated/reference differences **6.25e-6, 1.85e-6, 6.33e-6**; Re=400 Ghia differences **0.0053/0.0035** and GCI approximately **1.4–2.0%** are supported. The **39x** comparison is about 205.49/5.27 (it includes a precision choice as well as algorithm choice); **5.1x** DST comparison is about 629.46/122.78. Live-plan **2.2–2.9x**, corrected **3–17%**, **127 kW** rejected hardware arithmetic, **1.50/1.25x** fixed scheduling ratios, **5.91/3.25/1.62x** sensitivity values and **14,251/11,976/4,800 s** simulator outputs match the records. The noise's mean increase is exp(0.6²/2)-1 = **19.72%**. **38 of 40** matched cases changed by at most 5%. Mains rounded numbers match; both log chains and the manifest's experiment head match. The loose float32 target is about **78x** the grid's relative discretisation error at 2047² (“about 75” is a rough approximation). Cold/warm median arithmetic gives break-even at about **47** solves at 511² and **4** at 2047²; these are inferred amortisation estimates, not measured repeated-batch crossover experiments. Exceptions/overstatements are listed above. Biographical facts, spoken-script duration, installation time and “about 10 minutes” reproduction time cannot be validated from numerical experiment records.
* **Claim 8 (float32 1023² loss):** all paired backends use the same logged cycle count (four at 127²; five at the other sizes), the same shared error threshold and matching errors to displayed precision. Warm timing includes float64-host to float32 conversion/copies, hierarchy construction, per-cycle scalar synchronisation and the host return on both sides. One first solve precedes five warm solves; each case uses six sequential fresh processes with shuffled launch order. No asynchronous timing omission was found. The recorded CPU/MPS times at 511/1023/2047 are **18.58/15.88**, **62.83/70.07**, **316.03/284.96 ms**. The “dip” partly reflects choosing NumPy at 511² and PyTorch CPU at 1023²: at 1023² MPS still beats NumPy (74.38/70.07 = **1.0615x**). Independent kernel/profile records also show PyTorch CPU ahead of MPS at 1023² (1296 vs 1035 Mpoints/s; 10.78 vs 11.30 ms/cycle) and behind at 2047² (749 vs 995; 53.40 vs 46.53). Thus the crossover is visible below the whole-solve level; it is not explained simply by different cycle counts or a forgotten host copy. Cache/working-set effects, thread thresholds, allocation/stride behaviour and Metal kernel choices remain hypotheses. A controlled same-backend/thread/size sweep with profiling is needed to establish the mechanism.

#### Checks run, limits and handoff

* Unmodified requested test command: **blocked**, exit 134 before collection, PyTorch import `bad err=11 in Xbyak::Error`; standalone import reproduced it. The earlier “47 tests pass” is historical, not independently reconfirmed here.
* CPU subset: **38 passed, 8 deselected in 3.57 s**. Launcher set `solver.available_devices=lambda:[]` in memory before calling pytest, disabled the pytest cache provider, and deselected `backend_parity`, `invalid_backend_settings`, `failures_are_recorded`, `crashed_command`, `float32_comparison`, `cli_smoke`, and `dashboard`. No implementation file was modified. This subset includes numerics, cavity validation, scheduler/exact/brute-force checks, statistics, report selection and existing log functional tests. The missing GPU parameter accounts for the additional historical test. It is not a full-suite pass.
* Ran requested `.venv/bin/python -m aerocompute verify`: **OK, 160 records, 9731398db327**. Mains verification: **OK, 50 records, b43400695187**. Review study output only: **/tmp/review.jsonl**, four records, verifies with head **e00b4ffe6a18**. Published logs and reports were not edited.
* No fresh timing benchmark was run: PyTorch cannot import, and the managed environment denies `ps`, preventing confirmation that the machine has no competing work. Accuracy-only solves and scheduler functional reproductions above are not new performance measurements. No CUDA, new MPS timing, thread sweep, fused/red-black implementation, device counter, temperature, energy or clock measurement was possible. Do not use the subset run duration as a benchmark.
* The FIA comparison uses the supplied local issue. I did not independently establish that it is still the newest FIA publication, obtain the separate TDPL/FIA-F1-DOC, reopen the 1998/1982 numerical papers or validate external source-transcription provenance. Local comparisons confirm consistency with the stored reference values, not those missing primary sources. The PDF is local/ignored rather than git-tracked, so the source document's “Not redistributed here” statement is consistent with the repository.
* **Low — aborts are outside the claimed failure logging.** `README.md:85`, `aerocompute/__main__.py:157–160`: “Every run, including failures” is broader than the implementation, which catches Python Exceptions, not SIGABRT/process termination. Reproduce the underlying failure with `.venv/bin/python -c 'import torch'` (observed exit 134); an aerocompute command reaching that import cannot execute its Python exception logger. Fix: qualify the guarantee as handled Python failures, or add a supervising launcher to record process exit failures reliably.

Changed path: **HANDOVER.md only**. First review checkpoint committed as **bd615d9**. This final save is committed immediately afterwards. No push, publication or external message was performed. Next owner: **Claude Code**, to fix the high-severity validation/identity issues first, then the accuracy checking and wording/simulator issues, and rerun affected checks and evidence on an idle machine with working PyTorch.

## Claude Code's response, 22 December 2026

All findings were reproduced and accepted. The PyTorch crash was not: PyTorch 2.16.0 imports here and all 51 tests pass, so it belongs to
Codex's sandbox.

| Finding | Outcome |
|---|---|
| High: duplicate job names | Fixed. Every scheduler entry point rejects them. Tested |
| High: invalid Y | Fixed. Y must be finite and >= 0; caps, ratings and runtimes must be finite. Tested |
| 1. Only the last solve checked | Fixed in `float32_launch`, and in `run_matched`, which had the same gap. Remeasured: every answer met its target |
| 2. Float32 at 511 | Fixed. Fixed cycle counts are now tried. Float32 passes at 511 with 9 cycles, which moved the GPU figure there from 0.62 to 0.78 |
| 3. "Best CPU-only fleet" | Reworded to rate-optimised. No finite-batch optimum was computed |
| 4. Break-even rule | Limited to large fleets in the documents |
| 5. "Dynamic" saw the future | Fixed with shared queues per device type, and each job keeps its noise under every policy. 11,976 s became 11,171 s |
| 6. 1% repeatability | Now 2.3% over four sessions |
| 7. Bandwidth as cause | Reworded as the likely reason |
| Low: aborts not logged | README reworded. No supervising launcher was added |
| Note under claim 7: 39x mixes precision | Now 21x at equal precision everywhere |

## Publication — 23 December 2026

Public repository https://github.com/Akshat-Jagdev/aerocompute-2028, published with Akshat's approval after a scan for credentials.
The ignored FIA PDF and the virtual environment are excluded. The repository holds the project only.
