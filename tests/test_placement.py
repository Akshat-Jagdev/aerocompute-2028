import math
import random
from collections import Counter
from types import SimpleNamespace

import pytest

from aerocompute import placement, runtime, scheduler
from aerocompute.placement import Device, Infeasible, Job


def dev(name, count, mem=math.inf):
    return Device(name, "cpu", 1, mem, count)


def optimum(devices, jobs):
    return scheduler.exact(devices, jobs, sum(d.available for d in devices))["makespan_s"]


def counts(devices):
    return {d.name: d.available for d in devices}


def check(devices, jobs, plan):
    """Every job placed exactly once, on a slot that may run it, with no overlap, and the makespan is the last finish."""
    slots, by_name, load = placement._slots(devices, counts(devices)), {j.name: j for j in jobs}, {}
    assert Counter(a["job"] for a in plan["assignments"]) == {j.name: j.count for j in jobs}
    for a in plan["assignments"]:
        job, d = by_name[a["job"]], slots[a["slot"]]
        assert a["device"] == d.name and placement.eligible(job, d)
        assert a["start_s"] == pytest.approx(load.get(a["slot"], 0)) and a["end_s"] - a["start_s"] == pytest.approx(job.runtime_s[d.name])
        load[a["slot"]] = a["end_s"]
    assert plan["makespan_s"] == pytest.approx(max(load.values()))


def instance(rng):
    devices = [dev("a", rng.randint(1, 3), 8), dev("b", rng.randint(1, 2), 32), dev("c", rng.randint(0, 2), 64)]
    present = [d for d in devices if d.available]
    jobs = []
    for i in range(rng.randint(1, 4)):
        mem, able = rng.choice([1, 16]), [d for d in present if rng.random() < 0.7]
        able = able if any(d.mem_gb >= mem for d in able) else [*able, devices[1]]
        jobs.append(Job(f"j{i}", rng.randint(1, 4), mem, {d.name: rng.choice([1, 3, 10, 100]) * rng.uniform(0.5, 2) for d in able}))
    return devices, jobs


def test_every_rule_places_every_job_once_on_a_device_that_can_run_it():
    rng = random.Random(5)
    for seed in range(200):
        devices, jobs = instance(rng)
        n, todo = counts(devices), placement.arrival_order(jobs, seed)
        lpt = placement.dispatch(devices, n, todo, "lpt")
        best = placement.optimise_dispatch(devices, n, jobs)
        for plan in (placement.dispatch(devices, n, todo, "fifo"), placement.dispatch(devices, n, todo, "greedy"), lpt, best):
            check(devices, jobs, plan)
        assert best["makespan_s"] <= lpt["makespan_s"] * (1 + 1e-9)


def test_no_rule_beats_the_exact_optimum():
    rng = random.Random(6)
    for seed in range(25):
        devices, jobs = instance(rng)
        best = optimum(devices, jobs)
        for rule in runtime.RULES:
            assert runtime.place(devices, counts(devices), jobs, rule, seed)["makespan_s"] >= best * (1 - 1e-6), (seed, rule)


@pytest.mark.parametrize("m", [2, 3])
def test_graham_worst_case_for_longest_first(m):
    lengths = [x for x in range(2 * m - 1, m, -1) for _ in range(2)] + [m] * 3
    jobs = [Job(f"t{t}", lengths.count(t), 0, {"a": t}) for t in dict.fromkeys(lengths)]
    d = [dev("a", m)]
    lpt = runtime.place(d, {"a": m}, jobs, "lpt")["makespan_s"]
    assert optimum(d, jobs) == pytest.approx(3 * m) and lpt / (3 * m) == pytest.approx(4 / 3 - 1 / (3 * m))
    assert runtime.place(d, {"a": m}, jobs, "optimised")["makespan_s"] <= lpt


