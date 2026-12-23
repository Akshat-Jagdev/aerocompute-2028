# Generated results

Log: 98 records, head 0bda2be513f7. Rules label: FIA-2027-F1-SectionF-Iss02-2026-12-10/AppendixF2 (research label, not a compliance claim).
Independent research prototype on generic equations. Not an FIA tool, no compliance claim.

## Machine
```json
{
 "cpu": "x86_64",
 "cpu_count": 4,
 "cuda_device": "Tesla T4",
 "devices_available": [
  "cpu",
  "cuda"
 ],
 "git_commit": "989f07d",
 "git_dirty": false,
 "load_average": 11.1171875,
 "machine": "x86_64",
 "numpy": "2.1.3",
 "platform": "Linux-6.18.67+-x86_64-with-glibc2.39",
 "power": null,
 "python": "3.13.16",
 "torch": "2.11.0+cu130",
 "torch_threads": 2
}
```

## GPU against CPU at equal accuracy (measured)

| n | best iterative CPU | ms | best GPU | ms | GPU speed-up [95% CI] | direct DST on CPU, ms |
|---|---|---|---|---|---|---|
| 127 | mg float32 numpy | 5.24 | mg float32 torch-cuda | 12.14 | 0.43 [0.37, 0.44] | 1.16 |
| 255 | mg float32 numpy | 18.00 | mg float64 torch-cuda | 22.43 | 0.80 [0.68, 0.97] | 4.44 |
| 511 | mg float32 torch-cpu | 91.26 | mg float64 torch-cuda | 37.04 | 2.46 [2.33, 3.87] | 19.17 |
| 1023 | mg float64 torch-cpu | 797.48 | mg float64 torch-cuda | 76.33 | 10.45 [9.93, 11.39] | 69.60 |
| 2047 | mg-refined float32 torch-cpu | 2610.18 | mg float64 torch-cuda | 281.62 | 9.27 [9.17, 9.33] | 359.76 |
| 4095 | mg-refined float32 torch-cpu | 19771.44 | mg float64 torch-cuda | 1197.21 | 16.51 [16.42, 16.60] | 1844.61 |

## Float32 on CPU against float32 on GPU, same error (measured)

Every solve ends within 0.0001 (relative L2) of the CPU float64 answer. Medians over 6 new processes. Times include copies to and from the GPU. "First" is the first solve in a new process.

| n | backend | V-cycles | error against float64 | warm solve, ms | first solve, ms | copies, ms |
|---|---|---|---|---|---|---|
| 127 | numpy | 4 | 7.22e-05 | 5.20 | 4.36 | 0.03 |
| 127 | torch-cpu | 4 | 7.22e-05 | 9.04 | 51.82 | 0.04 |
| 127 | torch-cuda | 4 | 7.22e-05 | 13.30 | 346.07 | 0.22 |
| 255 | numpy | 5 | 1.74e-05 | 23.71 | 18.93 | 0.10 |
| 255 | torch-cpu | 5 | 1.74e-05 | 31.51 | 65.82 | 0.12 |
| 255 | torch-cuda | 5 | 1.74e-05 | 22.64 | 349.07 | 0.52 |
| 511 | numpy | 5 | 2.27e-05 | 86.55 | 74.03 | 0.49 |
| 511 | torch-cpu | 5 | 2.27e-05 | 93.89 | 95.85 | 0.51 |
| 511 | torch-cuda | 5 | 2.27e-05 | 31.32 | 353.31 | 1.58 |
| 1023 | numpy | 5 | 4.06e-05 | 322.76 | 307.78 | 2.26 |
| 1023 | torch-cpu | 5 | 4.06e-05 | 204.75 | 214.87 | 2.34 |
| 1023 | torch-cuda | 5 | 4.06e-05 | 45.59 | 368.47 | 5.17 |
| 2047 | numpy | 5 | 9.85e-05 | 1340.79 | 1360.38 | 14.36 |
| 2047 | torch-cpu | 5 | 9.85e-05 | 737.39 | 794.76 | 14.03 |
| 2047 | torch-cuda | 5 | 9.85e-05 | 93.78 | 423.45 | 22.53 |

