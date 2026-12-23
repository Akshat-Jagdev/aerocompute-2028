"""Append-only JSONL experiment log with a hash chain.

Tamper-EVIDENT, not tamper-proof: editing or deleting a line in the middle breaks the chain,
but anyone with write access can rewrite the whole file, and dropping the newest lines is only
detected if the last hash was noted elsewhere (see head()).
"""
import datetime
import functools
import hashlib
import json
import os
import platform
import subprocess
from pathlib import Path

RULES = "FIA-2027-F1-SectionF-Iss02-2026-12-10/AppendixF2 (research label, not a compliance claim)"
GENESIS = "0" * 64
SCHEMAS = Path(__file__).resolve().parent.parent / "schemas"
VERSION = 1               # of a log line; lines written before versioning have none and count as version 0


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


@functools.cache
def validator(name):
    from jsonschema import Draft202012Validator
    return Draft202012Validator(json.loads((SCHEMAS / f"{name}.json").read_text()))


def problem(name, data):
    """First schema violation as 'field: message', or None."""
    e = min(validator(name).iter_errors(data), key=lambda e: list(map(str, e.absolute_path)), default=None)
    return e and f"{'.'.join(map(str, e.absolute_path)) or 'top level'}: {e.message[:200]}"


def read_config(path):
    """A JSON config, checked against the schema it names, e.g. "schema": "aerocompute/workloads.v1"."""
    known = sorted(p.stem for p in SCHEMAS.glob("*.json") if p.stem != "record.v1")
    try:
        config = json.loads(Path(path).read_text())
    except json.JSONDecodeError as e:
        raise ValueError(f"{path}: not valid JSON: {e}") from None
    named = str(config.get("schema") if isinstance(config, dict) else None).removeprefix("aerocompute/")
    if named not in known:
        raise ValueError(f"{path}: schema: must be one of {', '.join('aerocompute/' + k for k in known)}")
    if wrong := problem(named, config):
        raise ValueError(f"{path}: {wrong}")
    return config


def cpu_name():
    """Exact product name on Linux; platform.processor() only says x86_64 there."""
    try:
        names = [line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")]
    except OSError:
        names = []
    return names[0] if names else platform.processor() or None


def environment():
    import numpy
    import torch

    from .solver import available_devices

    def run(*cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=5,
                                  cwd=Path(__file__).parent).stdout.strip() or None
        except (OSError, subprocess.TimeoutExpired):
            return None

    env = {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu": run("sysctl", "-n", "machdep.cpu.brand_string") or cpu_name(),
        "cpu_count": os.cpu_count(),
        "cpus_available": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count(),
        "python": platform.python_version(),
        "numpy": numpy.__version__,
        "torch": torch.__version__,
        "torch_threads": torch.get_num_threads(),
        "devices_available": available_devices(),
        "git_commit": run("git", "rev-parse", "--short", "HEAD"),
        "git_dirty": bool(run("git", "status", "--porcelain", "--", ":/", ":(exclude,top)results", ":(exclude,top)reports")),
        "power": (run("pmset", "-g", "batt") or "").split("\n")[0] or None,
        "load_average": os.getloadavg()[0] if hasattr(os, "getloadavg") else None,  # not on Windows
    }
    if "cuda" in env["devices_available"]:
        env["cuda_device"] = torch.cuda.get_device_name(0)
    return env


def read(path):
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def verify(path):
    """Returns (ok, message)."""
    if not Path(path).exists():
        return False, f"no log at {path}"
    prev = GENESIS
    try:
        records = read(path)
    except json.JSONDecodeError as e:
        return False, f"unreadable line: {e}"
    for i, rec in enumerate(records):
        body = {k: v for k, v in rec.items() if k != "record_hash"}
        if rec.get("prev_hash") != prev:
            return False, f"record {i}: chain broken"
        if rec.get("record_hash") != digest(body):
            return False, f"record {i}: content changed"
        if rec.get("params_hash") != digest(rec.get("params")):
            return False, f"record {i}: parameter hash mismatch"
        version = rec.get("schema_version", 0)
        if version not in (0, VERSION):
            return False, f"record {i}: schema version {version} is newer than this program understands"
        if version and (wrong := problem("record.v1", rec)):
            return False, f"record {i}: {wrong}"
        prev = rec["record_hash"]
    return True, f"{len(records)} records, head {prev[:12]}"


def versions(path):
    """How many lines of each schema version, e.g. {0: 223, 1: 12}."""
    found = [r.get("schema_version", 0) for r in read(path)]
    return {v: found.count(v) for v in sorted(set(found))}


def head(path):
    records = read(path)
    return records[-1]["record_hash"] if records else GENESIS


def append(path, kind, params, result=None, status="ok", error=None, env=None):
    """kind e.g. 'benchmark'; status 'ok' | 'failed' (failures are records too)."""
    if status not in ("ok", "failed"):
        raise ValueError("status must be 'ok' or 'failed'")
    if Path(path).exists():
        ok, message = verify(path)
        if not ok:
            raise RuntimeError(f"refusing to append to a damaged log: {message}")
    rec = {
        "schema_version": VERSION,
        "time_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "kind": kind, "rules_label": RULES, "params": params, "params_hash": digest(params),
        "status": status, "result": result, "error": error,
        "environment": env if env is not None else environment(),
        "prev_hash": head(path),
    }
    rec["record_hash"] = digest(rec)
    if wrong := problem("record.v1", json.loads(json.dumps(rec, allow_nan=False))):   # as it will be read back
        raise ValueError(f"record of kind '{kind}' does not fit its schema: {wrong}")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    text = Path(path).read_text() if Path(path).exists() else ""
    with open(path, "a") as fh:  # shortcut: single writer assumed, add file locking before parallel runs
        fh.write("\n" * bool(text and not text.endswith("\n")) + json.dumps(rec, sort_keys=True, allow_nan=False) + "\n")
    return rec
