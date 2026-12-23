# Kaggle run 20261223T094853Z

CPU: Intel(R) Xeon(R) CPU @ 2.00GHz (4 logical CPUs available, 2 PyTorch threads). GPU: Tesla T4, one of 2 assigned. Driver 580.178.04, PyTorch 2.11.0+cu130. Code: `989f07d07eb23e70b68a9deab501e02adfd943df`, unchanged during the run, no patches.

## Findings

- At 4095² and equal accuracy, the GPU was **16.51 times as fast** as the fastest iterative CPU solver [16.42, 16.60].
- At the same size, the GPU was **1.54 times as fast** as the CPU direct solver [1.53, 1.56]. That solver only works for constant coefficients on a box.
- Every ranked answer ended within 1.029 times the grid's own error; the limit is 1.05.
- With 4 CPU threads instead of 2, at 2047² the GPU was **8.84 times as fast** as the fastest iterative CPU solver [8.62, 9.08].

Brackets are 95% intervals within this one session. They do not cover a different session, machine or GPU.

## Checks before timing

Tests: 51 passed, 0 failed, 0 skipped.

| result | check | detail |
|---|---|---|
| pass | test suite, numerics and scheduling | {'passed': 51, 'failure': 0, 'error': 0, 'skipped': 0}; failed: none |
| pass | test suite, dashboard | failed: none |
| pass | Poisson error falls as h squared | observed orders 2.062, 2.027, 2.012, 2.006 |
| pass | cavity Re 100 within 1% of spectral values | u_min 0.003%, v_max 0.001%, v_min 0.002% |
| pass | cavity Re 400 within 0.01 of Ghia | u 0.0053, v 0.0035 |
| pass | small CUDA run through the CLI | 4 of 4 CUDA cases met the target |
| pass | CUDA against the CPU float64 direct answer | see reference_check.json |

## Strict comparison: error within 1.05 times the grid's own

**Kaggle, Tesla T4**

| n | fastest iterative CPU | ms | fastest GPU | ms | GPU speed-up [95%] | direct CPU, ms | GPU against direct CPU [95%] | GPU first call, ms | one copy each way, ms |
|---|---|---|---|---|---|---|---|---|---|
| 127 | mg float32 numpy | 5.24 | mg float32 torch-cuda | 12.14 | 0.43 [0.37, 0.44] | 1.16 | 0.10 [0.08, 0.10] | 14.32 | 0.16 |
| 255 | mg float32 numpy | 18.00 | mg float64 torch-cuda | 22.43 | 0.80 [0.68, 0.97] | 4.44 | 0.20 [0.15, 0.24] | 23.52 | 0.51 |
| 511 | mg float32 torch-cpu | 91.26 | mg float64 torch-cuda | 37.04 | 2.46 [2.33, 3.87] | 19.17 | 0.52 [0.44, 0.64] | 267.75 | 1.40 |
| 1023 | mg float64 torch-cpu | 797.48 | mg float64 torch-cuda | 76.33 | 10.45 [9.93, 11.39] | 69.60 | 0.91 [0.80, 1.07] | 274.84 | 4.57 |
| 2047 | mg-refined float32 torch-cpu | 2610.18 | mg float64 torch-cuda | 281.62 | 9.27 [9.17, 9.33] | 359.76 | 1.28 [1.25, 1.31] | 368.77 | 49.47 |
| 4095 | mg-refined float32 torch-cpu | 19771.44 | mg float64 torch-cuda | 1197.21 | 16.51 [16.42, 16.60] | 1844.61 | 1.54 [1.53, 1.56] | 785.76 | 199.63 |

**Apple M1 (published)**

| n | fastest iterative CPU | ms | fastest GPU | ms | GPU speed-up [95%] | direct CPU, ms | GPU against direct CPU [95%] | GPU first call, ms | one copy each way, ms |
|---|---|---|---|---|---|---|---|---|---|
| 127 | mg float32 numpy | 1.46 | mg-refined float32 torch-mps | 8.85 | 0.17 [0.16, 0.17] | 0.30 | 0.03 [0.03, 0.04] | 6.40 | 0.41 |
| 255 | mg float32 numpy | 5.29 | mg float32 torch-mps | 15.79 | 0.33 [0.32, 0.35] | 1.04 | 0.07 [0.06, 0.07] | 13.12 | 0.47 |
| 511 | mg-refined float32 numpy | 27.73 | mg float32 torch-mps | 35.36 | 0.78 [0.75, 0.82] | 4.35 | 0.12 [0.12, 0.13] | 20.09 | 0.57 |
| 1023 | mg-refined float32 torch-cpu | 135.87 | mg-refined float32 torch-mps | 156.66 | 0.87 [0.86, 0.87] | 20.73 | 0.13 [0.13, 0.13] | 59.03 | 1.29 |
| 2047 | mg-refined float32 torch-cpu | 639.02 | mg-refined float32 torch-mps | 632.88 | 1.01 [1.00, 1.01] | 122.28 | 0.19 [0.19, 0.19] | 240.39 | 3.94 |

**GTX 960 PC (published)**

