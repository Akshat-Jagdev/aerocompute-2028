# Generated results

Log: 85 records, head 585b7c053eaf. Rules label: FIA-2027-F1-SectionF-Iss02-2026-12-10/AppendixF2 (research label, not a compliance claim).
Independent research prototype on generic equations. Not an FIA tool, no compliance claim.

## Machine
```json
{
 "cpu": "Apple M1",
 "cpu_count": 8,
 "cpus_available": 8,
 "devices_available": [
  "cpu",
  "mps"
 ],
 "git_commit": "21d4db9",
 "git_dirty": false,
 "load_average": 11.40673828125,
 "machine": "arm64",
 "numpy": "2.5.5",
 "platform": "macOS-27.2.1-arm64-arm-64bit",
 "power": "Now drawing from 'Battery Power'",
 "python": "3.12.14",
 "torch": "2.16.0",
 "torch_threads": 4
}
```

## GPU against CPU at equal accuracy (measured)

| n | best iterative CPU | ms | best GPU | ms | GPU speed-up [95% CI] | direct DST on CPU, ms | DST threads |
|---|---|---|---|---|---|---|---|
| 511 | mg-refined float32 numpy | 28.26 | mg float32 torch-mps | 34.42 | 0.82 [0.78, 0.85] | 2.31 | 8 |
| 1023 | mg-refined float32 torch-cpu | 132.75 | mg-refined float32 torch-mps | 147.63 | 0.90 [0.90, 0.91] | 9.84 | 8 |
| 2047 | mg-refined float32 torch-cpu | 618.59 | mg-refined float32 torch-mps | 596.33 | 1.04 [1.03, 1.04] | 46.08 | 8 |

## All matched-accuracy runs (measured)

| n | method | dtype | backend | median ms | 95% CI ms | iterations | error / discretisation error | Mpoints/s | status |
|---|---|---|---|---|---|---|---|---|---|
| 511 | dst-mt | float64 | numpy | 2.31 | 2.27 to 2.33 | 1 | 1.000 |  | ok |
| 511 | dst | float64 | numpy | 4.34 | 4.27 to 4.49 | 1 | 1.000 |  | ok |
| 511 | mg-refined | float32 | numpy | 28.26 | 27.60 to 29.42 | 6 | 1.015 |  | ok |
| 511 | mg-refined | float32 | torch-cpu | 30.37 | 30.34 to 30.52 | 6 | 1.015 |  | ok |
| 511 | mg | float64 | torch-cpu | 31.60 | 31.33 to 32.20 | 6 | 1.015 |  | ok |
| 511 | mg | float32 | torch-mps | 34.42 | 33.88 to 35.94 | 9 | 1.029 |  | ok |
| 511 | mg | float32 | numpy | 35.25 | 34.58 to 36.79 | 9 | 1.029 |  | ok |
| 511 | mg | float32 | torch-cpu | 36.84 | 36.68 to 36.93 | 9 | 1.029 |  | ok |
| 511 | mg-refined | float32 | torch-mps | 42.90 | 42.42 to 43.12 | 6 | 1.015 |  | ok |
| 511 | mg | float64 | numpy | 47.79 | 45.25 to 48.27 | 6 | 1.015 |  | ok |
| 1023 | dst-mt | float64 | numpy | 9.84 | 9.41 to 10.12 | 1 | 1.000 |  | ok |
| 1023 | dst | float64 | numpy | 22.14 | 21.22 to 23.63 | 1 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | torch-cpu | 132.75 | 132.51 to 132.88 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | torch-mps | 147.63 | 146.58 to 148.40 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | numpy | 164.11 | 154.77 to 166.03 | 8 | 1.000 |  | ok |
| 1023 | mg | float64 | torch-cpu | 191.01 | 190.71 to 191.32 | 8 | 1.000 |  | ok |
| 1023 | mg | float64 | numpy | 265.72 | 247.38 to 268.87 | 8 | 1.000 |  | ok |
| 1023 | mg | float32 | numpy |  |  |  | 4.175 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 1023 | mg | float32 | torch-cpu |  |  |  | 4.175 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 1023 | mg | float32 | torch-mps |  |  |  | 4.175 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 2047 | dst-mt | float64 | numpy | 46.08 | 45.42 to 46.79 | 1 | 1.000 |  | ok |
| 2047 | dst | float64 | numpy | 126.62 | 122.78 to 128.50 | 1 | 1.000 |  | ok |
| 2047 | mg-refined | float32 | torch-mps | 596.33 | 593.77 to 597.09 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | torch-cpu | 618.59 | 616.63 to 619.40 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | numpy | 667.21 | 659.24 to 703.55 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | torch-cpu | 860.09 | 857.73 to 862.50 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | numpy | 1080.01 | 1063.29 to 1089.59 | 8 | 1.005 |  | ok |
| 2047 | mg | float32 | numpy |  |  |  | 20.730 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 2047 | mg | float32 | torch-cpu |  |  |  | 20.730 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 2047 | mg | float32 | torch-mps |  |  |  | 20.730 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |

## 3D variable-coefficient diffusion: grid convergence (measured)

| n | unknowns | iterations | error | observed order | independent residual |
|---|---|---|---|---|---|
| 15 | 3375 | 74 | 3.200e-03 |  | 6.2e-12 |
| 31 | 29791 | 149 | 7.573e-04 | 2.079 | 9.5e-12 |
| 63 | 250047 | 297 | 1.846e-04 | 2.037 | 9.0e-12 |

## Workloads without a direct-solver shortcut: CPU against GPU at equal accuracy (measured)

One right-hand side pays for set-up and solve. With many, only the solve matters. Ratios above 1 mean the GPU was faster.

| workload | unknowns | fastest CPU, one right-hand side, set-up + solve | ms | fastest GPU | ms | GPU speed-up [95% CI] |
|---|---|---|---|---|---|---|
| diffusion3d-31 | 29791 | pcg float32 numpy | 12.65 | pcg float32 torch-mps | 209.35 | 0.06 [0.05, 0.12] |
| diffusion3d-63 | 250047 | pcg float32 torch-cpu | 162.32 | pcg float32 torch-mps | 365.57 | 0.44 [0.36, 0.47] |
| diffusion3d-95 | 857375 | pcg float32 torch-cpu | 730.52 | pcg float32 torch-mps | 1456.96 | 0.50 [0.48, 0.52] |
| thermal1 | 82654 | petsc-cg-gamg float64 petsc-2 | 170.53 |  |  |  |

| workload | unknowns | fastest CPU, many right-hand sides, solve only | ms | fastest GPU | ms | GPU speed-up [95% CI] |
|---|---|---|---|---|---|---|
| diffusion3d-31 | 29791 | petsc-cg-gamg float64 petsc-1 | 4.39 | pcg float32 torch-mps | 206.96 | 0.02 [0.02, 0.02] |
| diffusion3d-63 | 250047 | petsc-cg-gamg float64 petsc-2 | 55.45 | pcg float32 torch-mps | 359.31 | 0.15 [0.11, 0.16] |
| diffusion3d-95 | 857375 | petsc-cg-gamg float64 petsc-2 | 246.93 | pcg float32 torch-mps | 1435.07 | 0.17 [0.15, 0.18] |
| thermal1 | 82654 | petsc-cg-gamg float64 petsc-2 | 43.31 |  |  |  |

### diffusion3d-31

Reference residual 7.6e-13. PETSc's independent answer differs by 3.2e-13 (relative).