| n | fastest CPU backend | GPU speed-up, warm [95% CI] | GPU speed-up, first solve [95% CI] |
|---|---|---|---|
| 127 | numpy | 0.39 [0.38, 0.40] | 0.01 [0.01, 0.01] |
| 255 | numpy | 1.05 [1.01, 1.20] | 0.05 [0.05, 0.06] |
| 511 | numpy | 2.76 [2.63, 2.84] | 0.21 [0.21, 0.22] |
| 1023 | torch-cpu | 4.49 [3.87, 4.93] | 0.58 [0.54, 0.60] |
| 2047 | torch-cpu | 7.86 [7.62, 8.27] | 1.88 [1.85, 1.94] |

## Where one refined multigrid cycle spends its time (measured)

| n | backend | float32 V-cycle, ms | float64 work on host, ms | copy both ways, ms |
|---|---|---|---|---|
| 63 | numpy | 0.29 | 0.05 | 0.00 |
| 63 | torch-cpu | 0.79 | 0.07 | 0.01 |
| 63 | torch-cuda | 1.16 | 0.06 | 0.08 |
| 255 | numpy | 2.46 | 0.75 | 0.04 |
| 255 | torch-cpu | 5.98 | 0.81 | 0.06 |
| 255 | torch-cuda | 4.21 | 0.77 | 0.34 |
| 1023 | numpy | 39.62 | 18.53 | 0.93 |
| 1023 | torch-cpu | 25.93 | 20.88 | 1.02 |
| 1023 | torch-cuda | 7.17 | 14.33 | 2.79 |
| 2047 | numpy | 253.27 | 94.63 | 6.34 |
| 2047 | torch-cpu | 137.27 | 95.17 | 8.48 |
| 2047 | torch-cuda | 12.44 | 99.17 | 12.99 |

## All matched-accuracy runs (measured)

