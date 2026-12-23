# Generated results

Log: 72 records, head 5f64d8037e0e. Rules label: FIA-2027-F1-SectionF-Iss02-2026-12-10/AppendixF2 (research label, not a compliance claim).
Independent research prototype on generic equations. Not an FIA tool, no compliance claim.

## Machine
```json
{
 "cpu": "Intel64 Family 6 Model 158 Stepping 10, GenuineIntel",
 "cpu_count": 6,
 "cuda_device": "NVIDIA GeForce GTX 960",
 "devices_available": [
  "cpu",
  "cuda"
 ],
 "git_commit": null,
 "git_dirty": false,
 "load_average": null,
 "machine": "AMD64",
 "numpy": "2.5.5",
 "platform": "Windows-11-10.0.22631-SP0",
 "power": null,
 "python": "3.13.14",
 "torch": "2.14.1+cu126",
 "torch_threads": 6
}
```

## GPU against CPU at equal accuracy (measured)

| n | best iterative CPU | ms | best GPU | ms | GPU speed-up [95% CI] | direct DST on CPU, ms |
|---|---|---|---|---|---|---|
| 127 | mg float32 numpy | 3.89 | mg float32 torch-cuda | 16.53 | 0.24 [0.23, 0.24] | 1.07 |
| 255 | mg float32 numpy | 16.34 | mg float32 torch-cuda | 27.44 | 0.60 [0.48, 0.69] | 3.57 |
| 511 | mg float32 torch-cpu | 109.75 | mg float64 torch-cuda | 61.17 | 1.79 [1.72, 1.89] | 22.77 |
| 1023 | mg-refined float32 torch-cpu | 1732.98 | mg float64 torch-cuda | 207.73 | 8.34 [6.25, 8.49] | 199.47 |
| 2047 | mg-refined float32 torch-cpu | 6278.26 | mg float64 torch-cuda | 711.85 | 8.82 [7.25, 9.32] | 493.38 |

## Float32 on CPU against float32 on GPU, same error (measured)

Every solve ends within 0.0001 (relative L2) of the CPU float64 answer. Medians over 6 new processes. Times include copies to and from the GPU. "First" is the first solve in a new process.

| n | backend | V-cycles | error against float64 | warm solve, ms | first solve, ms | copies, ms |
|---|---|---|---|---|---|---|
| 127 | numpy | 4 | 7.22e-05 | 4.66 | 4.82 | 0.03 |
| 127 | torch-cpu | 4 | 7.22e-05 | 8.33 | 34.48 | 0.05 |
| 127 | torch-cuda | 4 | 7.23e-05 | 15.88 | 483.83 | 0.39 |
| 255 | numpy | 5 | 1.76e-05 | 25.46 | 42.03 | 0.40 |
| 255 | torch-cpu | 5 | 1.75e-05 | 21.36 | 51.94 | 0.14 |
| 255 | torch-cuda | 5 | 1.77e-05 | 27.21 | 501.08 | 0.97 |
| 511 | numpy | 5 | 2.28e-05 | 233.85 | 229.78 | 3.35 |
| 511 | torch-cpu | 5 | 2.24e-05 | 58.57 | 91.86 | 1.07 |
| 511 | torch-cuda | 5 | 2.22e-05 | 36.69 | 459.94 | 2.61 |
| 1023 | numpy | 5 | 5.04e-05 | 1097.32 | 1094.52 | 13.81 |
| 1023 | torch-cpu | 5 | 6.13e-05 | 414.12 | 448.57 | 8.18 |
| 1023 | torch-cuda | 5 | 4.52e-05 | 73.14 | 499.85 | 12.51 |
| 2047 | numpy | 6 | 3.86e-05 | 5233.10 | 5440.55 | 53.39 |
| 2047 | torch-cpu | 6 | 4.28e-05 | 2592.33 | 2695.13 | 53.21 |
| 2047 | torch-cuda | 6 | 4.36e-05 | 316.53 | 763.08 | 76.73 |

| n | fastest CPU backend | GPU speed-up, warm [95% CI] | GPU speed-up, first solve [95% CI] |
|---|---|---|---|
| 127 | numpy | 0.29 [0.20, 0.33] | 0.01 [0.01, 0.01] |
| 255 | torch-cpu | 0.79 [0.52, 0.90] | 0.10 [0.08, 0.12] |
| 511 | torch-cpu | 1.60 [1.42, 1.96] | 0.20 [0.18, 0.23] |
| 1023 | torch-cpu | 5.66 [4.51, 6.45] | 0.90 [0.73, 1.18] |
| 2047 | torch-cpu | 8.19 [7.40, 9.02] | 3.53 [3.02, 3.99] |

