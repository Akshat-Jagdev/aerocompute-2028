# Generated results

Log: 83 records, head 26f02dc23f6a. Rules label: FIA-2027-F1-SectionF-Iss02-2026-12-10/AppendixF2 (research label, not a compliance claim).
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
 "git_commit": "fb87e65",
 "git_dirty": false,
 "load_average": 23.90234375,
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
| 511 | mg-refined float32 numpy | 30.39 | mg float32 torch-mps | 35.95 | 0.85 [0.80, 0.90] | 2.47 | 8 |
| 1023 | mg-refined float32 torch-cpu | 138.40 | mg-refined float32 torch-mps | 157.92 | 0.88 [0.87, 0.89] | 10.82 | 8 |
| 2047 | mg-refined float32 torch-cpu | 682.24 | mg-refined float32 torch-mps | 645.84 | 1.06 [0.95, 1.08] | 53.15 | 8 |

## All matched-accuracy runs (measured)

| n | method | dtype | backend | median ms | 95% CI ms | iterations | error / discretisation error | Mpoints/s | status |
|---|---|---|---|---|---|---|---|---|---|
| 511 | dst-mt | float64 | numpy | 2.47 | 2.34 to 2.56 | 1 | 1.000 |  | ok |
| 511 | dst | float64 | numpy | 4.87 | 4.70 to 4.96 | 1 | 1.000 |  | ok |
| 511 | mg-refined | float32 | numpy | 30.39 | 29.35 to 31.59 | 6 | 1.015 |  | ok |
| 511 | mg-refined | float32 | torch-cpu | 31.55 | 31.41 to 31.98 | 6 | 1.015 |  | ok |
| 511 | mg | float64 | torch-cpu | 33.19 | 32.67 to 33.82 | 6 | 1.015 |  | ok |
| 511 | mg | float32 | torch-mps | 35.95 | 34.12 to 36.87 | 9 | 1.029 |  | ok |
| 511 | mg | float32 | numpy | 36.97 | 35.67 to 38.34 | 9 | 1.029 |  | ok |
| 511 | mg | float32 | torch-cpu | 37.78 | 37.63 to 38.39 | 9 | 1.029 |  | ok |
| 511 | mg-refined | float32 | torch-mps | 44.35 | 43.83 to 45.09 | 6 | 1.015 |  | ok |
| 511 | mg | float64 | numpy | 48.52 | 47.66 to 49.82 | 6 | 1.015 |  | ok |
| 1023 | dst-mt | float64 | numpy | 10.82 | 10.09 to 11.07 | 1 | 1.000 |  | ok |
| 1023 | dst | float64 | numpy | 24.29 | 22.91 to 24.98 | 1 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | torch-cpu | 138.40 | 137.61 to 140.24 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | torch-mps | 157.92 | 157.35 to 159.12 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | numpy | 171.90 | 167.36 to 174.85 | 8 | 1.000 |  | ok |
| 1023 | mg | float64 | torch-cpu | 208.02 | 206.99 to 221.27 | 8 | 1.000 |  | ok |
| 1023 | mg | float64 | numpy | 274.35 | 266.92 to 279.39 | 8 | 1.000 |  | ok |
| 1023 | mg | float32 | numpy |  |  |  | 4.175 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 1023 | mg | float32 | torch-cpu |  |  |  | 4.175 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 1023 | mg | float32 | torch-mps |  |  |  | 4.175 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 2047 | dst-mt | float64 | numpy | 53.15 | 49.66 to 71.10 | 1 | 1.000 |  | ok |
| 2047 | dst | float64 | numpy | 132.33 | 124.76 to 176.25 | 1 | 1.000 |  | ok |
| 2047 | mg-refined | float32 | torch-mps | 645.84 | 631.83 to 695.97 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | torch-cpu | 682.24 | 650.05 to 696.49 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | numpy | 725.79 | 686.58 to 747.98 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | torch-cpu | 912.87 | 897.11 to 961.88 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | numpy | 1274.04 | 1148.11 to 1596.32 | 8 | 1.005 |  | ok |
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

Each run solves the same right-hand side with fresh set-up. Solve-only times exclude set-up. Reuse across different right-hand sides was not measured. Ratios above 1 mean the GPU was faster.

| workload | unknowns | fastest CPU, one right-hand side, set-up + solve | ms | fastest GPU | ms | GPU speed-up [95% CI] |
|---|---|---|---|---|---|---|
| diffusion3d-31 | 29791 | pcg float32 torch-cpu | 14.30 | pcg float32 torch-mps | 205.98 | 0.07 [0.06, 0.07] |
| diffusion3d-63 | 250047 | pcg float32 torch-cpu | 168.68 | pcg float32 torch-mps | 369.44 | 0.46 [0.45, 0.47] |
| diffusion3d-95 | 857375 | pcg float32 torch-cpu | 720.51 | pcg float32 torch-mps | 1470.33 | 0.49 [0.47, 0.51] |
| thermal1 | 82654 | petsc-cg-gamg float64 petsc-1 | 199.21 |  |  |  |

