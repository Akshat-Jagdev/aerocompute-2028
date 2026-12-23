"""Add a downloaded Kaggle run to this repository without touching existing evidence.

    .venv/bin/python scripts/import_kaggle.py ~/Downloads/aerocompute_kaggle_results.zip

Checks every file against the manifest, the log's hash chain and the source commit, then writes
results/kaggle-<run>.jsonl and reports/kaggle-<run>/. Refuses to overwrite. The dashboard finds the new log by itself.
The manifest detects damage and accidental edits; it cannot prove who produced the ZIP.
"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from aerocompute import records, report  # noqa: E402

MAX_BYTES = 200_000_000


def load(path):
    """Returns (manifest, {name: bytes}) after checking that the ZIP holds exactly what its manifest lists."""
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > MAX_BYTES:
            raise ValueError("ZIP is larger than any real run")
        found = [n for n in z.namelist() if n.count("/") == 1 and n.endswith("/manifest.json")]
        if len(found) != 1:
            raise ValueError("expected exactly one run with a manifest.json")
        prefix = found[0].removesuffix("manifest.json")
        manifest = json.loads(z.read(found[0]))
        files = {n.removeprefix(prefix): z.read(n) for n in z.namelist() if n != found[0] and not n.endswith("/")}
    if not re.fullmatch(r"\d{8}T\d{6}Z", manifest["run_id"]) or manifest["quick_check_only"]:
        raise ValueError(f"run {manifest['run_id']!r} is a quick check or has an unusable name")
    if set(files) != set(manifest["files"]):
        raise ValueError(f"files do not match the manifest: {sorted(set(files) ^ set(manifest['files']))}")
    for name, data in files.items():
        if name.startswith("/") or "\\" in name or ".." in Path(name).parts:
            raise ValueError(f"unsafe path {name!r}")
        if hashlib.sha256(data).hexdigest() != manifest["files"][name]["sha256"]:
            raise ValueError(f"{name} was changed after the run")
    return manifest, files


def install(path, root=ROOT):
    manifest, files = load(path)
    meta, checks = json.loads(files["metadata.json"]), json.loads(files["checks.json"])
    if manifest["patches"] or not meta.get("source_clean_after") or meta["source"]["commit"] != manifest["commit"]:
        raise ValueError("the source was modified or the run did not reach its final cells")
    if subprocess.run(["git", "cat-file", "-e", f"{manifest['commit']}^{{commit}}"], cwd=ROOT, capture_output=True).returncode:
        raise ValueError(f"commit {manifest['commit']} is not in this repository")
    if not checks["gate_open"]:
        raise ValueError("a correctness check failed in this run, so it holds no accepted timings")
    log, out = root / "results" / f"kaggle-{manifest['run_id']}.jsonl", root / "reports" / f"kaggle-{manifest['run_id']}"
    if log.exists() or out.exists():
        raise FileExistsError(f"{log.name} is already imported")
    with tempfile.TemporaryDirectory() as tmp:           # verify a copy first, so a bad log leaves nothing behind
        copy = Path(tmp) / "experiments.jsonl"
        copy.write_bytes(files["experiments.jsonl"])
        ok, message = records.verify(copy)
        if not ok:
            raise ValueError(f"log failed verification: {message}")
        same = report.markdown(copy) + "\n" == files.get("report/report.md", b"").decode()
    for name, data in files.items():
        if name != "experiments.jsonl":
            target = out / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_bytes(files["experiments.jsonl"])
    return log, out, message, same


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        log, out, message, same = install(sys.argv[1])
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as e:
        sys.exit(f"not imported: {e}")
    print(f"{log}\n{out}\nlog: {message}\nreport regenerates identically here: {'yes' if same else 'NO, compare before quoting it'}\n"
          f"Read {out.name}/summary.md, then follow the review checklist in HANDOVER.md before editing any claim.")
