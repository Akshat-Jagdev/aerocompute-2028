

# ---- cell ----
# 1. Settings. The defaults are the published experiment; change only the limits.
import csv, datetime, hashlib, json, math, os, platform, resource, shutil, signal, socket, subprocess, sys, tempfile, time, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

PIN = "989f07d07eb23e70b68a9deab501e02adfd943df"       # the measured code. Nothing is patched.
REPO = "https://github.com/Akshat-Jagdev/aerocompute-2028.git"
GPU_INDEX = 0                      # one GPU only, even when Kaggle assigns two
SIZES, REPEATS, LAUNCHES = [127, 255, 511, 1023, 2047], 15, 6      # same as the published runs
EXTRA_SIZES, EXTRA_REPEATS = [4095], 7       # only if measured time, RAM and GPU memory predict that it fits; [] turns it off
RUN_THREAD_CHECK = True            # repeat the largest grid with every logical CPU, so the CPU baseline is not held back
RUN_LIVE, LIVE_ROUNDS = True, 5    # real schedules on CPU workers plus the GPU
MAX_HOURS = 5.0                    # whole notebook; stages that do not fit are skipped and recorded
FALLBACK_TORCH = "2.14.1+cu126"    # used only if the installed PyTorch cannot run on the assigned GPU (known for Tesla P100)

QUICK = os.environ.get("AEROKAGGLE_QUICK") == "1"      # local structure check only, never evidence
if QUICK:
    SIZES, REPEATS, LAUNCHES, EXTRA_SIZES, EXTRA_REPEATS, RUN_LIVE = [63, 127], 6, 2, [255], 6, False

KAGGLE = Path("/kaggle/working").is_dir()
WORK = Path("/kaggle/working") if KAGGLE else Path(os.environ.get("AEROKAGGLE_WORK", tempfile.mkdtemp()))
INPUTS = [Path("/kaggle/input"), WORK]
utc = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
RUN_ID = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ("-QUICK" if QUICK else "")
RUN = WORK / "aerocompute_kaggle" / RUN_ID             # a new directory for every Run All, so no log is ever reused
SRC = Path(tempfile.gettempdir()) / f"aerocompute-src-{RUN_ID}"
ZIP = WORK / "aerocompute_kaggle_results.zip"
(RUN / "logs").mkdir(parents=True)
LOG, SMOKE, THREADS = RUN / "experiments.jsonl", RUN / "smoke.jsonl", RUN / "threads.jsonl"
STARTED = time.time()
print("run", RUN_ID, "->", RUN)


# 2. Stage runner: every command is saved with its exact arguments, output, exit code, duration and signs of cloud interference.
ENV = {**os.environ, "CUDA_DEVICE_ORDER": "PCI_BUS_ID", "CUDA_VISIBLE_DEVICES": str(GPU_INDEX), "PYTHONUNBUFFERED": "1"}
STAGES = {}
RESERVE_S = 300                    # kept back for reports and the ZIP


def capture(*cmd, cwd=None):
    """Output of a short command, or None if it is missing or fails."""
    try:
        r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, timeout=60, cwd=cwd, env=ENV)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def host_counters():
    """Stolen CPU time (other tenants) and cgroup throttling. None where the system does not show them."""
    out = {"load_average": os.getloadavg()[0], "steal_ticks": None, "total_ticks": None, "throttled_usec": None}
    stat = read("/proc/stat")
    if stat:
        ticks = [int(x) for x in stat.splitlines()[0].split()[1:9]]
        out.update(steal_ticks=ticks[7], total_ticks=sum(ticks))
    for line in (read("/sys/fs/cgroup/cpu.stat") or "").splitlines():
        if line.startswith("throttled_usec"):
            out["throttled_usec"] = int(line.split()[1])
    return out


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def export_zip():
    """Rewrites the ZIP from what exists now, so an interrupted run still leaves its evidence."""
    files = sorted(p for p in RUN.rglob("*") if p.is_file() and p.name != "manifest.json")
    manifest = {"run_id": RUN_ID, "quick_check_only": QUICK, "commit": PIN, "patches": [], "written_utc": utc(),
                "files": {str(p.relative_to(RUN)): {"sha256": sha256(p), "bytes": p.stat().st_size} for p in files}}
    (RUN / "manifest.json").write_text(json.dumps(manifest, indent=1))
    partial = ZIP.with_suffix(".tmp")
    with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED) as z:
        for name in [*manifest["files"], "manifest.json"]:
            z.write(RUN / name, f"{RUN_ID}/{name}")
    partial.replace(ZIP)


def remaining():
    return MAX_HOURS * 3600 - (time.time() - STARTED) - RESERVE_S


def record(name, **fields):
    STAGES[name] = {"stage": name, **fields}
    (RUN / "stages.jsonl").write_text("".join(json.dumps(s) + "\n" for s in STAGES.values()))
    return STAGES[name]


def skip(name, reason):
    print(f"SKIPPED {name}: {reason}")
    return record(name, status="skipped", reason=reason, exit_code=None, seconds=0)