def test_earliest_finish_trap():
    d, flexible, locked = [dev("a", 1), dev("b", 1)], Job("flexible", 1, 0, {"a": 10, "b": 10.1}), Job("locked", 1, 0, {"a": 10})
    n = {"a": 1, "b": 1}
    assert placement.dispatch(d, n, [flexible, locked], "greedy")["makespan_s"] == 20       # takes the only device the next job can use
    assert placement.optimise_dispatch(d, n, [flexible, locked])["makespan_s"] == optimum(d, [flexible, locked]) == pytest.approx(10.1)


def test_one_long_job_arriving_last():
    d, short, long = [dev("a", 2)], Job("short", 4, 0, {"a": 1}), Job("long", 1, 0, {"a": 4})
    todo = [short] * 4 + [long]
    assert placement.dispatch(d, {"a": 2}, todo, "greedy")["makespan_s"] == placement.dispatch(d, {"a": 2}, todo, "fifo")["makespan_s"] == 6
    assert placement.dispatch(d, {"a": 2}, todo, "lpt")["makespan_s"] == placement.optimise_dispatch(d, {"a": 2}, [short, long])["makespan_s"] == 4


@pytest.mark.parametrize("bad", [math.nan, 0, -1, math.inf])
def test_unusable_run_times(bad):
    with pytest.raises(ValueError):
        Job("j", 1, 0, {"a": bad})


def test_unusable_jobs():
    for args in ((0, 0, {"a": 1}), (1.5, 0, {"a": 1}), (1, -1, {"a": 1}), (1, math.nan, {"a": 1}), (1, 0, {})):
        with pytest.raises(ValueError):
            Job("j", *args)
    twins = [Job("same", 1, 0, {"a": 1}), Job("same", 1, 0, {"a": 2})]
    with pytest.raises(ValueError, match="unique"):
        placement.dispatch([dev("a", 1)], {"a": 1}, twins, "lpt")
    for job in (Job("j", 1, 0, {"b": 1}), Job("j", 1, 9, {"a": 1})):          # unknown device, too little memory
        with pytest.raises(Infeasible, match="'j'"):
            placement.dispatch([dev("a", 1, 8)], {"a": 1}, [job], "fifo")


# ---- runtime.py without any hardware ----
def profile(**changes):
    cube = lambda c: {f"diffusion3d-{n}": {"cpu": [c * n**3] * 3, "gpu": [c * n**2] * 3} for n in (10, 20, 40)}
    return {"solo": cube(1e-6), "loaded": cube(2e-6) | {"m": {"cpu": [0.5, 0.7, 0.6]}}, "workers": {"cpu": 2, "gpu": 1},
            "memory_bytes": {f"diffusion3d-{n}": {"cpu": n**3 * 1000, "gpu": None} for n in (10, 20, 40)} | {"m": {"cpu": 5000}},
            "memory_limit_bytes": {"cpu": 10**9, "gpu": None}, "ratios": []} | changes


def test_run_times_follow_a_power_law_and_are_never_extrapolated():
    p = profile()
    for n in (10, 15, 20, 33, 40):
        assert runtime.runtime(p, f"diffusion3d-{n}", "cpu") == pytest.approx(2e-6 * n**3)
        assert runtime.runtime(p, f"diffusion3d-{n}", "gpu", "solo") == pytest.approx(1e-6 * n**2)
    assert runtime.runtime(p, "m", "cpu") == 0.6 and runtime.runtime(p, "m", "gpu") is None
    for name in ("diffusion3d-9", "diffusion3d-41"):
        with pytest.raises(ValueError, match="outside the profiled range"):
            runtime.runtime(p, name, "cpu")
    for name in ("other", "diffusion3d-x", "other-20"):
        with pytest.raises(ValueError, match="not profiled"):
            runtime.runtime(p, name, "cpu")


