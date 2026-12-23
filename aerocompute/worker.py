"""One long-lived solver process. First line: {"method", "backend", "dtype"}. Then one job per line: {"dir", "tols"}; the last tolerance is used.

Same protocol as petsc_worker.py serve, so runtime.py treats a CPU rank and a GPU alike. A job is set-up plus solve.
"""
import json
import sys
import time

from . import elliptic


def main():
    how, systems = json.loads(sys.stdin.readline()), {}
    for line in sys.stdin:
        q = json.loads(line)
        try:
            if q["dir"] not in systems:
                systems[q["dir"]] = elliptic.load(q["dir"])
            s, memory = systems[q["dir"]], None
            if how["backend"] == "torch-cuda":
                import torch
                torch.cuda.reset_peak_memory_stats()
            t = time.perf_counter()
            solver = elliptic.Solver(how["method"], how["backend"], how["dtype"], s)
            t1 = time.perf_counter()
            x, its, met = solver.solve(q["tols"][-1])
            t2 = time.perf_counter()
            if how["backend"] == "torch-cuda":
                memory = int(torch.cuda.max_memory_allocated())
            answer = {"runs": [{"setup_s": t1 - t, "solve_s": t2 - t1, "iterations": its, "converged": met is not None, "error": s.error(x)}], "peak_rss_bytes": memory}
            del solver
        except (ValueError, RuntimeError, MemoryError) as e:
            answer = {"failed": f"{type(e).__name__}: {e}"}
        print(json.dumps(answer), flush=True)


if __name__ == "__main__":
    main()