| n | fastest iterative CPU | ms | fastest GPU | ms | GPU speed-up [95%] | direct CPU, ms | GPU against direct CPU [95%] | GPU first call, ms | one copy each way, ms |
|---|---|---|---|---|---|---|---|---|---|
| 127 | mg float32 numpy | 3.89 | mg float32 torch-cuda | 16.53 | 0.24 [0.23, 0.24] | 1.07 | 0.06 [0.06, 0.07] | 13.35 | 0.29 |
| 255 | mg float32 numpy | 16.34 | mg float32 torch-cuda | 27.44 | 0.60 [0.48, 0.69] | 3.57 | 0.13 [0.11, 0.15] | 21.34 | 1.09 |
| 511 | mg float32 torch-cpu | 109.75 | mg float64 torch-cuda | 61.17 | 1.79 [1.72, 1.89] | 22.77 | 0.37 [0.33, 0.50] | 134.18 | 5.15 |
| 1023 | mg-refined float32 torch-cpu | 1732.98 | mg float64 torch-cuda | 207.73 | 8.34 [6.25, 8.49] | 199.47 | 0.96 [0.73, 0.98] | 290.90 | 23.88 |
| 2047 | mg-refined float32 torch-cpu | 6278.26 | mg float64 torch-cuda | 711.85 | 8.82 [7.25, 9.32] | 493.38 | 0.69 [0.57, 0.77] | 523.82 | 53.17 |

"GPU first call" is the first loose solve of that solver inside an already running process. For true cold starts use the next table.

## Loose comparison: float32 only, within 0.0001 of the float64 answer

An easier target. Do not mix these ratios with the table above.

**Kaggle, Tesla T4**

| n | fastest CPU | warm GPU speed-up [95%] | first solve in a new process [95%] |
|---|---|---|---|
| 127 | numpy | 0.39 [0.38, 0.40] | 0.01 [0.01, 0.01] |
| 255 | numpy | 1.05 [1.01, 1.20] | 0.05 [0.05, 0.06] |
| 511 | numpy | 2.76 [2.63, 2.84] | 0.21 [0.21, 0.22] |
| 1023 | torch-cpu | 4.49 [3.87, 4.93] | 0.58 [0.54, 0.60] |
| 2047 | torch-cpu | 7.86 [7.62, 8.27] | 1.88 [1.85, 1.94] |

**Apple M1 (published)**

| n | fastest CPU | warm GPU speed-up [95%] | first solve in a new process [95%] |
|---|---|---|---|
| 127 | numpy | 0.15 [0.15, 0.16] | 0.01 [0.01, 0.01] |
| 255 | numpy | 0.44 [0.40, 0.49] | 0.04 [0.04, 0.04] |
| 511 | numpy | 1.15 [1.14, 1.17] | 0.13 [0.13, 0.13] |
| 1023 | torch-cpu | 0.91 [0.90, 0.92] | 0.40 [0.39, 0.40] |
| 2047 | torch-cpu | 1.13 [1.13, 1.14] | 0.77 [0.69, 0.81] |

**GTX 960 PC (published)**

| n | fastest CPU | warm GPU speed-up [95%] | first solve in a new process [95%] |
|---|---|---|---|
| 127 | numpy | 0.29 [0.20, 0.33] | 0.01 [0.01, 0.01] |
| 255 | torch-cpu | 0.79 [0.52, 0.90] | 0.10 [0.08, 0.12] |
| 511 | torch-cpu | 1.60 [1.42, 1.96] | 0.20 [0.18, 0.23] |
| 1023 | torch-cpu | 5.66 [4.51, 6.45] | 0.90 [0.73, 1.18] |
| 2047 | torch-cpu | 8.19 [7.40, 9.02] | 3.53 [3.02, 3.99] |

## The machines are not comparable one to one

|  | CPU | GPU | system | PyTorch | NumPy | PyTorch threads | code commit |
|---|---|---|---|---|---|---|---|
| Kaggle, Tesla T4 | Intel(R) Xeon(R) CPU @ 2.00GHz | Tesla T4 | Linux-6.18.67+-x86_64-with-glibc2.39 | 2.11.0+cu130 | 2.1.3 | 2 | 989f07d07eb23e70b68a9deab501e02adfd943df |
| Apple M1 (published) | Apple M1 | Apple GPU (MPS) | macOS-27.2.1-arm64-arm-64bit | 2.16.0 | 2.5.5 | 4 | 12322c0, 4e74e1b, 65b5c5d, 703821d, 897c112, 8ca58a1, 96f3a5d, ba5f771, bb5f8f0 |
| GTX 960 PC (published) | Intel64 Family 6 Model 158 Stepping 10, GenuineIntel | NVIDIA GeForce GTX 960 | Windows-11-10.0.22631-SP0 | 2.14.1+cu126 | 2.5.5 | 6 | not recorded |

CPU, GPU, system, library versions and code differ together, so a difference between rows is not caused by the GPU alone. Compare CPU with GPU inside one machine. The GTX 960 log has no source commit or exact CPU name. The published logs were read, not changed.

## Solver runs that failed