def run_stage(name, cmd, cap_min=60, extra_env=None):
    """Never raises, so later cells still export. A stage that already finished in this run is not repeated."""
    if STAGES.get(name, {}).get("status") == "ok":
        print(f"{name}: already done in this run")
        return STAGES[name]
    limit = min(cap_min * 60, remaining())
    if limit < 30:
        return skip(name, "time budget used up")
    cmd = [str(c) for c in cmd]
    out, err = RUN / "logs" / f"{name}.stdout.txt", RUN / "logs" / f"{name}.stderr.txt"
    print(f"\n=== {name} [{(time.time() - STARTED) / 60:.0f} of at most {MAX_HOURS * 60:.0f} min used]\n$ {' '.join(cmd)}")
    before, begun, t = host_counters(), utc(), time.time()
    status = "failed"
    with open(out, "w") as fo, open(err, "w") as fe:
        try:
            p = subprocess.Popen(cmd, cwd=SRC, stdout=fo, stderr=fe, env={**ENV, **(extra_env or {})}, start_new_session=True)
        except OSError as e:
            return record(name, status="failed", reason=str(e), argv=cmd, exit_code=None, seconds=0)
        try:
            p.wait(timeout=limit)
            status = "ok" if p.returncode == 0 else "failed"
        except subprocess.TimeoutExpired:
            status = "timeout"
        except KeyboardInterrupt:
            status = "interrupted"
            raise
        finally:
            if p.poll() is None:                         # also stops the worker processes the command started
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
            after = host_counters()
            steal = None
            if after["total_ticks"]:
                steal = (after["steal_ticks"] - before["steal_ticks"]) / max(1, after["total_ticks"] - before["total_ticks"])
            throttled = None if after["throttled_usec"] is None else (after["throttled_usec"] - before["throttled_usec"]) / 1e6
            rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss * (1 if sys.platform == "darwin" else 1024)
            record(name, status=status, exit_code=p.returncode, seconds=round(time.time() - t, 1), started_utc=begun, finished_utc=utc(),
                   argv=cmd, cwd=str(SRC), extra_env=extra_env or {}, limit_s=round(limit),
                   cpu_steal_share=steal, cgroup_throttled_s=throttled, load_average_before=before["load_average"],
                   load_average_after=after["load_average"], largest_child_rss_bytes_so_far=rss)
            export_zip()
    print("\n".join(out.read_text().splitlines()[-30:]))
    if status != "ok":
        print(f"!! {status}, exit code {p.returncode}\n" + "\n".join(err.read_text().splitlines()[-15:]))
    print(f"--- {name}: {status} in {STAGES[name]['seconds']:.0f} s")
    return STAGES[name]


def cli(log, *args):
    return [sys.executable, "-m", "aerocompute", "--log", log, *args]


# 3. Source: the pinned commit from GitHub, or from an attached *.bundle file when the internet is off.
def fetch_source():
    tried = []
    bundles = sorted(p for d in INPUTS if d.is_dir() for p in d.rglob("*.bundle"))
    for origin in [REPO, *bundles]:
        target = Path(tempfile.mkdtemp(prefix="aerocompute-clone-")) / "repo"
        try:
            r = subprocess.run(["git", "clone", "--quiet", "--no-checkout", str(origin), str(target)], capture_output=True, text=True, timeout=180,
                               env={**ENV, "GIT_TERMINAL_PROMPT": "0"})
        except subprocess.TimeoutExpired:
            tried.append(f"{origin}: timed out")
            continue
        if r.returncode == 0 and capture("git", "checkout", "--quiet", "--detach", PIN, cwd=target) is not None:
            shutil.move(target, SRC)
            return {"origin": str(origin), "bundle_sha256": sha256(origin) if isinstance(origin, Path) else None, "tried": tried}
        tried.append(f"{origin}: {r.stderr.strip()[-300:] or 'pinned commit not found'}")
    raise RuntimeError("No source. Turn the internet on, or attach the repository bundle as a Dataset (KAGGLE_RUN.md).\n" + "\n".join(tried))


SOURCE = fetch_source()
SOURCE.update(commit=capture("git", "rev-parse", "HEAD", cwd=SRC), tree=capture("git", "rev-parse", "HEAD^{tree}", cwd=SRC),
              commit_date=capture("git", "log", "-1", "--format=%cI", cwd=SRC), status_before=capture("git", "status", "--porcelain", cwd=SRC))
assert SOURCE["commit"] == PIN and SOURCE["status_before"] == "", SOURCE
(RUN / "git_status_before.txt").write_text(f"HEAD {SOURCE['commit']}\ntree {SOURCE['tree']}\nporcelain status: {SOURCE['status_before'] or '(clean)'}\n")
print(json.dumps(SOURCE, indent=1))


# 4. CUDA probe. Allocation alone is not proof: a PyTorch build without kernels for this GPU can allocate and then fail on a sum.
(RUN / "cuda_probe.py").write_text("""
import json, sys, numpy, scipy, torch
out = {"torch": torch.__version__, "torch_cuda_build": torch.version.cuda, "numpy": numpy.__version__, "scipy": scipy.__version__,
       "torch_threads": torch.get_num_threads(), "cuda_available": torch.cuda.is_available(), "cuda_works": False, "float64_works": None, "error": None}
try:
    assert out["cuda_available"], "torch.cuda.is_available() is False"
    assert torch.cuda.device_count() == 1, "expected exactly one visible GPU"
    p = torch.cuda.get_device_properties(0)
    out.update(gpu=p.name, gpu_memory_bytes=p.total_memory, compute_capability=f"{p.major}.{p.minor}", built_for=torch.cuda.get_arch_list(),
               cudnn=torch.backends.cudnn.version())
    def work(device, dtype):   # the operations the solvers use: slices, products, reductions
        a = torch.arange(64 * 64, dtype=dtype, device=device).reshape(64, 64) / 4096
        a[1:-1, 1:-1] += 0.25 * (a[:-2, 1:-1] + a[2:, 1:-1] - 2 * a[1:-1, 1:-1])
        return (a @ a * a).sum()
    y = work("cuda", torch.float32)
    torch.cuda.synchronize()
    assert y.device == torch.device("cuda:0"), y.device
    assert abs(float(y) / float(work("cpu", torch.float32)) - 1) < 1e-4, "CUDA and CPU disagree"
    out["cuda_works"] = True
    try:
        out["float64_works"] = abs(float(work("cuda", torch.float64)) / float(work("cpu", torch.float64)) - 1) < 1e-12
    except RuntimeError as e:
        out.update(float64_works=False, float64_error=str(e)[:500])
except Exception as e:
    out["error"] = f"{type(e).__name__}: {e}"[:1000]
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps(out, indent=1))
""")