| workload | unknowns | fastest CPU, solve only | ms | fastest GPU | ms | GPU speed-up [95% CI] |
|---|---|---|---|---|---|---|
| diffusion3d-31 | 29791 | petsc-cg-gamg float64 petsc-1 | 4.46 | pcg float32 torch-mps | 203.91 | 0.02 [0.02, 0.02] |
| diffusion3d-63 | 250047 | petsc-cg-gamg float64 petsc-2 | 60.21 | pcg float32 torch-mps | 363.79 | 0.17 [0.15, 0.17] |
| diffusion3d-95 | 857375 | petsc-cg-gamg float64 petsc-2 | 251.26 | pcg float32 torch-mps | 1437.05 | 0.17 [0.16, 0.19] |
| thermal1 | 82654 | petsc-cg-gamg float64 petsc-2 | 47.37 |  |  |  |

### diffusion3d-31

Reference residual 7.6e-13. PETSc's independent answer differs by 3.2e-13 (relative).

| case | total, ms | 95% CI, ms | set-up, ms | solve, ms | iterations | error / limit | independent residual | memory, MB | memory is |
|---|---|---|---|---|---|---|---|---|---|
| pcg float32 torch-cpu | 14.30 | 12.53 to 22.16 | 0.38 | 13.84 | 78 | 0.954 | 9.8e-05 |  | unavailable |
| pcg float32 numpy | 14.36 | 12.80 to 28.23 | 0.42 | 13.99 | 78 | 0.954 | 9.8e-05 | 2 | peak allocated by the solver |
| pcg-refined float32 numpy | 14.75 | 12.94 to 33.98 | 0.44 | 14.31 | 78 | 0.954 | 9.8e-05 | 4 | peak allocated by the solver |
| pcg-refined float32 torch-cpu | 17.51 | 13.17 to 34.50 | 0.66 | 16.85 | 78 | 0.954 | 9.8e-05 |  | unavailable |
| pcg float64 torch-cpu | 18.92 | 18.23 to 30.00 | 0.56 | 18.66 | 78 | 0.954 | 9.7e-05 |  | unavailable |
| pcg float64 numpy | 23.73 | 21.43 to 47.29 | 0.44 | 23.27 | 78 | 0.954 | 9.7e-05 | 3 | peak allocated by the solver |
| petsc-cg-gamg float64 petsc-2 | 51.26 | 40.47 to 56.71 | 47.19 | 5.45 | 3 | 0.971 | 4.8e-03 | 183 | peak resident memory of all ranks, Python included |
| petsc-cg-gamg float64 petsc-1 | 54.39 | 53.81 to 54.63 | 49.77 | 4.46 | 3 | 0.989 | 4.9e-03 | 97 | peak resident memory of all ranks, Python included |
| pcg float32 torch-mps | 205.98 | 193.87 to 251.03 | 2.37 | 203.91 | 78 | 0.954 | 9.8e-05 |  | unavailable |
| pcg-refined float32 torch-mps | 210.58 | 199.16 to 253.16 | 2.87 | 207.56 | 78 | 0.954 | 9.8e-05 |  | unavailable |
| petsc-cg-gamg float64 petsc-4 | 372.98 | 206.62 to 437.43 | 289.33 | 57.94 | 3 | 0.944 | 4.7e-03 | 337 | peak resident memory of all ranks, Python included |

### diffusion3d-63

Reference residual 8.7e-13. PETSc's independent answer differs by 5.8e-13 (relative).