| n | case | closest error, times the grid's own (limit 1.05) | reason |
|---|---|---|---|
| 1023 | mg float32 numpy | 4.17 | no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 1023 | mg float32 torch-cpu | 4.17 | no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 1023 | mg float32 torch-cuda | 4.17 | no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 2047 | mg float32 numpy | 20.73 | no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 2047 | mg float32 torch-cpu | 20.73 | no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 2047 | mg float32 torch-cuda | 20.73 | no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 4095 | mg float32 numpy | 1345.69 | no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 1345.69 x discretisation error |
| 4095 | mg float32 torch-cpu | 1345.69 | no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 1345.69 x discretisation error |
| 4095 | mg float32 torch-cuda | 1345.69 | no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 1345.69 x discretisation error |

## Stages

| stage | status | exit code | seconds | CPU time taken by other tenants | throttled, s | reason |
|---|---|---|---|---|---|---|
| cuda_probe_1 | ok | 0 | 22.2 | 0.00% | 0.0 |  |
| install_test_tools | ok | 0 | 5.1 | 0.00% | 0.0 |  |
| pytest | ok | 0 | 59.2 | 0.00% | 0.0 |  |
| detect | ok | 0 | 2.7 | 0.00% | 0.0 |  |
| converge | ok | 0 | 4.1 | 0.00% | 0.0 |  |
| cavity | ok | 0 | 43.0 | 0.00% | 0.1 |  |
| cuda_smoke | ok | 0 | 3.9 | 0.00% | 0.0 |  |
| cuda_reference | ok | 0 | 4.6 | 0.00% | 0.0 |  |
| bench_127 | ok | 0 | 10.3 | 0.00% | 0.0 |  |
| bench_255 | ok | 0 | 33.9 | 0.00% | 0.0 |  |
| bench_511 | ok | 0 | 26.4 | 0.00% | 0.0 |  |
| bench_1023 | ok | 0 | 84.1 | 0.00% | 0.1 |  |
| bench_2047 | ok | 0 | 330.7 | 0.00% | 0.1 |  |
| float32 | ok | 0 | 314.4 | 0.00% | 0.1 |  |
| kernel | ok | 0 | 271.0 | 0.00% | 0.2 |  |
| profile | ok | 0 | 18.8 | 0.00% | 0.0 |  |
| thread_check | ok | 0 | 197.5 | 0.00% | 0.0 |  |
| live | ok | 0 | 616.6 | 0.00% | 0.9 |  |
| bench_4095 | ok | 0 | 1483.4 | 0.00% | 0.0 |  |
| verify_main | ok | 0 | 0.6 | 0.00% | 0.0 |  |
| verify_smoke | ok | 0 | 0.6 | 0.00% | 0.0 |  |
| verify_threads | ok | 0 | 0.6 | 0.00% | 0.0 |  |
| report | ok | 0 | 3.0 | 0.00% | 0.0 |  |
| report_threads | ok | 0 | 2.8 | 0.00% | 0.0 |  |

## GPU during each stage (sampled every 5 s)

| stage | samples | mean use, % | peak use, % | peak memory, MiB | peak °C | mean board power, W |
|---|---|---|---|---|---|---|
| pytest | 12 | 0.0 | 0.0 | 153.0 | 46.0 | 27.7 |
| detect | 1 | 0.0 | 0.0 | 0.0 | 47.0 | 28.9 |
| converge | 1 | 0.0 | 0.0 | 0.0 | 45.0 | 16.0 |
| cavity | 8 | 0.0 | 0.0 | 3.0 | 45.0 | 15.9 |
| cuda_smoke | 1 | 0.0 | 0.0 | 0.0 | 44.0 | 15.9 |
| cuda_reference | 1 | 3.0 | 3.0 | 153.0 | 45.0 | 29.1 |
| bench_127 | 2 | 6.0 | 12.0 | 153.0 | 46.0 | 29.0 |
| bench_255 | 7 | 7.7 | 45.0 | 157.0 | 48.0 | 27.9 |
| bench_511 | 5 | 2.6 | 8.0 | 179.0 | 50.0 | 27.2 |
| bench_1023 | 17 | 3.6 | 33.0 | 237.0 | 52.0 | 26.7 |
| bench_2047 | 66 | 1.9 | 55.0 | 521.0 | 56.0 | 27.3 |
| float32 | 62 | 1.5 | 50.0 | 643.0 | 59.0 | 30.7 |
| kernel | 55 | 19.0 | 100.0 | 317.0 | 65.0 | 33.1 |
| profile | 3 | 0.0 | 0.0 | 197.0 | 61.0 | 31.0 |
| thread_check | 40 | 0.9 | 15.0 | 521.0 | 61.0 | 24.5 |
| live | 123 | 2.2 | 16.0 | 299.0 | 58.0 | 30.0 |
| bench_4095 | 296 | 1.2 | 100.0 | 1705.0 | 60.0 | 23.0 |

Stages mix CPU and GPU solvers, so mean use is not the GPU's efficiency. Power is a sampled board reading; no energy is calculated and no rating is converted.

## Limits

Generic 2D Poisson and laminar cavity problems on a shared cloud host. Not production CFD, not Ferrari work, not FIA-approved hardware, and not an input to the modelled fleet.