## All matched-accuracy runs (measured)

| n | method | dtype | backend | median ms | 95% CI ms | iterations | error / discretisation error | Mpoints/s | status |
|---|---|---|---|---|---|---|---|---|---|
| 127 | dst | float64 | numpy | 1.07 | 1.01 to 1.18 | 1 | 1.000 |  | ok |
| 127 | mg | float32 | numpy | 3.89 | 3.82 to 4.06 | 4 | 1.024 |  | ok |
| 127 | mg-refined | float32 | numpy | 6.40 | 6.32 to 6.71 | 4 | 1.024 |  | ok |
| 127 | mg | float64 | numpy | 6.46 | 6.12 to 6.76 | 4 | 1.024 |  | ok |
| 127 | mg | float32 | torch-cpu | 11.05 | 10.63 to 11.49 | 4 | 1.023 |  | ok |
| 127 | mg | float64 | torch-cpu | 12.59 | 12.45 to 13.07 | 4 | 1.024 |  | ok |
| 127 | mg-refined | float32 | torch-cpu | 16.09 | 15.38 to 16.30 | 4 | 1.024 |  | ok |
| 127 | mg | float32 | torch-cuda | 16.53 | 16.32 to 17.18 | 4 | 1.023 |  | ok |
| 127 | mg | float64 | torch-cuda | 16.82 | 15.97 to 17.04 | 4 | 1.024 |  | ok |
| 127 | mg-refined | float32 | torch-cuda | 21.98 | 21.72 to 22.95 | 4 | 1.024 |  | ok |
| 127 | cg | float64 | numpy | 52.24 | 50.68 to 53.28 | 287 | 0.998 |  | ok |
| 127 | cg | float64 | torch-cpu | 93.66 | 91.84 to 94.27 | 287 | 0.998 |  | ok |
| 127 | cg | float64 | torch-cuda | 160.68 | 157.12 to 168.83 | 287 | 0.998 |  | ok |
| 255 | dst | float64 | numpy | 3.57 | 3.21 to 4.58 | 1 | 1.000 |  | ok |
| 255 | mg | float32 | numpy | 16.34 | 13.86 to 19.31 | 5 | 1.024 |  | ok |
| 255 | mg-refined | float32 | numpy | 25.47 | 24.59 to 27.51 | 5 | 1.022 |  | ok |
| 255 | mg | float32 | torch-cuda | 27.44 | 26.51 to 30.59 | 5 | 1.023 |  | ok |
| 255 | mg | float32 | torch-cpu | 27.48 | 26.59 to 29.65 | 5 | 1.025 |  | ok |
| 255 | mg | float64 | torch-cuda | 28.00 | 27.19 to 30.28 | 5 | 1.022 |  | ok |
| 255 | mg | float64 | numpy | 36.07 | 32.40 to 44.53 | 5 | 1.022 |  | ok |
| 255 | mg-refined | float32 | torch-cuda | 39.02 | 35.73 to 47.59 | 5 | 1.022 |  | ok |
| 255 | mg | float64 | torch-cpu | 39.46 | 34.27 to 42.20 | 5 | 1.022 |  | ok |
| 255 | mg-refined | float32 | torch-cpu | 39.54 | 35.71 to 41.64 | 5 | 1.022 |  | ok |
| 255 | cg | float64 | torch-cuda | 461.75 | 453.07 to 480.25 | 623 | 1.000 |  | ok |
| 255 | cg | float64 | torch-cpu | 665.60 | 570.23 to 794.30 | 623 | 1.000 |  | ok |
| 255 | cg | float64 | numpy | 1139.64 | 1043.71 to 1264.34 | 623 | 1.000 |  | ok |
| 511 | dst | float64 | numpy | 22.77 | 20.27 to 31.09 | 1 | 1.000 |  | ok |
| 511 | mg | float64 | torch-cuda | 61.17 | 58.63 to 63.35 | 6 | 1.015 |  | ok |
| 511 | mg | float32 | torch-cuda | 92.19 | 89.24 to 99.25 | 12 | 1.026 |  | ok |
| 511 | mg | float32 | torch-cpu | 109.75 | 106.12 to 115.95 | 7 | 1.026 |  | ok |
| 511 | mg-refined | float32 | torch-cuda | 185.27 | 143.94 to 202.05 | 6 | 1.015 |  | ok |
| 511 | mg-refined | float32 | torch-cpu | 193.02 | 185.97 to 196.74 | 6 | 1.015 |  | ok |
| 511 | mg | float64 | torch-cpu | 232.77 | 215.36 to 241.11 | 6 | 1.015 |  | ok |
| 511 | mg | float32 | numpy | 283.95 | 164.91 to 321.77 | 7 | 1.046 |  | ok |
| 511 | mg-refined | float32 | numpy | 320.99 | 244.95 to 369.70 | 6 | 1.015 |  | ok |
| 511 | mg | float64 | numpy | 637.17 | 605.93 to 712.99 | 6 | 1.015 |  | ok |
| 1023 | dst | float64 | numpy | 199.47 | 170.69 to 204.01 | 1 | 1.000 |  | ok |
| 1023 | mg | float64 | torch-cuda | 207.73 | 203.73 to 273.84 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | torch-cuda | 1495.55 | 1443.56 to 1737.54 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | torch-cpu | 1732.98 | 1690.62 to 1761.13 | 8 | 1.000 |  | ok |
| 1023 | mg | float64 | torch-cpu | 1828.56 | 1780.48 to 1881.55 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | numpy | 3362.88 | 3302.42 to 3378.52 | 8 | 1.000 |  | ok |
| 1023 | mg | float64 | numpy | 6308.94 | 6188.70 to 6414.66 | 8 | 1.000 |  | ok |
| 1023 | mg | float32 | numpy |  |  |  | 2.480 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 2.48 x discretisation error |
| 1023 | mg | float32 | torch-cpu |  |  |  | 2.133 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 2.13 x discretisation error |
| 1023 | mg | float32 | torch-cuda |  |  |  | 2.234 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 2.23 x discretisation error |
| 2047 | dst | float64 | numpy | 493.38 | 485.02 to 552.31 | 1 | 1.000 |  | ok |
| 2047 | mg | float64 | torch-cuda | 711.85 | 700.35 to 877.86 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | torch-cuda | 3532.08 | 3388.89 to 3813.21 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | torch-cpu | 6278.26 | 6075.76 to 6624.66 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | torch-cpu | 6855.69 | 6613.43 to 7221.60 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | numpy | 9010.89 | 8348.69 to 9307.96 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | numpy | 15112.86 | 14694.29 to 16152.48 | 8 | 1.005 |  | ok |
| 2047 | mg | float32 | numpy |  |  |  | 9.404 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 9.40 x discretisation error |
| 2047 | mg | float32 | torch-cpu |  |  |  | 18.121 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 18.12 x discretisation error |
| 2047 | mg | float32 | torch-cuda |  |  |  | 14.410 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 14.41 x discretisation error |

