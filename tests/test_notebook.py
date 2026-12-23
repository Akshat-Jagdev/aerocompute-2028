"""Exercise the findings cell without starting Kaggle, installing packages or timing anything."""
import json
from pathlib import Path
from types import SimpleNamespace


def test_unverified_results_and_missing_baselines_are_withheld():
    notebook = Path(__file__).parents[1] / "notebooks" / "aerocompute_kaggle.ipynb"
    cells = ["".join(cell["source"]) for cell in json.loads(notebook.read_text())["cells"]]
    source = next(s for s in cells if "LOG_OK =" in s)
    findings = source[source.index("LOG_OK ="):source.index('out += ["", "Brackets')]

    def forbidden(*args):
        raise AssertionError("unverified comparison accessed")

    for clean, verified in [(False, True), (True, False), (True, True)]:
        stages = {"verify_main": {"status": "ok" if verified else "failed"}, "verify_threads": {"status": "failed"}}
        env = dict(STAGES=stages, SOURCE_CLEAN=clean, out=[], STRICT={"here": []}, HERE="here",
                   LOG=None, THREADS=None, PETSC_OK=True, report=SimpleNamespace(latest=lambda *args: []),
                   COMPARED=[{"workload": "example"}], VALIDATED=[], strict=forbidden,
                   repeatability=(lambda: {}) if clean and verified else forbidden)
        exec(findings, env)
        expected = "comparison withheld" if clean and verified else "No findings"
        assert expected in " ".join(env["out"])