| n | method | dtype | backend | median ms | 95% CI ms | iterations | error / discretisation error | Mpoints/s | status |
|---|---|---|---|---|---|---|---|---|---|
| 127 | dst | float64 | numpy | 1.16 | 0.93 to 1.22 | 1 | 1.000 |  | ok |
| 127 | mg | float32 | numpy | 5.24 | 4.07 to 5.36 | 4 | 1.025 |  | ok |
| 127 | mg-refined | float32 | numpy | 6.41 | 6.33 to 6.66 | 4 | 1.024 |  | ok |
| 127 | mg | float64 | numpy | 7.28 | 5.78 to 7.53 | 4 | 1.024 |  | ok |
| 127 | mg | float32 | torch-cpu | 9.16 | 6.69 to 9.54 | 4 | 1.025 |  | ok |
| 127 | mg | float64 | torch-cpu | 9.87 | 7.56 to 10.22 | 4 | 1.024 |  | ok |
| 127 | mg-refined | float32 | torch-cpu | 10.56 | 10.21 to 10.62 | 4 | 1.024 |  | ok |
| 127 | mg | float32 | torch-cuda | 12.14 | 12.04 to 13.39 | 4 | 1.025 |  | ok |
| 127 | mg | float64 | torch-cuda | 12.65 | 12.13 to 13.27 | 4 | 1.024 |  | ok |
| 127 | mg-refined | float32 | torch-cuda | 14.93 | 14.52 to 15.15 | 4 | 1.024 |  | ok |
| 127 | cg | float64 | torch-cpu | 86.94 | 71.35 to 93.05 | 287 | 0.998 |  | ok |
| 127 | cg | float64 | numpy | 91.31 | 74.35 to 93.30 | 287 | 0.998 |  | ok |
| 127 | cg | float64 | torch-cuda | 120.66 | 115.29 to 125.75 | 287 | 0.998 |  | ok |
| 255 | dst | float64 | numpy | 4.44 | 3.54 to 4.72 | 1 | 1.000 |  | ok |
| 255 | mg | float32 | numpy | 18.00 | 15.46 to 18.86 | 5 | 1.026 |  | ok |
| 255 | mg | float64 | torch-cuda | 22.43 | 18.75 to 24.31 | 5 | 1.022 |  | ok |
| 255 | mg | float32 | torch-cuda | 22.99 | 18.02 to 23.96 | 5 | 1.026 |  | ok |
| 255 | mg | float64 | torch-cpu | 23.59 | 21.70 to 37.90 | 5 | 1.022 |  | ok |
| 255 | mg-refined | float32 | numpy | 28.11 | 23.47 to 30.39 | 5 | 1.022 |  | ok |
| 255 | mg | float32 | torch-cpu | 29.80 | 15.64 to 32.09 | 5 | 1.026 |  | ok |
| 255 | mg | float64 | numpy | 31.19 | 29.52 to 34.52 | 5 | 1.022 |  | ok |
| 255 | mg-refined | float32 | torch-cuda | 31.55 | 30.80 to 36.37 | 5 | 1.022 |  | ok |
| 255 | mg-refined | float32 | torch-cpu | 60.61 | 57.68 to 61.21 | 5 | 1.022 |  | ok |
| 255 | cg | float64 | torch-cuda | 286.90 | 264.35 to 301.75 | 623 | 1.000 |  | ok |
| 255 | cg | float64 | torch-cpu | 393.43 | 356.05 to 413.51 | 623 | 1.000 |  | ok |
| 255 | cg | float64 | numpy | 703.77 | 695.51 to 723.11 | 623 | 1.000 |  | ok |
| 511 | dst | float64 | numpy | 19.17 | 14.77 to 20.79 | 1 | 1.000 |  | ok |
| 511 | mg | float64 | torch-cuda | 37.04 | 31.01 to 38.50 | 6 | 1.015 |  | ok |
| 511 | mg | float32 | torch-cuda | 51.73 | 43.54 to 55.11 | 9 | 1.029 |  | ok |
| 511 | mg | float32 | torch-cpu | 91.26 | 87.15 to 139.16 | 9 | 1.029 |  | ok |
| 511 | mg-refined | float32 | torch-cuda | 106.78 | 103.43 to 116.34 | 6 | 1.015 |  | ok |
| 511 | mg | float32 | numpy | 129.63 | 117.94 to 144.11 | 9 | 1.029 |  | ok |
| 511 | mg-refined | float32 | numpy | 165.08 | 158.49 to 170.57 | 6 | 1.015 |  | ok |
| 511 | mg-refined | float32 | torch-cpu | 188.02 | 176.49 to 209.89 | 6 | 1.015 |  | ok |
| 511 | mg | float64 | torch-cpu | 192.77 | 146.40 to 211.24 | 6 | 1.015 |  | ok |
| 511 | mg | float64 | numpy | 195.18 | 189.74 to 209.38 | 6 | 1.015 |  | ok |
| 1023 | dst | float64 | numpy | 69.60 | 61.86 to 81.43 | 1 | 1.000 |  | ok |
| 1023 | mg | float64 | torch-cuda | 76.33 | 70.81 to 78.47 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | torch-cuda | 348.27 | 320.27 to 353.48 | 8 | 1.000 |  | ok |
| 1023 | mg | float64 | torch-cpu | 797.48 | 771.56 to 827.02 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | torch-cpu | 804.47 | 753.95 to 969.14 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | numpy | 817.55 | 777.27 to 843.56 | 8 | 1.000 |  | ok |
| 1023 | mg | float64 | numpy | 1001.13 | 968.22 to 1019.50 | 8 | 1.000 |  | ok |
| 1023 | mg | float32 | numpy |  |  |  | 4.175 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 1023 | mg | float32 | torch-cpu |  |  |  | 4.175 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 1023 | mg | float32 | torch-cuda |  |  |  | 4.175 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 2047 | mg | float64 | torch-cuda | 281.62 | 281.00 to 283.98 | 8 | 1.005 |  | ok |
| 2047 | dst | float64 | numpy | 359.76 | 351.76 to 368.83 | 1 | 1.000 |  | ok |
| 2047 | mg-refined | float32 | torch-cuda | 1288.92 | 1269.45 to 1297.58 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | torch-cpu | 2610.18 | 2590.71 to 2628.55 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | numpy | 3331.05 | 3300.42 to 3390.88 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | torch-cpu | 3363.92 | 3344.10 to 3387.49 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | numpy | 4608.66 | 4594.38 to 4682.80 | 8 | 1.005 |  | ok |
| 2047 | mg | float32 | numpy |  |  |  | 20.730 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 2047 | mg | float32 | torch-cpu |  |  |  | 20.730 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 2047 | mg | float32 | torch-cuda |  |  |  | 20.730 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 4095 | mg | float64 | torch-cuda | 1197.21 | 1191.01 to 1200.31 | 9 | 1.003 |  | ok |
| 4095 | dst | float64 | numpy | 1844.61 | 1825.79 to 1870.94 | 1 | 1.000 |  | ok |
| 4095 | mg-refined | float32 | torch-cuda | 7131.30 | 7059.02 to 7201.14 | 9 | 1.003 |  | ok |
| 4095 | mg-refined | float32 | torch-cpu | 19771.44 | 19658.69 to 19823.23 | 9 | 1.003 |  | ok |
| 4095 | mg-refined | float32 | numpy | 20003.32 | 19902.38 to 20034.07 | 9 | 1.003 |  | ok |
| 4095 | mg | float64 | numpy | 30268.03 | 30190.33 to 30381.24 | 9 | 1.003 |  | ok |
| 4095 | mg | float64 | torch-cpu | 33367.53 | 33221.49 to 33481.99 | 9 | 1.003 |  | ok |
| 4095 | mg | float32 | numpy |  |  |  | 1345.692 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 1345.69 x discretisation error |
| 4095 | mg | float32 | torch-cpu |  |  |  | 1345.692 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 1345.69 x discretisation error |
| 4095 | mg | float32 | torch-cuda |  |  |  | 1345.692 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 1345.69 x discretisation error |