def probe(name):
    run_stage(name, [sys.executable, RUN / "cuda_probe.py", RUN / f"{name}.json"], cap_min=5)
    return json.loads(read(RUN / f"{name}.json") or '{"cuda_works": false, "error": "the probe did not finish"}')


def online():
    try:
        socket.create_connection(("pypi.org", 443), timeout=5).close()
        return True
    except OSError:
        return False


def packages(filename):
    text = capture(sys.executable, "-m", "pip", "list", "--format=freeze") or ""
    (RUN / filename).write_text(text + "\n")
    return dict(line.split("==", 1) for line in text.splitlines() if "==" in line)


packages("packages_as_supplied.txt")
GPU_PRESENT, ONLINE = bool(capture("nvidia-smi", "-L")), online()
PROBE = probe("cuda_probe_1")
if GPU_PRESENT and not PROBE["cuda_works"] and ONLINE:
    print(f"\nInstalled PyTorch cannot run on this GPU. Trying {FALLBACK_TORCH}; both probes are kept as evidence.")
    run_stage("install_fallback_torch", [sys.executable, "-m", "pip", "install", "--no-input", f"torch=={FALLBACK_TORCH}",
                                         "--index-url", "https://download.pytorch.org/whl/cu126"], cap_min=25)
    PROBE = probe("cuda_probe_2")
CUDA_OK = PROBE["cuda_works"]
print("\nCUDA usable:", CUDA_OK, "| float64 on GPU:", PROBE.get("float64_works"), "|", PROBE.get("error") or "")


# 5. Test tools (numerical packages stay fixed), then the environment record. Environment variables are not dumped: they can hold tokens.
missing = [m for m in ("pytest", "streamlit", "altair", "pandas") if capture(sys.executable, "-c", f"import {m}") is None]
if missing and ONLINE:
    have = packages("packages_as_supplied.txt" if "install_fallback_torch" not in STAGES else "packages_after_torch.txt")
    (RUN / "pip_constraints.txt").write_text("".join(f"{k}=={have[k]}\n" for k in ("numpy", "scipy", "torch", "pandas") if k in have))
    run_stage("install_test_tools", [sys.executable, "-m", "pip", "install", "--no-input", *missing, "-c", RUN / "pip_constraints.txt"], cap_min=10)
elif missing:
    skip("install_test_tools", f"no internet; missing {', '.join(missing)}")
PACKAGES = packages("packages_used.txt")

for name, cmd in {"lscpu": ["lscpu"], "nvidia_smi": ["nvidia-smi"], "nvidia_smi_full": ["nvidia-smi", "-q", "-i", GPU_INDEX], "uname": ["uname", "-a"]}.items():
    (RUN / f"{name}.txt").write_text((capture(*cmd) or "unavailable") + "\n")

