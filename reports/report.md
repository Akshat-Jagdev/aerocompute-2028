# Generated results

Log: 223 records, head dc2e085e922b. Rules label: FIA-2027-F1-SectionF-Iss02-2026-12-10/AppendixF2 (research label, not a compliance claim).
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
 "git_commit": "bb5f8f0",
 "git_dirty": false,
 "load_average": 3.2421875,
 "machine": "arm64",
 "numpy": "2.5.5",
 "platform": "macOS-27.2.1-arm64-arm-64bit",
 "power": "Now drawing from 'AC Power'",
 "python": "3.12.14",
 "torch": "2.16.0",
 "torch_threads": 4
}
```

## GPU against CPU at equal accuracy (measured)

| n | best iterative CPU | ms | best GPU | ms | GPU speed-up [95% CI] | direct DST on CPU, ms |
|---|---|---|---|---|---|---|
| 127 | mg float32 numpy | 1.46 | mg-refined float32 torch-mps | 8.85 | 0.17 [0.16, 0.17] | 0.30 |
| 255 | mg float32 numpy | 5.29 | mg float32 torch-mps | 15.79 | 0.33 [0.32, 0.35] | 1.04 |
| 511 | mg-refined float32 numpy | 27.73 | mg float32 torch-mps | 35.36 | 0.78 [0.75, 0.82] | 4.35 |
| 1023 | mg-refined float32 torch-cpu | 135.87 | mg-refined float32 torch-mps | 156.66 | 0.87 [0.86, 0.87] | 20.73 |
| 2047 | mg-refined float32 torch-cpu | 639.02 | mg-refined float32 torch-mps | 632.88 | 1.01 [1.00, 1.01] | 122.28 |

## Repeatability between sessions (measured)

43 cases were run in two separate sessions. Newest median divided by the previous one: 42 of 43 within 5%. Largest changes:

| n | case | ratio |
|---|---|---|
| 511 | mg-refined float32 torch-mps | 0.86 |
| 511 | mg-refined float32 numpy | 1.03 |
| 1023 | mg float64 torch-cpu | 1.03 |
| 1023 | mg-refined float32 torch-mps | 1.03 |
| 127 | mg float32 torch-mps | 1.02 |

## Float32 on CPU against float32 on GPU, same error (measured)

Every solve ends within 0.0001 (relative L2) of the CPU float64 answer. Medians over 6 new processes. Times include copies to and from the GPU. "First" is the first solve in a new process.

| n | backend | V-cycles | error against float64 | warm solve, ms | first solve, ms | copies, ms |
|---|---|---|---|---|---|---|
| 127 | numpy | 4 | 7.22e-05 | 1.42 | 1.56 | 0.02 |
| 127 | torch-cpu | 4 | 7.22e-05 | 2.10 | 11.49 | 0.02 |
| 127 | torch-mps | 4 | 7.22e-05 | 9.23 | 124.53 | 0.79 |
| 255 | numpy | 5 | 1.74e-05 | 5.19 | 5.41 | 0.03 |
| 255 | torch-cpu | 5 | 1.74e-05 | 9.51 | 19.41 | 0.03 |
| 255 | torch-mps | 5 | 1.74e-05 | 11.67 | 132.67 | 0.91 |
| 511 | numpy | 5 | 2.27e-05 | 18.57 | 18.88 | 0.11 |
| 511 | torch-cpu | 5 | 2.27e-05 | 21.42 | 31.39 | 0.11 |
| 511 | torch-mps | 5 | 2.27e-05 | 16.12 | 143.45 | 1.04 |
| 1023 | numpy | 5 | 4.06e-05 | 74.15 | 77.43 | 0.63 |
| 1023 | torch-cpu | 5 | 4.06e-05 | 63.24 | 75.45 | 0.66 |
| 1023 | torch-mps | 5 | 4.06e-05 | 69.76 | 188.87 | 2.99 |
| 2047 | numpy | 5 | 9.85e-05 | 335.78 | 347.99 | 3.06 |
| 2047 | torch-cpu | 5 | 9.85e-05 | 317.33 | 331.66 | 3.08 |
| 2047 | torch-mps | 5 | 9.85e-05 | 279.73 | 431.20 | 8.71 |

| n | fastest CPU backend | GPU speed-up, warm [95% CI] | GPU speed-up, first solve [95% CI] |
|---|---|---|---|
| 127 | numpy | 0.15 [0.15, 0.16] | 0.01 [0.01, 0.01] |
| 255 | numpy | 0.44 [0.40, 0.49] | 0.04 [0.04, 0.04] |
| 511 | numpy | 1.15 [1.14, 1.17] | 0.13 [0.13, 0.13] |
| 1023 | torch-cpu | 0.91 [0.90, 0.92] | 0.40 [0.39, 0.40] |
| 2047 | torch-cpu | 1.13 [1.13, 1.14] | 0.77 [0.69, 0.81] |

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
| 127 | dst | float64 | numpy | 0.30 | 0.29 to 0.32 | 1 | 1.000 |  | ok |
| 127 | mg | float32 | numpy | 1.46 | 1.44 to 1.48 | 4 | 1.025 |  | ok |
| 127 | mg-refined | float32 | numpy | 1.67 | 1.65 to 1.69 | 4 | 1.024 |  | ok |
| 127 | mg | float32 | torch-cpu | 2.15 | 2.12 to 2.17 | 4 | 1.025 |  | ok |
| 127 | mg | float64 | numpy | 2.23 | 2.21 to 2.25 | 4 | 1.024 |  | ok |
| 127 | mg-refined | float32 | torch-cpu | 2.35 | 2.33 to 2.36 | 4 | 1.024 |  | ok |
| 127 | mg | float64 | torch-cpu | 2.37 | 2.35 to 2.39 | 4 | 1.024 |  | ok |
| 127 | mg-refined | float32 | torch-mps | 8.85 | 8.53 to 8.99 | 4 | 1.024 |  | ok |
| 127 | mg | float32 | torch-mps | 9.49 | 9.32 to 9.64 | 4 | 1.025 |  | ok |
| 127 | cg | float64 | torch-cpu | 25.21 | 25.18 to 25.33 | 287 | 0.998 |  | ok |
| 127 | cg | float64 | numpy | 26.82 | 26.68 to 26.95 | 287 | 0.998 |  | ok |
| 255 | dst | float64 | numpy | 1.04 | 1.01 to 1.05 | 1 | 1.000 |  | ok |
| 255 | mg | float32 | numpy | 5.29 | 5.19 to 5.33 | 5 | 1.026 |  | ok |
| 255 | mg-refined | float32 | numpy | 6.27 | 6.19 to 6.29 | 5 | 1.022 |  | ok |
| 255 | mg | float32 | torch-cpu | 9.53 | 9.39 to 9.67 | 5 | 1.026 |  | ok |
| 255 | mg | float64 | numpy | 9.69 | 9.61 to 9.74 | 5 | 1.022 |  | ok |
| 255 | mg-refined | float32 | torch-cpu | 10.14 | 9.90 to 10.23 | 5 | 1.022 |  | ok |
| 255 | mg | float64 | torch-cpu | 10.87 | 10.69 to 11.02 | 5 | 1.022 |  | ok |
| 255 | mg | float32 | torch-mps | 15.79 | 15.11 to 16.37 | 5 | 1.026 |  | ok |
| 255 | mg-refined | float32 | torch-mps | 17.20 | 17.04 to 17.59 | 5 | 1.022 |  | ok |
| 255 | cg | float64 | numpy | 205.71 | 205.40 to 206.07 | 623 | 1.000 |  | ok |
| 255 | cg | float64 | torch-cpu | 273.11 | 272.11 to 273.26 | 623 | 1.000 |  | ok |
| 511 | dst | float64 | numpy | 4.35 | 4.29 to 4.37 | 1 | 1.000 |  | ok |
| 511 | mg-refined | float32 | numpy | 27.73 | 27.32 to 28.52 | 6 | 1.015 |  | ok |
| 511 | mg-refined | float32 | torch-cpu | 31.12 | 30.90 to 31.27 | 6 | 1.015 |  | ok |
| 511 | mg | float64 | torch-cpu | 32.92 | 32.75 to 33.23 | 6 | 1.015 |  | ok |
| 511 | mg | float32 | numpy | 33.27 | 32.99 to 33.66 | 9 | 1.029 |  | ok |
| 511 | mg | float32 | torch-mps | 35.36 | 34.64 to 36.44 | 9 | 1.029 |  | ok |
| 511 | mg-refined | float32 | torch-mps | 37.09 | 29.08 to 43.96 | 6 | 1.015 |  | ok |
| 511 | mg | float32 | torch-cpu | 37.57 | 37.22 to 37.72 | 9 | 1.029 |  | ok |
| 511 | mg | float64 | numpy | 43.67 | 43.44 to 44.42 | 6 | 1.015 |  | ok |
| 1023 | dst | float64 | numpy | 20.73 | 20.67 to 20.82 | 1 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | torch-cpu | 135.87 | 135.50 to 136.48 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | numpy | 152.34 | 151.66 to 154.03 | 8 | 1.000 |  | ok |
| 1023 | mg-refined | float32 | torch-mps | 156.66 | 156.07 to 158.60 | 8 | 1.000 |  | ok |
| 1023 | mg | float64 | torch-cpu | 203.75 | 203.04 to 204.39 | 8 | 1.000 |  | ok |
| 1023 | mg | float64 | numpy | 239.67 | 239.01 to 240.18 | 8 | 1.000 |  | ok |
| 1023 | mg | float32 | numpy |  |  |  | 4.175 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 1023 | mg | float32 | torch-cpu |  |  |  | 4.175 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 1023 | mg | float32 | torch-mps |  |  |  | 4.175 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 4.17 x discretisation error |
| 2047 | dst | float64 | numpy | 122.28 | 121.85 to 122.89 | 1 | 1.000 |  | ok |
| 2047 | mg-refined | float32 | torch-mps | 632.88 | 631.24 to 636.39 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | torch-cpu | 639.02 | 637.67 to 641.38 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | numpy | 679.44 | 677.25 to 681.68 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | torch-cpu | 897.01 | 895.73 to 899.58 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | numpy | 1075.51 | 1072.96 to 1078.81 | 8 | 1.005 |  | ok |
| 2047 | mg | float32 | numpy |  |  |  | 20.730 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 2047 | mg | float32 | torch-cpu |  |  |  | 20.730 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 2047 | mg | float32 | torch-mps |  |  |  | 20.730 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |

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

| accelerator speed-up | CPU-locked work | gain vs rate-optimised CPU-only | accelerator share of TDP | gap to bound |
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
| 0.1 | 5,258 | 4,825 | 7,157 |
| 0.3 | 6,937 | 5,635 | 9,084 |
| 0.6 | 14,020 | 11,171 | 15,792 |