## Raw stencil kernel, float32 (measured; not a time to solution)

| n | method | dtype | backend | median ms | 95% CI ms | iterations | error / discretisation error | Mpoints/s | status |
|---|---|---|---|---|---|---|---|---|---|
| 255 | jacobi | float32 | torch-cuda | 9.72 | 9.55 to 9.84 | 100 |  | 669 | ok |
| 255 | jacobi | float32 | torch-cpu | 12.55 | 12.10 to 13.37 | 100 |  | 518 | ok |
| 255 | jacobi | float32 | numpy | 16.87 | 16.71 to 18.76 | 100 |  | 385 | ok |
| 1023 | jacobi | float32 | torch-cuda | 28.17 | 27.99 to 29.33 | 100 |  | 3715 | ok |
| 1023 | jacobi | float32 | torch-cpu | 156.66 | 154.36 to 180.72 | 100 |  | 668 | ok |
| 1023 | jacobi | float32 | numpy | 334.63 | 331.83 to 343.24 | 100 |  | 313 | ok |
| 2047 | jacobi | float32 | torch-cuda | 107.22 | 106.33 to 107.26 | 100 |  | 3908 | ok |
| 2047 | jacobi | float32 | torch-cpu | 854.09 | 837.52 to 864.69 | 100 |  | 491 | ok |
| 2047 | jacobi | float32 | numpy | 1910.92 | 1888.22 to 1957.86 | 100 |  | 219 | ok |

## Cavity flow per backend (measured)

