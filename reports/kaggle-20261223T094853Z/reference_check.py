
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