| case | total, ms | 95% CI, ms | set-up, ms | solve, ms | iterations | error / limit | independent residual | memory, MB | memory is |
|---|---|---|---|---|---|---|---|---|---|
| pcg float32 numpy | 12.65 | 12.61 to 32.59 | 0.43 | 12.22 | 78 | 0.954 | 9.8e-05 | 2 | peak allocated by the solver |
| pcg float32 torch-cpu | 12.70 | 12.23 to 22.05 | 0.33 | 12.17 | 78 | 0.954 | 9.8e-05 |  | unavailable |
| pcg-refined float32 numpy | 13.10 | 12.83 to 28.93 | 0.40 | 12.71 | 78 | 0.954 | 9.8e-05 | 4 | peak allocated by the solver |
| pcg-refined float32 torch-cpu | 17.23 | 12.91 to 35.38 | 0.73 | 16.49 | 78 | 0.954 | 9.8e-05 |  | unavailable |
| pcg float64 torch-cpu | 17.98 | 17.90 to 32.99 | 0.56 | 17.38 | 78 | 0.954 | 9.7e-05 |  | unavailable |
| pcg float64 numpy | 21.34 | 21.29 to 54.77 | 0.44 | 20.93 | 78 | 0.954 | 9.7e-05 | 3 | peak allocated by the solver |
| petsc-cg-gamg float64 petsc-2 | 49.05 | 38.53 to 56.03 | 43.73 | 4.44 | 3 | 0.971 |  | 186 | peak resident memory of all ranks, Python included |
| petsc-cg-gamg float64 petsc-1 | 53.37 | 53.30 to 54.00 | 48.98 | 4.39 | 3 | 0.989 |  | 78 | peak resident memory of all ranks, Python included |
| pcg float32 torch-mps | 209.35 | 201.67 to 255.07 | 2.62 | 206.96 | 78 | 0.954 | 9.8e-05 |  | unavailable |
| pcg-refined float32 torch-mps | 211.43 | 204.71 to 253.29 | 3.09 | 208.28 | 78 | 0.954 | 9.8e-05 |  | unavailable |
| petsc-cg-gamg float64 petsc-4 | 297.39 | 225.24 to 411.35 | 288.32 | 5.59 | 3 | 0.944 |  | 339 | peak resident memory of all ranks, Python included |

### diffusion3d-63

Reference residual 8.7e-13. PETSc's independent answer differs by 5.8e-13 (relative).

| case | total, ms | 95% CI, ms | set-up, ms | solve, ms | iterations | error / limit | independent residual | memory, MB | memory is |
|---|---|---|---|---|---|---|---|---|---|
| pcg float32 torch-cpu | 162.32 | 155.13 to 183.96 | 1.86 | 160.46 | 174 | 0.952 | 1.7e-05 |  | unavailable |
| pcg float32 numpy | 188.81 | 186.82 to 213.70 | 2.20 | 186.53 | 174 | 0.952 | 1.7e-05 | 15 | peak allocated by the solver |
| pcg float64 torch-cpu | 258.49 | 257.60 to 270.78 | 2.66 | 255.79 | 174 | 0.952 | 9.8e-06 |  | unavailable |
| pcg-refined float32 torch-cpu | 286.61 | 281.29 to 309.29 | 3.58 | 283.05 | 303 | 0.952 | 1.0e-08 |  | unavailable |
| pcg-refined float32 numpy | 326.73 | 324.67 to 347.77 | 3.13 | 323.70 | 303 | 0.952 | 1.0e-08 | 33 | peak allocated by the solver |
| pcg float64 numpy | 344.60 | 340.31 to 379.40 | 2.67 | 341.93 | 174 | 0.952 | 9.8e-06 | 26 | peak allocated by the solver |
| pcg float32 torch-mps | 365.57 | 337.35 to 468.20 | 6.43 | 359.31 | 174 | 0.952 | 1.7e-05 |  | unavailable |
| petsc-cg-gamg float64 petsc-2 | 398.78 | 382.11 to 421.30 | 349.49 | 55.45 | 5 | 0.961 |  | 589 | peak resident memory of all ranks, Python included |
| petsc-cg-gamg float64 petsc-1 | 535.74 | 533.84 to 538.73 | 461.44 | 74.21 | 6 | 0.954 |  | 341 | peak resident memory of all ranks, Python included |
| pcg-refined float32 torch-mps | 710.81 | 686.26 to 803.97 | 9.51 | 705.33 | 303 | 0.952 | 1.0e-08 |  | unavailable |
| petsc-cg-gamg float64 petsc-4 | 1274.06 | 1186.44 to 1682.72 | 1083.44 | 233.37 | 5 | 0.955 |  | 833 | peak resident memory of all ranks, Python included |

### diffusion3d-95

Reference residual 9.9e-13. PETSc's independent answer differs by 8.4e-13 (relative).

