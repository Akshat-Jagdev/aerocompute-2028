# Generated results

Log: 10 records, head 426b7294f294. Rules label: FIA-2027-F1-SectionF-Iss02-2026-12-10/AppendixF2 (research label, not a compliance claim).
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
 "load_average": 1.69384765625,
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
| 2047 | mg-refined float32 torch-cpu | 2501.02 | mg float64 torch-cuda | 283.05 | 8.84 [8.62, 9.08] | 353.99 |

## All matched-accuracy runs (measured)

| n | method | dtype | backend | median ms | 95% CI ms | iterations | error / discretisation error | Mpoints/s | status |
|---|---|---|---|---|---|---|---|---|---|
| 2047 | mg | float64 | torch-cuda | 283.05 | 275.67 to 284.07 | 8 | 1.005 |  | ok |
| 2047 | dst | float64 | numpy | 353.99 | 352.03 to 368.07 | 1 | 1.000 |  | ok |
| 2047 | mg-refined | float32 | torch-cuda | 1263.91 | 1242.00 to 1266.58 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | torch-cpu | 2501.02 | 2418.87 to 2554.19 | 8 | 1.005 |  | ok |
| 2047 | mg-refined | float32 | numpy | 3248.50 | 3203.02 to 3305.95 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | torch-cpu | 3280.20 | 3225.65 to 3499.05 | 8 | 1.005 |  | ok |
| 2047 | mg | float64 | numpy | 4537.43 | 4454.72 to 4547.50 | 8 | 1.005 |  | ok |
| 2047 | mg | float32 | numpy |  |  |  | 20.730 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 2047 | mg | float32 | torch-cpu |  |  |  | 20.730 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |
| 2047 | mg | float32 | torch-cuda |  |  |  | 20.730 |  | FAILED: no reachable tolerance, or cycle count up to 20, meets the accuracy target; closest stopping point 20.73 x discretisation error |