def test_memory_and_allowed_devices():
    p = profile()
    assert runtime.memory_need(p, "diffusion3d-20", "cpu") == 8_000_000
    assert runtime.memory_need(p, "diffusion3d-21", "cpu") == 64_000_000      # next larger measured size
    job = lambda limits=None, **item: runtime.problem(profile(**limits or {}), [{"type": "diffusion3d-21", "count": 1, **item}])[2][0]
    small = {"memory_limit_bytes": {"cpu": 63_999_999, "gpu": None}}
    assert set(job().runtime_s) == {"cpu", "gpu"} and set(job(devices=["cpu"]).runtime_s) == {"cpu"} and set(job(small).runtime_s) == {"gpu"}
    with pytest.raises(Infeasible, match=r"needs 0.06 GB.*not allowed"):
        job(small, devices=["cpu"])
    with pytest.raises(Infeasible, match="cannot solve it accurately"):
        runtime.problem(p, [{"type": "m", "count": 1, "devices": ["gpu"]}])


@pytest.mark.parametrize("batch", [[], [{"type": "m", "count": 0}], [{"type": "m", "count": 1.5}], [{"type": "m", "count": 1, "speed": 2}],
                                   [{"type": "m", "count": 1}, {"type": "m", "count": 2}]])
@pytest.mark.parametrize("rule", ["optimised", "greedy"])
def test_unusable_batches(batch, rule):
    with pytest.raises(ValueError):
        runtime.plan(profile(), batch, rule)


def test_plan_interval_and_optimum():
    batch = [{"type": "diffusion3d-40", "count": 3}, {"type": "m", "count": 2}]
    p = runtime.plan(profile(ratios=[1.1, 0.9, 1.3]), batch)
    assert p["interval_s"] == pytest.approx([0.9 * p["predicted_s"], 1.3 * p["predicted_s"]]) and p["coverage"] == 0.5
    assert p["optimum_s"] <= p["predicted_s"] * (1 + 1e-9)
    assert runtime.plan(profile(), batch)["interval_s"] is None and p["estimated"] == []
    assert runtime.plan(profile(), [{"type": "diffusion3d-15", "count": 1}, *batch])["estimated"] == ["diffusion3d-15"]


def test_slots_reach_workers_that_can_run_the_job():
    pool = SimpleNamespace(workers=[SimpleNamespace(kind=k) for k in ("cpu", "cpu", "gpu")])
    for only, kind in (("m", "cpu"), ("diffusion3d-40", "gpu")):
        batch = [{"type": only, "count": 4, "devices": [kind]}, {"type": "diffusion3d-20", "count": 3}]
        for rule in runtime.RULES:
            queues = runtime.queues_of(pool, runtime.plan(profile(), batch, rule)["assignments"])
            assert sum(map(len, queues)) == 7 and all(w.kind == kind for w, q in zip(pool.workers, queues) if only in q)


def test_score_by_hand():
    rule = lambda times, predicted=10, optimum=10: {"times_s": times, "predicted_s": predicted, "interval_s": [9, 12], "coverage": 0.8, "optimum_s": optimum}
    first = {"solo_predicted_s": 5, "rules": {"fifo": rule([20, 20]), "greedy": rule([10, 10]), "lpt": rule([8, 10]), "optimised": rule([9, 11], 10, 8)}}
    second = {"solo_predicted_s": 10, "rules": {k: rule([10, 10], optimum=None) for k in runtime.RULES}}
    s = runtime.score([first, second])
    assert s["inside_interval"] == 7 and s["predictions"] == 8 and s["coverage_expected"] == 0.8      # only fifo's 20 s falls outside
    assert s["rules"]["fifo"] == {"measured_over_greedy": 1.5, "worst_over_greedy": 2, "best_over_greedy": 1, "predicted_gap_to_optimum_max": 0, "optimum_proved": 1}
    assert s["rules"]["optimised"]["predicted_gap_to_optimum_max"] == 0.25 and s["rules"]["lpt"]["best_over_greedy"] == 0.9
    assert s["median_error"] == 0 and s["worst_error"] == 0.5 and s["solo_measured_over_predicted"] == 1.5