| case | total, ms | 95% CI, ms | set-up, ms | solve, ms | iterations | error / limit | independent residual | memory, MB | memory is |
|---|---|---|---|---|---|---|---|---|---|
| pcg float32 torch-cpu | 730.52 | 702.93 to 743.10 | 7.09 | 725.43 | 257 | 0.954 | 2.3e-05 |  | unavailable |
| pcg float32 numpy | 1015.35 | 992.69 to 1099.40 | 7.82 | 1010.57 | 257 | 0.954 | 2.3e-05 | 51 | peak allocated by the solver |
| pcg-refined float32 torch-cpu | 1293.00 | 1290.79 to 1323.71 | 10.95 | 1281.88 | 449 | 0.952 | 1.1e-08 |  | unavailable |
| pcg float32 torch-mps | 1456.96 | 1400.69 to 1585.47 | 21.89 | 1435.07 | 257 | 0.954 | 2.3e-05 |  | unavailable |
| petsc-cg-gamg float64 petsc-2 | 1511.37 | 1480.91 to 1840.55 | 1278.73 | 246.93 | 6 | 0.964 |  | 1122 | peak resident memory of all ranks, Python included |
| pcg-refined float32 numpy | 1770.67 | 1694.21 to 1859.38 | 10.68 | 1759.75 | 449 | 0.952 | 1.1e-08 | 113 | peak allocated by the solver |
| pcg float64 torch-cpu | 1838.12 | 1817.77 to 2102.24 | 8.45 | 1830.45 | 257 | 0.954 | 9.4e-06 |  | unavailable |
| pcg float64 numpy | 2014.63 | 1968.74 to 2191.43 | 8.90 | 1992.80 | 257 | 0.954 | 9.4e-06 | 89 | peak allocated by the solver |
| petsc-cg-gamg float64 petsc-1 | 2070.75 | 2039.85 to 2530.67 | 1788.90 | 291.96 | 6 | 0.959 |  | 844 | peak resident memory of all ranks, Python included |
| pcg-refined float32 torch-mps | 2539.33 | 2497.23 to 2941.52 | 21.02 | 2518.31 | 449 | 0.952 | 1.1e-08 |  | unavailable |
| petsc-cg-gamg float64 petsc-4 | 2988.64 | 2677.58 to 3222.99 | 2300.35 | 640.35 | 6 | 0.957 |  | 1268 | peak resident memory of all ranks, Python included |

### thermal1

Reference residual 1.0e-12. PETSc's independent answer differs by 8.5e-12 (relative).

| case | total, ms | 95% CI, ms | set-up, ms | solve, ms | iterations | error / limit | independent residual | memory, MB | memory is |
|---|---|---|---|---|---|---|---|---|---|
| petsc-cg-gamg float64 petsc-2 | 170.53 | 159.60 to 193.49 | 127.22 | 43.31 | 11 | 0.334 |  | 331 | peak resident memory of all ranks, Python included |
| petsc-cg-gamg float64 petsc-1 | 192.96 | 182.71 to 199.00 | 132.28 | 60.38 | 11 | 0.554 |  | 114 | peak resident memory of all ranks, Python included |
| pcg float64 torch-cpu | 729.06 | 721.64 to 740.57 | 2.45 | 726.79 | 1280 | 0.107 | 9.9e-09 |  | unavailable |
| petsc-cg-gamg float64 petsc-4 | 750.77 | 591.50 to 874.08 | 473.80 | 270.28 | 11 | 0.236 |  | 515 | peak resident memory of all ranks, Python included |
| pcg-refined float32 torch-cpu | 909.64 | 900.48 to 927.49 | 4.10 | 905.69 | 1881 | 0.063 | 1.4e-08 |  | unavailable |
| pcg float64 numpy | 1053.70 | 1021.29 to 1094.01 | 1.52 | 1051.47 | 1280 | 0.107 | 9.8e-09 | 13 | peak allocated by the solver |
| pcg-refined float32 numpy | 1345.83 | 1330.32 to 1383.56 | 4.51 | 1341.27 | 1881 | 0.062 | 1.4e-08 | 20 | peak allocated by the solver |

| not timed or not accurate | reason |
|---|---|
| pcg float32 numpy | no tolerance down to 1e-12 is accurate enough; closest 18.2 x the limit |
| pcg float32 torch-cpu | no tolerance down to 1e-12 is accurate enough; closest 17.5 x the limit |
| pcg float32 torch-mps | ValueError: PyTorch has no sparse matrices on Apple MPS |
| pcg-refined float32 torch-mps | ValueError: PyTorch has no sparse matrices on Apple MPS |

