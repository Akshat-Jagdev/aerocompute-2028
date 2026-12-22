# Generated results

Log: 160 records, head 9731398db327. Rules label: FIA-2027-F1-SectionF-Iss02-2026-12-10/AppendixF2 (research label, not a compliance claim).
Independent research prototype on generic equations. Not an FIA tool, no compliance claim.

## Machine
```json
{
 "cpu": "Apple M1",
 "cpu_count": 8,
 "devices_available": [
  "cpu",
  "mps"
 ],
 "git_commit": "96f3a5d",
 "git_dirty": false,
 "load_average": 2.15771484375,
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

| n | best iterative CPU | ms | best GPU | ms | GPU speed-up [95% CI] | direct DST on CPU, ms |
|---|---|---|---|---|---|---|
| 127 | mg float32 numpy | 1.44 | mg-refined float32 torch-mps | 8.78 | 0.16 [0.16, 0.17] | 0.31 |
| 255 | mg float32 numpy | 5.27 | mg float32 torch-mps | 15.61 | 0.34 [0.32, 0.35] | 1.04 |
| 511 | mg-refined float32 numpy | 26.99 | mg-refined float32 torch-mps | 43.51 | 0.62 [0.61, 0.63] | 4.41 |
| 1023 | mg-refined float32 torch-cpu | 135.01 | mg-refined float32 torch-mps | 152.57 | 0.88 [0.87, 0.90] | 20.68 |
| 2047 | mg-refined float32 torch-cpu | 633.88 | mg-refined float32 torch-mps | 629.46 | 1.01 [1.00, 1.02] | 122.78 |

## Repeatability between sessions (measured)

40 cases were run in two separate sessions. Newest median divided by the previous one: 38 of 40 within 5%. Largest changes:

| n | case | ratio |
|---|---|---|
| 255 | dst float64 numpy | 0.95 |
| 127 | dst float64 numpy | 0.95 |
| 1023 | mg float64 torch-cpu | 0.95 |
| 511 | mg-refined float32 torch-mps | 0.95 |
| 1023 | mg-refined float32 torch-mps | 0.95 |

## Float32 on CPU against float32 on GPU, same error (measured)

Every solve ends within 0.0001 (relative L2) of the CPU float64 answer. Medians over 6 new processes. Times include copies to and from the GPU. "First" is the first solve in a new process.

| n | backend | V-cycles | error against float64 | warm solve, ms | first solve, ms | copies, ms |
|---|---|---|---|---|---|---|
| 127 | numpy | 4 | 7.22e-05 | 1.43 | 1.58 | 0.02 |
| 127 | torch-cpu | 4 | 7.22e-05 | 2.11 | 11.25 | 0.02 |
| 127 | torch-mps | 4 | 7.22e-05 | 9.09 | 123.71 | 0.87 |
| 255 | numpy | 5 | 1.74e-05 | 5.21 | 5.47 | 0.03 |
| 255 | torch-cpu | 5 | 1.74e-05 | 9.49 | 19.24 | 0.03 |
| 255 | torch-mps | 5 | 1.74e-05 | 11.81 | 131.22 | 0.86 |
| 511 | numpy | 5 | 2.27e-05 | 18.58 | 19.07 | 0.10 |
| 511 | torch-cpu | 5 | 2.27e-05 | 21.25 | 31.47 | 0.11 |
| 511 | torch-mps | 5 | 2.27e-05 | 15.88 | 142.01 | 1.06 |
| 1023 | numpy | 5 | 4.06e-05 | 74.38 | 77.80 | 0.62 |
| 1023 | torch-cpu | 5 | 4.06e-05 | 62.83 | 74.57 | 0.64 |
| 1023 | torch-mps | 5 | 4.06e-05 | 70.07 | 187.47 | 3.12 |
| 2047 | numpy | 5 | 9.85e-05 | 335.27 | 346.23 | 3.00 |
| 2047 | torch-cpu | 5 | 9.85e-05 | 316.03 | 330.59 | 3.07 |
| 2047 | torch-mps | 5 | 9.85e-05 | 284.96 | 410.07 | 9.65 |

| n | fastest CPU backend | GPU speed-up, warm [95% CI] | GPU speed-up, first solve [95% CI] |
|---|---|---|---|
| 127 | numpy | 0.16 [0.15, 0.16] | 0.01 [0.01, 0.01] |
| 255 | numpy | 0.44 [0.39, 0.50] | 0.04 [0.04, 0.04] |
| 511 | numpy | 1.17 [1.16, 1.18] | 0.13 [0.13, 0.14] |
| 1023 | torch-cpu | 0.90 [0.89, 0.91] | 0.40 [0.39, 0.40] |
| 2047 | torch-cpu | 1.11 [1.11, 1.11] | 0.81 [0.70, 0.81] |

## Where one refined multigrid cycle spends its time (measured)

| n | backend | float32 V-cycle, ms | float64 work on host, ms | copy both ways, ms |
|---|---|---|---|---|
| 63 | numpy | 0.10 | 0.02 | 0.00 |
| 63 | torch-cpu | 0.20 | 0.02 | 0.00 |
| 63 | torch-mps | 0.98 | 0.02 | 0.47 |
| 255 | numpy | 0.91 | 0.21 | 0.01 |
| 255 | torch-cpu | 1.61 | 0.22 | 0.01 |
| 255 | torch-mps | 1.61 | 0.22 | 0.64 |
| 1023 | numpy | 12.87 | 3.73 | 0.27 |
| 1023 | torch-cpu | 10.78 | 3.76 | 0.32 |
| 1023 | torch-mps | 11.30 | 3.99 | 1.34 |
| 2047 | numpy | 58.88 | 17.21 | 1.46 |
| 2047 | torch-cpu | 53.40 | 16.98 | 1.45 |
| 2047 | torch-mps | 46.53 | 17.05 | 3.83 |

## All matched-accuracy runs (measured)

| n | method | dtype | backend | median ms | 95% CI ms | iterations | error / discretisation error | Mpoints/s | status |
|---|---|---|---|---|---|---|---|---|---|
| 127 | dst | float64 | numpy | 0.31 | 0.30 to 0.32 | 1 | 1.000 |  | ok |
| 127 | mg | float32 | numpy | 1.44 | 1.42 to 1.48 | 4 | 1.025 |  | ok |
| 127 | mg-refined | float32 | numpy | 1.68 | 1.66 to 1.71 | 4 | 1.024 |  | ok |
| 127 | mg | float32 | torch-cpu | 2.14 | 2.11 to 2.17 | 4 | 1.025 |  | ok |
| 127 | mg | float64 | numpy | 2.24 | 2.22 to 2.25 | 4 | 1.024 |  | ok |
| 127 | mg-refined | float32 | torch-cpu | 2.34 | 2.32 to 2.45 | 4 | 1.024 |  | ok |
| 127 | mg | float64 | torch-cpu | 2.38 | 2.35 to 2.39 | 4 | 1.024 |  | ok |
| 127 | mg-refined | float32 | torch-mps | 8.78 | 8.47 to 8.83 | 4 | 1.024 |  | ok |
| 127 | mg | float32 | torch-mps | 9.32 | 9.10 to 9.52 | 4 | 1.025 |  | ok |
| 127 | cg | float64 | torch-cpu | 25.21 | 25.14 to 25.30 | 287 | 0.998 |  | ok |
| 127 | cg | float64 | numpy | 26.90 | 26.80 to 26.97 | 287 | 0.998 |  | ok |
| 255 | dst | float64 | numpy | 1.04 | 1.03 to 1.07 | 1 | 1.000 |  | ok |
| 255 | mg | float32 | numpy | 5.27 | 5.24 to 5.31 | 5 | 1.026 |  | ok |
| 255 | mg-refined | float32 | numpy | 6.26 | 6.23 to 6.28 | 5 | 1.022 |  | ok |
| 255 | mg | float32 | torch-cpu | 9.52 | 9.43 to 9.59 | 5 | 1.026 |  | ok |
| 255 | mg | float64 | numpy | 9.69 | 9.66 to 9.73 | 5 | 1.022 |  | ok |
| 255 | mg-refined | float32 | torch-cpu | 10.08 | 9.96 to 10.16 | 5 | 1.022 |  | ok |
| 255 | mg | float64 | torch-cpu | 10.83 | 10.67 to 10.87 | 5 | 1.022 |  | ok |
| 255 | mg | float32 | torch-mps | 15.61 | 15.12 to 16.42 | 5 | 1.026 |  | ok |
| 255 | mg-refined | float32 | torch-mps | 17.09 | 16.82 to 17.23 | 5 | 1.022 |  | ok |
| 255 | cg | float64 | numpy | 205.49 | 204.89 to 206.31 | 623 | 1.000 |  | ok |
| 255 | cg | float64 | torch-cpu | 272.69 | 272.51 to 273.45 | 623 | 1.000 |  | ok |
| 511 | dst | float64 | numpy | 4.41 | 4.37 to 4.88 | 1 | 1.000 |  | ok |
| 511 | mg-refined | float32 | numpy | 26.99 | 26.85 to 27.10 | 6 | 1.015 |  | ok |
| 511 | mg-refined | float32 | torch-cpu | 30.92 | 30.69 to 31.02 | 6 | 1.015 |  | ok |
| 511 | mg | float64 | torch-cpu | 31.87 | 31.59 to 32.22 | 6 | 1.015 |  | ok |
| 511 | mg | float64 | numpy | 43.28 | 43.15 to 43.56 | 6 | 1.015 |  | ok |
| 511 | mg-refined | float32 | torch-mps | 43.51 | 43.01 to 43.89 | 6 | 1.015 |  | ok |
| 511 | mg | float32 | numpy |  |  |  | 1.061 |  | FAILED: no reachable tolerance meets the accuracy target; closest stopping point 1.06 x discretisation error |
| 511 | mg | float32 | torch-cpu |  |  |  | 1.061 |  | FAILED: no reachable tolerance meets the accuracy target; closest stopping point 1.06 x discretisation error |
| 511 | mg | float32 | torch-mps |  |  |  | 1.061 |  | FAILED: no reachable tolerance meets the accuracy target; closest stopping point 1.06 x discretisation error |
| 1023 | dst | float64 | numpy | 20.68 | 20.62 to 20.81 | 1 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | torch-cpu | 135.01 | 133.97 to 135.83 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | numpy | 151.36 | 149.86 to 152.08 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | torch-mps | 152.57 | 150.65 to 154.29 | 8 | 1.000 |  | ok |
| 1023 | mg | float64 | torch-cpu | 198.22 | 195.58 to 202.22 | 8 | 1.000 |  | ok |
| 1023 | mg | float64 | numpy | 239.18 | 237.43 to 242.59 | 8 | 1.000 |  | ok |
| 1023 | mg | float32 | numpy |  |  |  | 4.175 |  | FAILED: no reachable tolerance meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 1023 | mg | float32 | torch-cpu |  |  |  | 4.175 |  | FAILED: no reachable tolerance meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 1023 | mg | float32 | torch-mps |  |  |  | 4.175 |  | FAILED: no reachable tolerance meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 2047 | dst | float64 | numpy | 122.78 | 122.62 to 123.38 | 1 | 1.000 |  | ok |
| 2047 | mg-refined | float32 | torch-mps | 629.46 | 619.08 to 635.61 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | torch-cpu | 633.88 | 633.22 to 640.09 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | numpy | 671.93 | 670.00 to 673.40 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | torch-cpu | 891.73 | 887.08 to 898.71 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | numpy | 1075.13 | 1069.74 to 1083.38 | 8 | 1.005 |  | ok |
| 2047 | mg | float32 | numpy |  |  |  | 20.730 |  | FAILED: no reachable tolerance meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 2047 | mg | float32 | torch-cpu |  |  |  | 20.730 |  | FAILED: no reachable tolerance meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 2047 | mg | float32 | torch-mps |  |  |  | 20.730 |  | FAILED: no reachable tolerance meets the accuracy target; closest stopping point 20.73 x discretisation error |

## Raw stencil kernel, float32 (measured; not a time to solution)

| n | method | dtype | backend | median ms | 95% CI ms | iterations | error / discretisation error | Mpoints/s | status |
|---|---|---|---|---|---|---|---|---|---|
| 255 | jacobi | float32 | torch-mps | 4.70 | 4.47 to 5.43 | 100 |  | 1383 | ok |
| 255 | jacobi | float32 | numpy | 6.64 | 6.60 to 6.69 | 100 |  | 980 | ok |
| 255 | jacobi | float32 | torch-cpu | 14.37 | 13.86 to 16.75 | 100 |  | 453 | ok |
| 1023 | jacobi | float32 | torch-cpu | 80.76 | 80.49 to 81.93 | 100 |  | 1296 | ok |
| 1023 | jacobi | float32 | torch-mps | 101.08 | 100.50 to 101.79 | 100 |  | 1035 | ok |
| 1023 | jacobi | float32 | numpy | 112.15 | 108.38 to 114.23 | 100 |  | 933 | ok |
| 2047 | jacobi | float32 | torch-mps | 421.02 | 418.92 to 427.50 | 100 |  | 995 | ok |
| 2047 | jacobi | float32 | numpy | 541.11 | 537.93 to 571.29 | 100 |  | 774 | ok |
| 2047 | jacobi | float32 | torch-cpu | 559.54 | 554.66 to 569.21 | 100 |  | 749 | ok |

## Cavity flow per backend (measured)

| n | method | dtype | backend | median ms | 95% CI ms | iterations | error / discretisation error | Mpoints/s | status |
|---|---|---|---|---|---|---|---|---|---|
| 128 | cavity | float32 | numpy | 2181.26 |  |  |  |  | ok |
| 128 | cavity | float32 | torch-cpu | 2800.64 |  |  |  |  | ok |
| 128 | cavity | float64 | torch-cpu | 4191.86 |  |  |  |  | ok |
| 128 | cavity | float64 | numpy | 4271.17 |  |  |  |  | ok |
| 128 | cavity | float32 | torch-mps | 5016.37 |  |  |  |  | ok |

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
| cpu-only, lpt, loaded runtimes | 3.52 | 3.62 | 3.59 to 3.65 | 1.03 |
| cpu-only, lpt, solo runtimes | 1.24 | 3.56 | 3.51 to 3.67 | 2.88 |
| gpu-only, lpt, solo runtimes | 4.91 | 4.92 | 4.82 to 5.01 | 1.00 |
| hybrid, fifo, solo runtimes | 1.64 | 3.66 | 3.64 to 3.70 | 2.24 |
| hybrid, lpt, loaded runtimes | 3.14 | 3.69 | 3.66 to 3.74 | 1.17 |
| hybrid, lpt, solo runtimes | 1.24 | 3.58 | 3.53 to 3.67 | 2.89 |

| n | 1 worker(s) | 2 worker(s) | 3 worker(s) | 4 worker(s) |
|---|---|---|---|---|
| 127 | 1.00x | 1.03x | 1.08x | 1.18x |
| 511 | 1.00x | 1.01x | 1.20x | 1.54x |
| 1023 | 1.00x | 1.29x | 2.01x | 2.87x |
| 2047 | 1.00x | 1.53x | 2.29x | 3.09x |

Second table: time per job relative to one CPU worker.

## Scheduling on fixed installed hardware (modelled, invented devices)

The installed hardware is checked against the cap first, idle devices included. FIFO and greedy: median over random arrival orders.

| scenario | installed | rated kW | optimised, s | gap to bound | FIFO, s | FIFO / optimised | greedy / optimised |
|---|---|---|---|---|---|---|---|
| demo_400w.json | 1 demo-cpu-a, 3 demo-cpu-b | 0.375 | 620 | 0.4% | 760 | 1.23 | 1.13 |
| illustrative_125kw.json | 50 hypo-acc, 225 hypo-cpu-96c | 125 | 3,600 | 0.0% | 5,400 | 1.50 | 1.25 |
| illustrative_125kw.json | 64 hypo-acc, 200 hypo-cpu-96c | 124.8 | 3,600 | 0.0% | 5,400 | 1.50 | 1.25 |

On 100 small random cases with the hardware fixed, gap to the proven optimum:

| scheduling | median | p90 | worst |
|---|---|---|---|
| fifo | 50.0% | 208.8% | 556.6% |
| greedy | 0.0% | 11.8% | 58.1% |
| optimised | 0.0% | 0.0% | 2.9% |

## Gap to the proven optimum, small random cases (modelled)

| policy | median | p90 | worst | infeasible |
|---|---|---|---|---|
| cpu-only | 42.1% | 135.2% | 334.7% | 0 |
| fifo | 94.1% | 308.8% | 522.9% | 5 |
| greedy | 31.3% | 113.0% | 281.2% | 5 |
| optimised inventory, fifo | 58.2% | 200.0% | 556.6% | 0 |
| greedy inventory, lpt | 21.9% | 109.6% | 281.2% | 5 |
| optimised | 0.0% | 29.8% | 98.2% | 0 |
| optimised + local search | 0.0% | 1.5% | 25.0% | 0 |

## Hypothetical 125 kW fleet (modelled, invented devices)

| accelerator speed-up | CPU-locked work | gain vs best CPU-only | accelerator share of TDP | gap to bound |
|---|---|---|---|---|
| 1.0 | 0% | 1.00x | 0% | 6.9% |
| 1.0 | 10% | 1.00x | 0% | 6.9% |
| 1.0 | 25% | 1.00x | 0% | 6.9% |
| 1.0 | 50% | 1.00x | 0% | 6.9% |
| 1.5 | 0% | 1.00x | 0% | 6.9% |
| 1.5 | 10% | 1.00x | 0% | 6.9% |
| 1.5 | 25% | 1.00x | 0% | 6.9% |
| 1.5 | 50% | 1.00x | 0% | 6.9% |
| 1.75 | 0% | 1.00x | 1% | 6.9% |
| 1.75 | 10% | 1.00x | 1% | 6.9% |
| 1.75 | 25% | 1.00x | 1% | 6.9% |
| 1.75 | 50% | 1.00x | 1% | 6.9% |
| 2.0 | 0% | 1.18x | 100% | 3.3% |
| 2.0 | 10% | 1.08x | 88% | 11.2% |
| 2.0 | 25% | 1.00x | 72% | 17.9% |
| 2.0 | 50% | 1.00x | 46% | 13.9% |
| 3.0 | 0% | 1.77x | 100% | 3.2% |
| 3.0 | 10% | 1.62x | 84% | 5.3% |
| 3.0 | 25% | 1.44x | 63% | 7.4% |
| 3.0 | 50% | 1.30x | 37% | 3.7% |
| 5.0 | 0% | 2.95x | 100% | 3.2% |
| 5.0 | 10% | 2.17x | 76% | 18.6% |
| 5.0 | 25% | 1.86x | 51% | 12.0% |
| 5.0 | 50% | 1.44x | 26% | 9.4% |
| 10.0 | 0% | 5.91x | 100% | 3.1% |
| 10.0 | 10% | 3.25x | 61% | 0.0% |
| 10.0 | 25% | 2.60x | 35% | 7.4% |
| 10.0 | 50% | 1.62x | 15% | 11.6% |

## Wrong runtime estimates (modelled)

| noise sigma | static plan, s | dynamic dispatch, s | FIFO plan, s |
|---|---|---|---|
| 0.0 | 4,800 | 4,800 | 6,600 |
| 0.1 | 5,167 | 4,515 | 7,157 |
| 0.3 | 6,466 | 5,327 | 9,084 |
| 0.6 | 14,251 | 11,976 | 15,792 |