| n | method | dtype | backend | median ms | 95% CI ms | iterations | error / discretisation error | Mpoints/s | status |
|---|---|---|---|---|---|---|---|---|---|
| 128 | cavity | float32 | numpy | 10142.18 |  |  |  |  | ok |
| 128 | cavity | float32 | torch-cuda | 10787.60 |  |  |  |  | ok |
| 128 | cavity | float32 | torch-cpu | 11890.90 |  |  |  |  | ok |
| 128 | cavity | float64 | torch-cuda | 13341.03 |  |  |  |  | ok |
| 128 | cavity | float64 | torch-cpu | 15283.33 |  |  |  |  | ok |
| 128 | cavity | float64 | numpy | 16547.24 |  |  |  |  | ok |

## Poisson grid convergence (measured)

| n | V-cycles | L2 error | observed order |
|---|---|---|---|
| 15 | 1 | 1.296e-02 |  |
| 31 | 1 | 3.104e-03 | 2.062 |
| 63 | 12 | 7.617e-04 | 2.027 |
| 127 | 13 | 1.888e-04 | 2.012 |
| 255 | 13 | 4.701e-05 | 2.006 |

## Cavity flow, Re = 100 (measured, status ok)

| cells | u_min | v_max | v_min | psi_min | max diff to Ghia u | v |
|---|---|---|---|---|---|---|
| 32 | -0.20416 | 0.16833 | -0.23836 | -0.10038 | 0.0089 | 0.0073 |
| 64 | -0.21163 | 0.17681 | -0.25001 | -0.10272 | 0.0023 | 0.0059 |
| 128 | -0.21345 | 0.17889 | -0.25287 | -0.10332 | 0.0043 | 0.0084 |
| extrapolated | -0.21403 | 0.17957 | -0.25379 | -0.10353 |  |  |
| observed order | 2.04 | 2.03 | 2.03 | 1.96 |  |  |
| spectral reference | -0.21404 | 0.17957 | -0.2538 |  |  |  |

## Cavity flow, Re = 400 (measured, status ok)

| cells | u_min | v_max | v_min | psi_min | max diff to Ghia u | v |
|---|---|---|---|---|---|---|
| 32 | -0.26123 | 0.22629 | -0.34732 | -0.09406 | 0.0965 | 0.1080 |
| 64 | -0.31152 | 0.28459 | -0.42853 | -0.10904 | 0.0238 | 0.0214 |
| 128 | -0.32446 | 0.29908 | -0.44778 | -0.11277 | 0.0053 | 0.0035 |
| extrapolated | -0.32895 | 0.30387 | -0.45376 | -0.11401 |  |  |
| observed order | 1.96 | 2.01 | 2.08 | 2.01 |  |  |
| spectral reference |  |  |  |  |  |  |

## Real schedules on this machine (measured)

| plan | predicted s | measured s | min to max s | measured / predicted |
|---|---|---|---|---|
| cpu-only, lpt, loaded runtimes | 15.26 | 15.15 | 14.24 to 15.33 | 0.99 |
| cpu-only, lpt, solo runtimes | 5.36 | 14.77 | 14.57 to 15.22 | 2.76 |
| gpu-only, lpt, solo runtimes | 9.11 | 9.41 | 9.18 to 9.73 | 1.03 |
| hybrid, fifo, solo runtimes | 6.11 | 13.83 | 13.67 to 14.20 | 2.26 |
| hybrid, lpt, loaded runtimes | 11.53 | 12.21 | 11.93 to 12.56 | 1.06 |
| hybrid, lpt, solo runtimes | 3.99 | 12.16 | 11.95 to 12.49 | 3.05 |

| n | 1 worker(s) | 2 worker(s) | 3 worker(s) | 4 worker(s) |
|---|---|---|---|---|
| 127 | 1.00x | 4.30x | 6.64x | 8.95x |
| 511 | 1.00x | 2.37x | 3.55x | 5.26x |
| 1023 | 1.00x | 2.15x | 2.93x | 3.46x |
| 2047 | 1.00x | 1.24x | 1.70x | 2.16x |

Second table: time per job relative to one CPU worker.