| case | total, ms | 95% CI, ms | set-up, ms | solve, ms | iterations | error / limit | independent residual | memory, MB | memory is |
|---|---|---|---|---|---|---|---|---|---|
| pcg float32 torch-cpu | 168.68 | 166.22 to 174.04 | 1.92 | 165.62 | 174 | 0.952 | 1.7e-05 |  | unavailable |
| pcg float32 numpy | 218.64 | 203.24 to 222.90 | 2.43 | 214.61 | 174 | 0.952 | 1.7e-05 | 15 | peak allocated by the solver |
| pcg float64 torch-cpu | 273.21 | 259.18 to 277.54 | 2.70 | 271.28 | 174 | 0.952 | 9.8e-06 |  | unavailable |
| pcg-refined float32 torch-cpu | 297.32 | 279.75 to 306.42 | 3.81 | 292.04 | 303 | 0.952 | 1.0e-08 |  | unavailable |
| pcg-refined float32 numpy | 351.91 | 342.20 to 385.95 | 3.13 | 345.77 | 303 | 0.952 | 1.0e-08 | 33 | peak allocated by the solver |
| pcg float32 torch-mps | 369.44 | 348.95 to 423.36 | 5.65 | 363.79 | 174 | 0.952 | 1.7e-05 |  | unavailable |
| pcg float64 numpy | 396.51 | 376.94 to 427.39 | 2.73 | 393.63 | 174 | 0.952 | 9.8e-06 | 26 | peak allocated by the solver |
| petsc-cg-gamg float64 petsc-2 | 448.22 | 434.98 to 474.34 | 393.27 | 60.21 | 5 | 0.961 | 9.6e-05 | 575 | peak resident memory of all ranks, Python included |
| petsc-cg-gamg float64 petsc-1 | 596.29 | 574.54 to 606.05 | 511.64 | 83.62 | 6 | 0.954 | 1.5e-05 | 352 | peak resident memory of all ranks, Python included |
| pcg-refined float32 torch-mps | 681.74 | 565.18 to 760.10 | 9.55 | 677.08 | 303 | 0.952 | 1.0e-08 |  | unavailable |
| petsc-cg-gamg float64 petsc-4 | 1521.11 | 1433.69 to 1766.04 | 1302.85 | 252.87 | 5 | 0.955 | 8.8e-05 | 772 | peak resident memory of all ranks, Python included |

### diffusion3d-95

Reference residual 9.9e-13. PETSc's independent answer differs by 8.4e-13 (relative).

| case | total, ms | 95% CI, ms | set-up, ms | solve, ms | iterations | error / limit | independent residual | memory, MB | memory is |
|---|---|---|---|---|---|---|---|---|---|
| pcg float32 torch-cpu | 720.51 | 679.52 to 777.80 | 6.51 | 714.90 | 257 | 0.954 | 2.3e-05 |  | unavailable |
| pcg float32 numpy | 1098.19 | 991.68 to 1117.77 | 10.03 | 1088.24 | 257 | 0.954 | 2.3e-05 | 51 | peak allocated by the solver |
| pcg-refined float32 torch-cpu | 1327.52 | 1225.28 to 1374.25 | 11.39 | 1301.37 | 449 | 0.952 | 1.1e-08 |  | unavailable |
| pcg float32 torch-mps | 1470.33 | 1442.24 to 1587.42 | 26.71 | 1437.05 | 257 | 0.954 | 2.3e-05 |  | unavailable |
| petsc-cg-gamg float64 petsc-2 | 1646.36 | 1503.70 to 1891.34 | 1395.09 | 251.26 | 6 | 0.964 | 2.7e-05 | 1232 | peak resident memory of all ranks, Python included |
| pcg-refined float32 numpy | 1854.75 | 1806.26 to 1939.16 | 11.19 | 1845.07 | 449 | 0.952 | 1.1e-08 | 113 | peak allocated by the solver |
| pcg float64 torch-cpu | 1892.94 | 1838.60 to 2062.90 | 8.84 | 1884.37 | 257 | 0.954 | 9.4e-06 |  | unavailable |
| pcg float64 numpy | 2039.82 | 1968.08 to 2192.84 | 9.32 | 2028.53 | 257 | 0.954 | 9.4e-06 | 89 | peak allocated by the solver |
| petsc-cg-gamg float64 petsc-1 | 2217.11 | 2122.97 to 2303.13 | 1922.79 | 302.44 | 6 | 0.959 | 2.9e-05 | 844 | peak resident memory of all ranks, Python included |
| pcg-refined float32 torch-mps | 2631.87 | 2563.01 to 2760.60 | 25.73 | 2609.46 | 449 | 0.952 | 1.1e-08 |  | unavailable |
| petsc-cg-gamg float64 petsc-4 | 3257.36 | 3015.38 to 3441.16 | 2514.77 | 719.55 | 6 | 0.957 | 2.1e-05 | 1436 | peak resident memory of all ranks, Python included |

### thermal1

Reference residual 1.0e-12. PETSc's independent answer differs by 8.5e-12 (relative).