## Measured run times used for dispatch

Workers: 3 cpu (PETSc CG + GAMG, one rank, float64), 1 gpu (pcg torch-mps float32).

| job type | worker | alone, ms | all workers busy, ms | samples busy |
|---|---|---|---|---|
| diffusion3d-31 | cpu | 72.60 | 111.96 | 23 |
| diffusion3d-31 | gpu | 213.27 | 218.66 | 10 |
| diffusion3d-47 | cpu | 272.78 | 412.38 | 25 |
| diffusion3d-47 | gpu | 613.25 | 670.54 | 10 |
| diffusion3d-63 | cpu | 726.21 | 1102.58 | 24 |
| diffusion3d-63 | gpu | 345.73 | 468.20 | 10 |
| diffusion3d-79 | cpu | 1515.00 | 2284.71 | 28 |
| diffusion3d-79 | gpu | 1708.80 | 2054.71 | 10 |
| thermal1 | cpu | 232.01 | 352.01 | 23 |

| not eligible | reason |
|---|---|
| thermal1 on gpu | PyTorch has no sparse matrices on Apple MPS |

## Dispatch on held-out batches (measured), seed 2028

Job types never timed, only estimated: diffusion3d-39, diffusion3d-55, diffusion3d-71. Calibration batches: 9.

5 batches the profile never saw, 3 rounds each. Finish time fell inside the predicted interval in 9 of 20 cases (nominal 80%; rules on one batch are not independent). Prediction error: median 5.5%, worst 27.9%. Plans from one-at-a-time timings took 1.38 times as long as predicted.

| rule | measured time / earliest finish, median | best | worst | largest predicted gap to the optimum | optimum proved |
|---|---|---|---|---|---|
| fifo | 1.00 | 0.91 | 1.07 | 44.6% | 5 of 5 |
| greedy | 1.00 | 1.00 | 1.00 | 31.0% | 5 of 5 |
| lpt | 0.96 | 0.79 | 0.99 | 15.9% | 5 of 5 |
| optimised | 0.93 | 0.77 | 0.94 | 0.3% | 5 of 5 |

## Dispatch on held-out batches (measured), seed 2029

Job types never timed, only estimated: diffusion3d-43, diffusion3d-59, diffusion3d-75. Calibration batches: 19.

5 batches the profile never saw, 3 rounds each. Finish time fell inside the predicted interval in 19 of 20 cases (nominal 90%; rules on one batch are not independent). Prediction error: median 8.5%, worst 57.1%. Plans from one-at-a-time timings took 1.23 times as long as predicted.

| rule | measured time / earliest finish, median | best | worst | largest predicted gap to the optimum | optimum proved |
|---|---|---|---|---|---|
| fifo | 1.06 | 0.82 | 1.42 | 71.4% | 5 of 5 |
| greedy | 1.00 | 1.00 | 1.00 | 23.7% | 5 of 5 |
| lpt | 1.05 | 0.81 | 1.13 | 13.1% | 5 of 5 |
| optimised | 0.96 | 0.55 | 1.38 | 0.5% | 5 of 5 |

## Dispatch on held-out batches (measured), seed 2030

Job types never timed, only estimated: none. Calibration batches: 19.

5 batches the profile never saw, 3 rounds each. Finish time fell inside the predicted interval in 19 of 20 cases (nominal 90%; rules on one batch are not independent). Prediction error: median 5.4%, worst 15.0%. Plans from one-at-a-time timings took 1.56 times as long as predicted.

| rule | measured time / earliest finish, median | best | worst | largest predicted gap to the optimum | optimum proved |
|---|---|---|---|---|---|
| fifo | 0.97 | 0.86 | 1.06 | 52.8% | 5 of 5 |
| greedy | 1.00 | 1.00 | 1.00 | 52.6% | 5 of 5 |
| lpt | 0.95 | 0.65 | 1.10 | 29.9% | 5 of 5 |
| optimised | 0.81 | 0.63 | 0.91 | 0.0% | 5 of 5 |