## Raw stencil kernel, float32 (measured; not a time to solution)

| n | method | dtype | backend | median ms | 95% CI ms | iterations | error / discretisation error | Mpoints/s | status |
|---|---|---|---|---|---|---|---|---|---|
| 255 | jacobi | float32 | torch-cuda | 13.26 | 13.06 to 13.67 | 100 |  | 490 | ok |
| 255 | jacobi | float32 | numpy | 13.41 | 12.15 to 15.73 | 100 |  | 485 | ok |
| 255 | jacobi | float32 | torch-cpu | 16.65 | 14.20 to 20.42 | 100 |  | 391 | ok |
| 1023 | jacobi | float32 | torch-cuda | 79.12 | 78.71 to 80.00 | 100 |  | 1323 | ok |
| 1023 | jacobi | float32 | torch-cpu | 953.45 | 831.60 to 1174.85 | 100 |  | 110 | ok |
| 1023 | jacobi | float32 | numpy | 979.09 | 802.47 to 1022.63 | 100 |  | 107 | ok |
| 2047 | jacobi | float32 | torch-cuda | 305.58 | 305.42 to 306.66 | 100 |  | 1371 | ok |
| 2047 | jacobi | float32 | torch-cpu | 3602.56 | 3575.60 to 3824.59 | 100 |  | 116 | ok |
| 2047 | jacobi | float32 | numpy | 8157.79 | 7516.21 to 9016.77 | 100 |  | 51 | ok |

## Cavity flow per backend (measured)

| n | method | dtype | backend | median ms | 95% CI ms | iterations | error / discretisation error | Mpoints/s | status |
|---|---|---|---|---|---|---|---|---|---|
| 128 | cavity | float32 | numpy | 10079.87 |  |  |  |  | ok |
| 128 | cavity | float32 | torch-cpu | 13527.13 |  |  |  |  | ok |
| 128 | cavity | float64 | torch-cuda | 14826.90 |  |  |  |  | ok |
| 128 | cavity | float32 | torch-cuda | 15173.90 |  |  |  |  | ok |
| 128 | cavity | float64 | torch-cpu | 15242.92 |  |  |  |  | ok |
| 128 | cavity | float64 | numpy | 16387.17 |  |  |  |  | ok |

