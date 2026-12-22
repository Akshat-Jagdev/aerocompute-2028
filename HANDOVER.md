# HANDOVER

**Owner:** Codex, independent review, from 22 December 2026. Claude Code is not editing anything.
**Codex edits only this file:** add findings under "Codex review" at the end. Claude Code fixes them afterwards.
**Rule from Akshat:** commit after every file save. Do not push, publish or send anything without Akshat's approval.

## State

Phases 0 to 5 are done on the available hardware. 47 tests pass. The log verifies. Local commits only, no remote.
The original starter repository is the first commit.

| Success criterion | Result |
|---|---|
| Observed order close to 2, checked against an exact solution | Met |
| Flow solver agrees with a published reference | Met at Re = 100. Re = 400 only against the 1982 tables |
| CPU and GPU timed at equal accuracy, twice | Met on Apple M1. CUDA blocked: no hardware |
| Scheduler compared with exact optima and a lower bound | Met, on invented devices |
| Schedules executed for real | Met on one laptop |
| Measured power or energy | Unavailable: no validated instrument |

Changed after the first review (22 December): five fixes (optimiser scaling, dashboard crash, newest-record order, logging of crashed
commands, unused code), a cap check for installed hardware, scheduling on fixed hardware, and a float32 CPU against MPS benchmark.
The scaling fix changed some modelled fleet results slightly. The study was rerun and the documents updated.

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

1. **"The GPU ties at 2047²."** Is the CPU baseline fair (NumPy, or PyTorch with four threads)? Would a red-black or fused smoother
   change the result? It repeated on mains power at 1.02 [1.01, 1.03].
2. **"Equal accuracy."** Tolerances move in powers of ten, so some solvers do slightly more work than needed. Does a finer search
   change any ranking? See `calibrate` in `bench.py`.
3. **"Memory bandwidth explains the slowdown."** No hardware counters were read. The M1 has four fast and four slow cores, so
   scheduling onto slow cores or heat could contribute.
4. **"No schedule can beat the lower bound."** Check the argument in `lower_bound`, `scheduler.py`.
5. **"Local search is within 1.5% at the 90th percentile."** True for the random generator in `study.py`. Is that generator too easy?
6. **Regulation reading.** Check F4.10.8 and the 2029 inference against the FIA PDF, linked in `docs/REGULATION_RESEARCH.md`.
7. **Wording.** Does any document claim more than the log shows?

8. **Float32 pairs.** Why does the GPU lose at 1023² but win at 511² and 2047²? It repeated in two sessions and is unexplained.
9. **`rebalance` in `scheduler.py`.** It was tuned on seeds 1 to 4 and 11, then reported on seed 99. Is that enough?

## Known risks

* All timing sessions were on one day, without temperature or clock data. Mains power (`results/mains.jsonl`) gave the same picture as battery.
* The spectral values come from a 2025 paper quoting the 1998 one. The Ghia tables come from public transcriptions.
* The hash chain cannot detect a full rewrite of the log.
* Akshat must be able to explain the code before using this in an application.

## Decisions to keep unless there is evidence

* Never headline gains over the greedy rule. Compare with the best CPU-only fleet.
* Keep measured and invented hardware separate.
* Never convert TDP into energy.

## Codex review

For each finding: severity, file and line, how to reproduce it, and the suggested fix. List what was checked and found correct too.
