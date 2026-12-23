# Benchmark provenance and the GTX 960 update

## Included snapshot

The 23 December 2026 Gmail attachment `aerocompute-2028.zip` contains the Windows GTX 960 results. Its SHA256 is
`6ba8856ed61678b71c9850573582b89c2170bba9befca011aa96b4b7908903ac` (334,193 bytes).
Only `app.py` and `aerocompute/records.py` differ from the previous local code. The archive adds
`results/gtx960.jsonl` and `reports/gtx960/`. These six files were imported unchanged.

The GTX log has 72 records, including six failed accuracy calibrations. Its head is
`5f64d8037e0e1f3a6bb630dda2e7582ff15a891e05aa251932ade48798b0d2e5`.
The recorded environment is Windows 11, six logical processors, six PyTorch threads, GTX 960,
Python 3.13.14, NumPy 2.5.5 and PyTorch 2.14.1+cu126. These are values in the supplied log,
not an independently recreated Windows installation. The macOS dependency lock does not describe that installation.

**Missing evidence:** the CPU is identified only as `Intel64 Family 6 Model 158 Stepping 10, GenuineIntel`;
its exact product name is absent. Every GTX record has `git_commit: null`. The associated `git_dirty: false`
cannot establish an unchanged source tree when Git metadata is unavailable. The newly imported code cannot be
retroactively identified as the exact code used for those measurements. The commands below are a future run protocol,
not a recovered transcript of the historical run. Do not replace missing fields with guesses.

## What the result means

At 2047² and the strict matched-accuracy target, the GTX 960 multigrid solve takes 711.85 ms versus 6,278.26 ms
for the fastest recorded iterative CPU method: **8.82×**, with a bootstrap 95% interval of **7.25–9.32×**.
The direct CPU DST solver takes **493.38 ms**, so it still finishes sooner. DST uses the structure of this
rectangular, constant-coefficient Poisson problem; it is not a general replacement for a CFD solver.

The separate float32 experiment uses a looser target (relative L2 error at most 0.0001 against a float64 answer).
At 2047² it reports **8.19×** for warm solves and **3.53×** for first solves. Do not combine these ratios with the
strict-accuracy comparison. No power, energy, production CFD performance or hypothetical-fleet speed-up was measured.
The GTX log contains neither a convergence/reference-validation study nor live scheduling measurements.

## The Kaggle Tesla T4 run

`results/kaggle-20261223T094853Z.jsonl` (98 records, head `0bda2be513f7`, nine failed float32 calibrations) and `reports/kaggle-20261223T094853Z/` come from
`aerocompute_kaggle_results.zip`, SHA256 `b4c603166818db6565ca39b00270714a4e91a76f8fc822a2ad8cdbd924fa6561`. The same hash was printed by the notebook at the end of the run.
Files were imported unchanged after checking the manifest, hash chain and source commit. Unlike the GTX log, it records the full commit, a clean tree before and
after, the CPU name, driver, packages, commands and exit codes. The CPU name is as generic as the cloud provider reports it. The run was interactive.
One file is missing, `report/manifest.json`: the notebook's export skipped it by mistake (since fixed). `metadata.json` and the log hold the same facts.

## Record a future NVIDIA run

Run from a Git checkout with all intended source changes committed. Close competing workloads. Keep the full
commit ID, exact CPU product name, GPU/driver output, package versions, power settings and command transcript alongside
the new log. Record conditions that are unavailable explicitly. The logger captures a short commit ID but not the
exact CPU product name on Windows, so the sidecar below supplies both. Check that the checkout stays unchanged.

PowerShell example, using a prepared `.venv` with the intended CUDA-enabled dependencies:

```powershell
# Choose a fresh directory; do not append to the published GTX log.
$runDir = "results/nvidia-run-" + (Get-Date -Format "yyyyMMdd-HHmmss")
New-Item -ItemType Directory -Path $runDir -ErrorAction Stop | Out-Null
$runLog = "$runDir/experiments.jsonl"
Start-Transcript -Path "$runDir/commands.txt"
git rev-parse HEAD | Out-File "$runDir/commit.txt" -Encoding utf8
git status --porcelain | Out-File "$runDir/status-before.txt" -Encoding utf8
Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors |
    Format-List | Out-File "$runDir/cpu.txt" -Encoding utf8
nvidia-smi | Out-File "$runDir/gpu-driver.txt" -Encoding utf8
powercfg /getactivescheme | Out-File "$runDir/power-plan.txt" -Encoding utf8
.venv/Scripts/python.exe -m pip freeze | Out-File "$runDir/packages.txt" -Encoding utf8
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m aerocompute --log $runLog detect
.venv/Scripts/python.exe -m aerocompute --log $runLog bench
.venv/Scripts/python.exe -m aerocompute --log $runLog float32
.venv/Scripts/python.exe -m aerocompute --log $runLog kernel
.venv/Scripts/python.exe -m aerocompute --log $runLog verify
.venv/Scripts/python.exe -m aerocompute --log $runLog report --out "$runDir/report"
git status --porcelain | Out-File "$runDir/status-after.txt" -Encoding utf8
Stop-Transcript
```

Inspect each command's exit status and any failed records before accepting results. Source changes require a new
commit and a new run; they must not be attributed to the previous commit. Use separate logs for repeated sessions.
A new run with complete metadata improves future reproducibility; it does not repair the historical log's provenance.

## Explain it in an interview

“The GTX 960 beat the fastest iterative CPU method we recorded by 8.82 times on the largest Poisson grid at matched
accuracy. A direct CPU algorithm still solved that same structured problem faster. I would choose the algorithm and
accuracy target first, then measure the hardware with transfers and startup included. These results do not predict
production CFD, and the historical Windows run lacks an exact source commit.”