FIELDS = ["index", "name", "uuid", "driver_version", "memory.total", "power.limit", "clocks.max.sm", "pcie.link.gen.max", "pcie.link.width.max"]
gpus = [dict(zip(FIELDS, map(str.strip, line.split(",")))) for line in (capture("nvidia-smi", f"--query-gpu={','.join(FIELDS)}", "--format=csv,noheader") or "").splitlines()]
cpu_names = {line.split(":", 1)[1].strip() for line in (read("/proc/cpuinfo") or "").splitlines() if line.startswith("model name")}
meminfo = {line.split(":")[0]: int(line.split()[1]) * 1024 for line in (read("/proc/meminfo") or "").splitlines() if line.endswith("kB")}
CORES = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()
banner = capture("nvidia-smi") or ""
META = {
    "run_id": RUN_ID, "utc_start": utc(), "source": SOURCE, "patches": [],
    "cpu_model": " / ".join(sorted(cpu_names)) or capture("sysctl", "-n", "machdep.cpu.brand_string"),
    "logical_cpus": os.cpu_count(), "cpus_available_to_process": CORES, "cgroup_cpu_max": read("/sys/fs/cgroup/cpu.max"),
    "ram_total_bytes": meminfo.get("MemTotal"), "ram_available_bytes": meminfo.get("MemAvailable"), "cgroup_memory_max": read("/sys/fs/cgroup/memory.max"),
    "gpus_assigned": gpus, "gpu_index_used": GPU_INDEX, "driver_cuda_version": banner.split("CUDA Version:")[1].split()[0] if "CUDA Version:" in banner else None,
    "torch_probe": PROBE, "python": sys.version, "os": platform.platform(), "os_release": read("/etc/os-release"),
    "thread_variables": {k: os.environ.get(k) for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")},
    "kaggle_image_commit": read("/etc/git_commit"), "kaggle_run_type": os.environ.get("KAGGLE_KERNEL_RUN_TYPE"), "internet": ONLINE,
    "settings": {"sizes": SIZES, "repeats": REPEATS, "launches": LAUNCHES, "extra_sizes": EXTRA_SIZES, "extra_repeats": EXTRA_REPEATS, "max_hours": MAX_HOURS},
}
(RUN / "metadata.json").write_text(json.dumps(META, indent=1))
print(json.dumps({k: v for k, v in META.items() if k != "os_release"}, indent=1))

if GPU_PRESENT:      # one light sampler; its own small cost falls on CPU and GPU runs alike
    TELEMETRY = subprocess.Popen(["nvidia-smi", "-i", str(GPU_INDEX), "-l", "5", "--format=csv,nounits",
                                  "--query-gpu=timestamp,utilization.gpu,memory.used,temperature.gpu,clocks.sm,power.draw"],
                                 stdout=open(RUN / "gpu_telemetry.csv", "w"), stderr=subprocess.DEVNULL)


# 6. Tests and reference checks, all through the project's own code.
run_stage("pytest", [sys.executable, "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider", f"--junitxml={RUN / 'pytest.xml'}"], cap_min=20)
run_stage("detect", cli(LOG, "detect"), cap_min=3)
run_stage("converge", cli(LOG, "converge"), cap_min=5)
run_stage("cavity", cli(LOG, "cavity"), cap_min=15)
(RUN / "reference_check.py").write_text("""
# Every CUDA solver against the CPU float64 direct answer, before anything is timed.
import json, sys
from aerocompute import bench, solver
rows, name, float64 = [], sys.argv[2], sys.argv[3] == "1"
for n in (127, 511, 1023):
    u0, b, _ = solver.problem(n)
    ref = solver.dst_direct(u0, b)
    be = solver.Backend(name, "float32")
    a = be.array(u0)
    be.sync()
    assert a.device.type == be.device, a.device
    u, _, ok, _ = solver.multigrid_refined(be, u0, b, tol=1e-9)
    rows.append({"n": n, "case": "float32 cycles, float64 correction", "distance": bench.distance(u, ref), "limit": 1e-8, "converged": ok})
    if float64:
        u, _, ok, _ = solver.multigrid(solver.Backend(name, "float64"), u0, b, tol=1e-9)
        rows.append({"n": n, "case": "float64 multigrid", "distance": bench.distance(u, ref), "limit": 1e-8, "converged": ok})
    u = bench.float32_solve(be, u0, b, bench.cycles_needed(be, u0, b, ref))
    rows.append({"n": n, "case": "float32 multigrid (loose target)", "distance": bench.distance(u, ref), "limit": bench.TARGET, "converged": True})
for r in rows:
    r["passed"] = bool(r["converged"] and r["distance"] <= r["limit"])
    print(r)
json.dump(rows, open(sys.argv[1], "w"), indent=1)
sys.exit(0 if all(r["passed"] for r in rows) else 1)
""")
if CUDA_OK:
    run_stage("cuda_smoke", cli(SMOKE, "bench", "--sizes", 63, "--repeats", 3), cap_min=5)
    run_stage("cuda_reference", [sys.executable, RUN / "reference_check.py", RUN / "reference_check.json", "torch-cuda", int(bool(PROBE["float64_works"]))],
              cap_min=10, extra_env={"PYTHONPATH": str(SRC)})
else:
    for s in ("cuda_smoke", "cuda_reference"):
        skip(s, "CUDA is not usable here")


# 7. The gate.
def records_in(log):
    return [json.loads(line) for line in (read(log) or "").splitlines()]


CHECKS = []
def check(name, passed, detail, blocking=True):
    CHECKS.append({"check": name, "passed": bool(passed), "blocking": blocking, "detail": detail})


tests = []
if (RUN / "pytest.xml").exists():
    for case in ET.parse(RUN / "pytest.xml").iter("testcase"):
        outcome = next((c.tag for c in case if c.tag in ("failure", "error", "skipped")), "passed")
        tests.append((case.get("name"), outcome))
bad = [t for t, o in tests if o in ("failure", "error")]
TESTS = {o: sum(x == o for _, x in tests) for o in ("passed", "failure", "error", "skipped")}
numeric_bad, dashboard_bad = [t for t in bad if "dashboard" not in t], [t for t in bad if "dashboard" in t]
finished = STAGES["pytest"]["status"] == "ok" or (STAGES["pytest"]["exit_code"] == 1 and bad)
check("test suite, numerics and scheduling", tests and finished and not numeric_bad, f"{TESTS}; failed: {numeric_bad or 'none'}")
check("test suite, dashboard", tests and not dashboard_bad, f"failed: {dashboard_bad or 'none'}", blocking=False)

conv = [r for r in records_in(LOG) if r["kind"] == "convergence"]
orders = [g["order"] for g in conv[-1]["result"]["grids"] if g["order"]] if conv else []
check("Poisson error falls as h squared", orders and all(1.9 < o < 2.1 for o in orders) and all(g["converged"] for g in conv[-1]["result"]["grids"]),
      "observed orders " + ", ".join(f"{o:.3f}" for o in orders))
flows = {r["params"]["re"]: r for r in records_in(LOG) if r["kind"] == "cavity"}
if 100 in flows and flows[100]["status"] == "ok":
    r = flows[100]["result"]
    off = {k: abs((r["grid_convergence"][k]["extrapolated"] or math.inf) / v - 1) for k, v in r["spectral_reference"].items()}
    check("cavity Re 100 within 1% of spectral values", max(off.values()) < 0.01, ", ".join(f"{k} {v:.3%}" for k, v in off.items()))
else:
    check("cavity Re 100 within 1% of spectral values", False, "no completed run")
fine = flows[400]["result"]["grids"][-1] if 400 in flows and flows[400]["status"] == "ok" else None
check("cavity Re 400 within 0.01 of Ghia", fine and max(fine["u_max_diff"], fine["v_max_diff"]) < 0.01, fine and f"u {fine['u_max_diff']:.4f}, v {fine['v_max_diff']:.4f}")
smoke = [r for r in records_in(SMOKE) if r["params"].get("backend") == "torch-cuda" and (r["params"]["dtype"] == "float32" or PROBE["float64_works"])]
check("small CUDA run through the CLI", smoke and all(r["status"] == "ok" for r in smoke), f"{sum(r['status'] == 'ok' for r in smoke)} of {len(smoke)} CUDA cases met the target", blocking=not QUICK)
check("CUDA against the CPU float64 direct answer", STAGES["cuda_reference"]["status"] == "ok", STAGES["cuda_reference"].get("reason") or "see reference_check.json", blocking=not QUICK)

GATE = all(c["passed"] for c in CHECKS if c["blocking"])
(RUN / "checks.json").write_text(json.dumps({"gate_open": GATE, "tests": TESTS, "checks": CHECKS}, indent=1))
for c in CHECKS:
    print("PASS" if c["passed"] else "FAIL" if c["blocking"] else "FAIL (not blocking)", "|", c["check"], "|", c["detail"])
print("\nPerformance stages", "will run." if GATE else "are BLOCKED. The export below still runs.")


# 8. Performance stages, smallest first.
def matched_ok(log, n):
    return [r for r in records_in(log) if r["params"].get("test") == "matched" and r["params"]["n"] == n and r["status"] == "ok"]


def fits(n, repeats=REPEATS):
    """Cost of grid n (about 4x the points) from the previous grid's measurements. Returns a reason to skip, or None."""
    done = STAGES.get(f"bench_{(n - 1) // 2}", {})
    if done.get("status") != "ok":
        return "the previous grid did not finish"
    need_s = 4.5 * done["seconds"] * (repeats + 6) / (REPEATS + 6)      # finding the tolerance costs about 6 more solves per case
    if need_s > remaining():
        return f"predicted {need_s / 60:.0f} min, {remaining() / 60:.0f} min left"
    if n <= max(SIZES):
        return None                                      # the published sizes ran on an 8 GB laptop
    free = {line.split(":")[0]: int(line.split()[1]) * 1024 for line in (read("/proc/meminfo") or "").splitlines() if line.endswith("kB")}.get("MemAvailable")
    need = 4.5 * done["largest_child_rss_bytes_so_far"]
    if free and need > 0.8 * free:
        return f"predicted RAM {need / 1e9:.1f} GB, {free / 1e9:.1f} GB available"
    used = max((r["result"].get("device_allocated_bytes") or 0 for r in matched_ok(LOG, (n - 1) // 2)), default=0)
    if PROBE.get("gpu_memory_bytes") and 4.5 * used > 0.8 * PROBE["gpu_memory_bytes"]:
        return f"predicted GPU memory {4.5 * used / 1e9:.1f} GB"


blocked = None if GATE and (CUDA_OK or QUICK) else "a correctness check failed" if CUDA_OK else "CUDA is not usable here"
for i, n in enumerate(SIZES):
    reason = blocked or (i and fits(n))
    skip(f"bench_{n}", reason) if reason else run_stage(f"bench_{n}", cli(LOG, "bench", "--sizes", n, "--repeats", REPEATS), cap_min=100)

for name, args, cap in (("float32", ["float32", "--sizes", *SIZES, "--launches", LAUNCHES], 60), ("kernel", ["kernel"], 40), ("profile", ["profile"], 20)):
    if QUICK and name in ("kernel", "profile"):
        skip(name, "quick structure check")
    else:
        skip(name, blocked) if blocked else run_stage(name, cli(LOG, *args), cap_min=cap)

top = max(SIZES)
if RUN_THREAD_CHECK and PROBE.get("torch_threads") != CORES:
    skip("thread_check", blocked) if blocked else run_stage("thread_check", cli(THREADS, "bench", "--sizes", top, "--repeats", 7), cap_min=60, extra_env={"OMP_NUM_THREADS": str(CORES), "MKL_NUM_THREADS": str(CORES)})
else:
    skip("thread_check", f"PyTorch already uses all {CORES} CPUs, or the check is off")

if RUN_LIVE and CORES >= 4:
    skip("live", blocked) if blocked else run_stage("live", cli(LOG, "live", "--rounds", LIVE_ROUNDS), cap_min=60)
else:
    skip("live", "turned off" if not RUN_LIVE else f"needs 4 CPUs for its workers, {CORES} available")

for n in EXTRA_SIZES:
    reason = blocked or fits(n, EXTRA_REPEATS)
    skip(f"bench_{n}", reason) if reason else run_stage(f"bench_{n}", cli(LOG, "bench", "--sizes", n, "--repeats", EXTRA_REPEATS), cap_min=120)


# 9. Close the evidence: telemetry, source state after the run, hash chains, the project's own reports.
if GPU_PRESENT:
    TELEMETRY.terminate()
MAX_HOURS += 0.25          # reports are allowed a little more even when the budget was used up
status_after = capture("git", "status", "--porcelain", cwd=SRC)
(RUN / "git_status_after.txt").write_text(f"HEAD {capture('git', 'rev-parse', 'HEAD', cwd=SRC)}\nporcelain status: {status_after or '(clean)'}\n")
(RUN / "source_diff.patch").write_text(capture("git", "diff", "HEAD", cwd=SRC) or "")
SOURCE_CLEAN = status_after == "" and capture("git", "rev-parse", "HEAD", cwd=SRC) == PIN
for label, log in (("main", LOG), ("smoke", SMOKE), ("threads", THREADS)):
    if log.exists():
        run_stage(f"verify_{label}", cli(log, "verify"), cap_min=2)
if LOG.exists():
    run_stage("report", cli(LOG, "report", "--out", RUN / "report"), cap_min=5)
if THREADS.exists():
    run_stage("report_threads", cli(THREADS, "report", "--out", RUN / "report_threads"), cap_min=5)
META.update(utc_end=utc(), source_clean_after=SOURCE_CLEAN)
(RUN / "metadata.json").write_text(json.dumps(META, indent=1))
print("source unchanged:", SOURCE_CLEAN)


# 10. Tables. Historical numbers are read from the pinned repository's logs, never typed in.
sys.path.insert(0, str(SRC))
from aerocompute import bench, report

name = lambda r: f"{r['method']} {r['dtype']} {r['backend']}"
gpu_name = PROBE.get("gpu") or "no CUDA GPU"
LOGS = {f"Kaggle, {gpu_name}" if not QUICK else "QUICK CHECK, not evidence": LOG, "Apple M1 (published)": SRC / "results/experiments.jsonl", "GTX 960 PC (published)": SRC / "results/gtx960.jsonl"}
HERE = next(iter(LOGS))


def strict(log):
    """Error within 1.05x of the grid's own: fastest iterative CPU, fastest GPU, and the CPU direct solver."""
    out = []
    for h in report.headline(report.benchmark_rows(log)):
        if h["cpu"] and h["gpu"]:
            row = {"n": h["n"], "cpu": name(h["cpu"]), "cpu_ms": h["cpu"]["median_s"] * 1e3, "gpu": name(h["gpu"]), "gpu_ms": h["gpu"]["median_s"] * 1e3,
                   "gpu_vs_iterative_cpu": h["gpu_speedup"], "low": h["gpu_speedup_ci"][0], "high": h["gpu_speedup_ci"][1],
                   "gpu_first_call_ms": h["gpu"]["cold_first_call_s"] * 1e3, "gpu_copy_ms": h["gpu"]["transfer_round_trip_s"] * 1e3,
                   "worst_error_ratio": max(h["cpu"]["error_ratio"], h["gpu"]["error_ratio"])}
            if h["direct"]:
                ratio, (lo, hi) = bench.ratio_ci(h["direct"]["times_s"], h["gpu"]["times_s"])
                row.update(direct_ms=h["direct"]["median_s"] * 1e3, gpu_vs_direct_cpu=ratio, direct_low=lo, direct_high=hi)
            out.append(row)
    return out


def loose(log):
    """Float32 only, within 1e-4 of the float64 answer: a separate and easier question."""
    runs = [r for r in report.latest(log, "float32-match") if r["status"] == "ok"]
    return [{"n": p["n"], "cpu": p["cpu"], "gpu": p["gpu"], **{k + s: v for k in ("warm", "first") for s, v in
             (("", p[f"{k}_speedup"]), ("_low", p[f"{k}_speedup_ci"][0]), ("_high", p[f"{k}_speedup_ci"][1]))}} for p in runs[-1]["result"]["pairs"]] if runs else []


STRICT, LOOSE = {m: strict(l) for m, l in LOGS.items()}, {m: loose(l) for m, l in LOGS.items()}
FAILED = [{"n": r["params"].get("n"), "case": f"{r['params'].get('method', r['kind'])} {r['params'].get('dtype', '')} {r['params'].get('backend', '')}",
           "closest error, times the grid's own (limit 1.05)": (r["result"] or {}).get("error_ratio"), "reason": r["error"]} for r in records_in(LOG) if r["status"] == "failed"]
MACHINES = {}
for m, log in LOGS.items():
    e = (records_in(log) or [{"environment": {}}])[-1]["environment"]
    commits = sorted({str(r["environment"].get("git_commit")) for r in records_in(log)})
    MACHINES[m] = [META["cpu_model"] if m == HERE else e.get("cpu"), e.get("cuda_device") or "Apple GPU (MPS)", e.get("platform"), e.get("torch"), e.get("numpy"),
                   e.get("torch_threads"), PIN if m == HERE else "not recorded" if commits == ["None"] else ", ".join(commits)]

for filename, tables in (("comparison_strict.csv", STRICT), ("comparison_float32.csv", LOOSE)):
    rows = [{"machine": m, **r} for m, t in tables.items() for r in t]
    with open(RUN / filename, "w", newline="") as fh:
        w = csv.DictWriter(fh, list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)


def gpu_use():
    """Sampled GPU state during each stage. Power is the board's own reading, never turned into energy."""
    lines, out = (read(RUN / "gpu_telemetry.csv") or "").splitlines()[1:], []
    samples = []
    for line in lines:
        cell = [c.strip() for c in line.split(",")]
        try:
            samples.append((datetime.datetime.strptime(cell[0], "%Y/%m/%d %H:%M:%S.%f").timestamp(), cell[1:]))
        except (ValueError, IndexError):
            continue                                     # a line cut short when the sampler stopped
    for s in STAGES.values():
        if "started_utc" in s:
            a, b = (datetime.datetime.fromisoformat(s[k]).timestamp() for k in ("started_utc", "finished_utc"))
            inside = [v for t, v in samples if a <= t <= b]
            def column(i, pick):
                values = [float(v[i]) for v in inside if len(v) > i and v[i].replace(".", "", 1).isdigit()]
                return round(pick(values), 1) if values else "unknown"
            if inside:
                mean = lambda v: sum(v) / len(v)
                out.append([s["stage"], len(inside), column(0, mean), column(0, max), column(1, max), column(2, max), column(4, mean)])
    return out


# 11. Plots.
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, AQUA, YELLOW, INK, MUTED = "#257de0", "#00b894", "#f2a600", "#191919", "#666666"      # same colour per solver as the dashboard


def axes(title, ylabel, ns):
    fig, ax = plt.subplots(figsize=(8, 4.6), dpi=150, layout="constrained")
    ax.set_title(title, loc="left", color=INK, fontsize=12)
    ax.set_xscale("log", base=2)
    ax.set_xticks(ns, [f"{n}²" for n in ns])
    ax.minorticks_off()
    ax.set_xlabel("Grid points", color=MUTED)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.grid(axis="y", color="#e7e7e7", linewidth=0.8)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(colors=MUTED, length=0)
    ax.margins(x=0.12)
    return fig, ax


head = report.headline(report.benchmark_rows(LOG)) if LOG.exists() else []
if head:
    fig, ax = axes(f"Time to the same accuracy\n{HERE}", "Median time, ms (log scale)", [h["n"] for h in head])
    for key, label, colour in (("cpu", "Best multigrid or CG, CPU", BLUE), ("gpu", "Best multigrid or CG, GPU", YELLOW), ("direct", "Direct sine transform, CPU", AQUA)):
        points = [(h["n"], h[key]) for h in head if h[key]]
        if points:
            x, y = [n for n, _ in points], [r["median_s"] * 1e3 for _, r in points]
            spread = [[(r["median_s"] - (r["ci_low_s"] or r["min_s"])) * 1e3 for _, r in points], [((r["ci_high_s"] or r["max_s"]) - r["median_s"]) * 1e3 for _, r in points]]
            ax.errorbar(x, y, yerr=spread, color=colour, linewidth=2, marker="o", markersize=7, label=label)
            ax.annotate(f"{y[-1]:,.3g} ms", (x[-1], y[-1]), xytext=(9, -3), textcoords="offset points", color=INK, fontsize=9)
    ax.set_yscale("log")
    ax.legend(frameon=False, labelcolor=INK)
    fig.savefig(RUN / "plot_time.png")
    plt.close(fig)
if STRICT[HERE]:
    rows = STRICT[HERE]
    fig, ax = axes(f"GPU speed-up at the same accuracy, 95% intervals\n{HERE}", "CPU time / GPU time (log scale)", [r["n"] for r in rows])
    for key, lo, hi, label, colour in (("gpu_vs_iterative_cpu", "low", "high", "Against the fastest iterative CPU solver", BLUE),
                                       ("gpu_vs_direct_cpu", "direct_low", "direct_high", "Against the CPU direct solver", AQUA)):
        points = [r for r in rows if key in r]
        if points:
            x, y = [r["n"] for r in points], [r[key] for r in points]
            ax.errorbar(x, y, yerr=[[max(0, r[key] - r[lo]) for r in points], [max(0, r[hi] - r[key]) for r in points]], color=colour, linewidth=2, marker="o", markersize=7, label=label)
            ax.annotate(f"{y[-1]:.2f}x", (x[-1], y[-1]), xytext=(9, -3), textcoords="offset points", color=INK, fontsize=9)
    ax.set_yscale("log")
    ax.axhline(1, color=INK, linewidth=1, linestyle="--")
    ax.annotate("equal", (0.005, 1), xycoords=("axes fraction", "data"), xytext=(0, 3), textcoords="offset points", color=MUTED, fontsize=9)
    ax.legend(frameon=False, labelcolor=INK)
    fig.savefig(RUN / "plot_speedup.png")
    plt.close(fig)


# 12. Plain-English summary and the ZIP.
from IPython.display import Image, Markdown, display


def verdict(ratio, lo, hi, other):
    if lo > 1:
        return f"the GPU was **{ratio:.2f} times as fast** as {other} [{lo:.2f}, {hi:.2f}]"
    if hi < 1:
        return f"the GPU was **slower** than {other}, taking {1 / ratio:.2f} times as long (speed-up {ratio:.2f} [{lo:.2f}, {hi:.2f}])"
    return f"there was **no clear winner** between the GPU and {other} (speed-up {ratio:.2f} [{lo:.2f}, {hi:.2f}])"


f2 = lambda v: "" if v is None else f"{v:.2f}"
span = lambda r, k, lo, hi: f"{r[k]:.2f} [{r[lo]:.2f}, {r[hi]:.2f}]" if k in r else ""
out = [f"# Kaggle run {RUN_ID}", ""]
if QUICK:
    out += ["**QUICK STRUCTURE CHECK. Not a Kaggle run and not evidence.**", ""]
out += [f"CPU: {META['cpu_model']} ({CORES} logical CPUs available, {PROBE.get('torch_threads')} PyTorch threads). GPU: {gpu_name}, one of {len(gpus)} assigned. "
        f"Driver {gpus[GPU_INDEX]['driver_version'] if len(gpus) > GPU_INDEX else 'unknown'}, PyTorch {PROBE.get('torch')}. Code: `{PIN}`, "
        f"{'unchanged during the run' if SOURCE_CLEAN else '**CHANGED DURING THE RUN: do not use as evidence**'}, no patches.", ""]
if "install_fallback_torch" in STAGES:
    out += [f"The PyTorch supplied by Kaggle failed on this GPU, so {FALLBACK_TORCH} was tried ({STAGES['install_fallback_torch']['status']}). Both probes are in the ZIP.", ""]
out += ["## Findings", ""]
if STRICT[HERE]:
    big = STRICT[HERE][-1]
    out += [f"- At {big['n']}² and equal accuracy, {verdict(big['gpu_vs_iterative_cpu'], big['low'], big['high'], 'the fastest iterative CPU solver')}."]
    if "gpu_vs_direct_cpu" in big:
        out += [f"- At the same size, {verdict(big['gpu_vs_direct_cpu'], big['direct_low'], big['direct_high'], 'the CPU direct solver')}. That solver only works for constant coefficients on a box."]
    out += [f"- Every ranked answer ended within {max(r['worst_error_ratio'] for r in STRICT[HERE]):.3f} times the grid's own error; the limit is 1.05."]
else:
    out += ["- **No accuracy-matched CPU/GPU comparison was produced.** See the checks and stages below."]
threads = strict(THREADS)
if threads:
    t = threads[-1]
    out += [f"- With {CORES} CPU threads instead of {PROBE.get('torch_threads')}, at {t['n']}² {verdict(t['gpu_vs_iterative_cpu'], t['low'], t['high'], 'the fastest iterative CPU solver')}."]
out += ["", "Brackets are 95% intervals within this one session. They do not cover a different session, machine or GPU.", "", "## Checks before timing", "",
        f"Tests: {TESTS['passed']} passed, {TESTS['failure'] + TESTS['error']} failed, {TESTS['skipped']} skipped.", "",
        report.table(["result", "check", "detail"], [["pass" if c["passed"] else "FAIL" if c["blocking"] else "FAIL (not blocking)", c["check"], c["detail"]] for c in CHECKS]), "",
        "## Strict comparison: error within 1.05 times the grid's own", ""]
for m, rows in STRICT.items():
    out += [f"**{m}**", "", report.table(["n", "fastest iterative CPU", "ms", "fastest GPU", "ms", "GPU speed-up [95%]", "direct CPU, ms", "GPU against direct CPU [95%]", "GPU first call, ms", "one copy each way, ms"],
            [[r["n"], r["cpu"], f2(r["cpu_ms"]), r["gpu"], f2(r["gpu_ms"]), span(r, "gpu_vs_iterative_cpu", "low", "high"), f2(r.get("direct_ms")),
              span(r, "gpu_vs_direct_cpu", "direct_low", "direct_high"), f2(r["gpu_first_call_ms"]), f2(r["gpu_copy_ms"])] for r in rows]) if rows else "No result.", ""]
out += ["\"GPU first call\" is the first loose solve of that solver inside an already running process. For true cold starts use the next table.", "",
        "## Loose comparison: float32 only, within 0.0001 of the float64 answer", "", "An easier target. Do not mix these ratios with the table above.", ""]
for m, rows in LOOSE.items():
    out += [f"**{m}**", "", report.table(["n", "fastest CPU", "warm GPU speed-up [95%]", "first solve in a new process [95%]"],
            [[r["n"], r["cpu"], span(r, "warm", "warm_low", "warm_high"), span(r, "first", "first_low", "first_high")] for r in rows]) if rows else "No result.", ""]
out += ["## The machines are not comparable one to one", "", report.table(["", "CPU", "GPU", "system", "PyTorch", "NumPy", "PyTorch threads", "code commit"], [[m, *v] for m, v in MACHINES.items()]), "",
        "CPU, GPU, system, library versions and code differ together, so a difference between rows is not caused by the GPU alone. Compare CPU with GPU inside one machine. "
        "The GTX 960 log has no source commit or exact CPU name. The published logs were read, not changed.", "",
        "## Solver runs that failed", "", report.table(list(FAILED[0]), [[f2(v) if isinstance(v, float) else v for v in r.values()] for r in FAILED]) if FAILED else "None.", "",
        "## Stages", "", report.table(["stage", "status", "exit code", "seconds", "CPU time taken by other tenants", "throttled, s", "reason"],
        [[s["stage"], s["status"], s["exit_code"], s["seconds"], "unknown" if s.get("cpu_steal_share") is None else f"{s['cpu_steal_share']:.2%}",
          "unknown" if s.get("cgroup_throttled_s") is None else f"{s['cgroup_throttled_s']:.1f}", s.get("reason")] for s in STAGES.values()]), "",
        "## GPU during each stage (sampled every 5 s)", ""]
use = gpu_use()
out += [report.table(["stage", "samples", "mean use, %", "peak use, %", "peak memory, MiB", "peak °C", "mean board power, W"], use) if use else "Unknown: no telemetry.", "",
        "Stages mix CPU and GPU solvers, so mean use is not the GPU's efficiency. Power is a sampled board reading; no energy is calculated and no rating is converted.", "",
        "## Limits", "", "Generic 2D Poisson and laminar cavity problems on a shared cloud host. Not production CFD, not Ferrari work, not FIA-approved hardware, and not an input to the modelled fleet.", ""]
SUMMARY = "\n".join(str(x) for x in out)
(RUN / "summary.md").write_text(SUMMARY)
if "In" in globals():       # the exact cells that were executed
    (RUN / "notebook_cells.py").write_text("\n\n# ---- cell ----\n".join(In))
export_zip()
display(Markdown(SUMMARY))
for p in ("plot_time.png", "plot_speedup.png"):
    if (RUN / p).exists():
        display(Image(filename=str(RUN / p), width=800))
print(f"\nDownload: {ZIP}  ({ZIP.stat().st_size / 1e6:.2f} MB)\nSHA-256:  {sha256(ZIP)}")