| case | total, ms | 95% CI, ms | set-up, ms | solve, ms | iterations | error / limit | independent residual | memory, MB | memory is |
|---|---|---|---|---|---|---|---|---|---|
| petsc-cg-gamg float64 petsc-1 | 199.21 | 197.11 to 206.37 | 137.97 | 61.79 | 11 | 0.554 | 6.7e-08 | 170 | peak resident memory of all ranks, Python included |
| petsc-cg-gamg float64 petsc-2 | 201.11 | 185.75 to 223.34 | 150.62 | 47.37 | 11 | 0.334 | 6.2e-08 | 357 | peak resident memory of all ranks, Python included |
| pcg float64 torch-cpu | 762.89 | 725.23 to 785.42 | 2.82 | 760.03 | 1280 | 0.107 | 9.9e-09 |  | unavailable |
| petsc-cg-gamg float64 petsc-4 | 954.26 | 819.35 to 1072.06 | 653.81 | 296.04 | 11 | 0.236 | 4.6e-08 | 497 | peak resident memory of all ranks, Python included |
| pcg-refined float32 torch-cpu | 957.36 | 940.44 to 976.21 | 4.20 | 952.15 | 1881 | 0.063 | 1.4e-08 |  | unavailable |
| pcg float64 numpy | 1103.81 | 1068.19 to 1164.12 | 1.69 | 1102.50 | 1280 | 0.107 | 9.8e-09 | 13 | peak allocated by the solver |
| pcg-refined float32 numpy | 1386.81 | 1358.45 to 1444.42 | 4.71 | 1383.26 | 1881 | 0.062 | 1.4e-08 | 20 | peak allocated by the solver |

| not timed or not accurate | reason |
|---|---|
| pcg float32 numpy | no tolerance down to 1e-12 is accurate enough; closest checkpoint 18.2 x the limit |
| pcg float32 torch-cpu | no tolerance down to 1e-12 is accurate enough; closest checkpoint 17.5 x the limit |
| pcg float32 torch-mps | ValueError: PyTorch has no sparse matrices on Apple MPS |
| pcg-refined float32 torch-mps | ValueError: PyTorch has no sparse matrices on Apple MPS |

## Measured run times used for dispatch

Workers: 3 cpu (PETSc CG + GAMG, one rank, float64), 1 gpu (pcg torch-mps float32).

| job type | worker | alone, ms | all workers busy, ms | samples busy |
|---|---|---|---|---|
| diffusion3d-31 | cpu | 80.95 | 123.48 | 22 |
| diffusion3d-31 | gpu | 233.58 | 234.02 | 10 |
| diffusion3d-47 | cpu | 360.27 | 488.91 | 25 |
| diffusion3d-47 | gpu | 782.74 | 661.03 | 10 |
| diffusion3d-63 | cpu | 896.30 | 1277.79 | 24 |
| diffusion3d-63 | gpu | 438.37 | 452.36 | 10 |
| diffusion3d-79 | cpu | 1879.50 | 2569.09 | 23 |
| diffusion3d-79 | gpu | 2395.46 | 2040.74 | 10 |
| thermal1 | cpu | 274.14 | 417.74 | 21 |

| not eligible | reason |
|---|---|
| thermal1 on gpu | PyTorch has no sparse matrices on Apple MPS |

## Dispatch on held-out batches (measured), seed 2031

Job types never timed, only estimated: diffusion3d-43, diffusion3d-59, diffusion3d-75. Calibration batches: 19.

Coverage: 20 fresh random batches, one run each, optimised rule: 16 finished inside the interval (aimed for 90%). Prediction error: median 8.3%, worst 58.3%.

Rules: 7 other batches, 3 rounds each. Measured over predicted time, median: 1.09 when planned from times under load, 1.54 from solo times.

| rule | measured time / earliest finish, median | best | worst | largest predicted gap to the optimum | optimum proved |
|---|---|---|---|---|---|
| fifo | 1.10 | 0.59 | 1.22 | 61.5% | 7 of 7 |
| greedy | 1.00 | 1.00 | 1.00 | 47.9% | 7 of 7 |
| lpt | 0.86 | 0.57 | 2.16 | 14.5% | 7 of 7 |
| optimised | 0.84 | 0.73 | 1.03 | 0.0% | 7 of 7 |
| optimised-solo | 0.89 | 0.68 | 1.04 |  | 0 of 7 |

## Dispatch on held-out batches (measured), seed 2032

Job types never timed, only estimated: none. Calibration batches: 19.

Coverage: 20 fresh random batches, one run each, optimised rule: 10 finished inside the interval (aimed for 90%). Prediction error: median 8.1%, worst 43.8%.

Rules: 7 other batches, 3 rounds each. Measured over predicted time, median: 1.05 when planned from times under load, 1.34 from solo times.

| rule | measured time / earliest finish, median | best | worst | largest predicted gap to the optimum | optimum proved |
|---|---|---|---|---|---|
| fifo | 1.07 | 0.88 | 1.12 | 36.1% | 7 of 7 |
| greedy | 1.00 | 1.00 | 1.00 | 26.0% | 7 of 7 |
| lpt | 0.86 | 0.83 | 1.01 | 8.1% | 7 of 7 |
| optimised | 0.88 | 0.79 | 1.02 | 1.2% | 7 of 7 |
| optimised-solo | 0.94 | 0.80 | 1.04 |  | 0 of 7 |

