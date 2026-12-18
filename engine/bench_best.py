"""Greedy, our own improver and Google's solvers on the same incidents. Run: .venv/Scripts/python bench_best.py [practice|demo|extreme]

Two questions: how much better is each single plan by our own measure, and does it help people by the end of the night?"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from statistics import mean, median, quantiles

import bench_plan
from bench import incidents, testset
from consequences import World
from improve import solve_improved
from optimise import solve_best
from solve import solve

SOLVERS = {"greedy": solve, "ours": solve_improved, "google": solve_best}


def play(row):
    out = {}
    for name, solver in SOLVERS.items():
        gain, ms = [], []

        def timed(*a):
            began = time.perf_counter()
            plan = solver(*a)
            ms.append((time.perf_counter() - began) * 1000)
            gain.extend(plan.gain)
            return plan
        world = World(testset.make(row))
        alerts = sum(n for k, n in bench_plan.run(world, solver=timed)[2].items() if k.startswith("ALERT"))
        out[name] = world.score(), gain, ms, alerts
    return out


def met(score, item):
    x = score["items"].get(item)
    return x["met"] / (x["met"] + x["missed"]) if x and x["met"] + x["missed"] else None


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    what = (sys.argv[1:] or ["practice"])[0]
    assert what != "final"
    rows = incidents(what)
    with ProcessPoolExecutor() as pool:
        res = list(pool.map(play, rows))
    for item in testset.ENGINE_ITEMS:
        print(f"{item:15} " + "   ".join(
            f"{name} {mean(m for r in res if (m := met(r[name][0], item)) is not None):.3f} ({sum(r[name][0]['items'].get(item, {'met': 0})['met'] for r in res)} units)"
            for name in SOLVERS))
    for name in SOLVERS:
        s, ms = [r[name][0] for r in res], [m for r in res for m in r[name][2]]
        cold = [1 - x["cold_person_hours"] / x["cold_if_nothing_sent"] for x in s if x["cold_if_nothing_sent"]]
        print(f"{name:10} cold avoided {mean(cold):.3f}  cold hours {sum(x['cold_person_hours'] for x in s):.0f}  left out {sum(x['groups_left_out'] for x in s)}  "
              f"families split {sum(x['families_split'] for x in s)}  wasted {sum(sum(x['wasted'].values()) for x in s)}  alerts {sum(r[name][3] for r in res)}  "
              f"ms: median {median(ms):.0f}, 99% under {quantiles(ms, n=100)[-1]:.0f}, most {max(ms):.0f}")
    for name in ("ours", "google"):
        gain = [g for r in res for g in r[name][1]]
        better = [(b - a) / abs(a) if a else 1 for _, a, b, _ in gain if b > a]
        print(f"{name}: better than greedy in {len(better) / len(gain):.0%} of {len(gain)} single plans, middle gain {median(better) if better else 0:.1%}")
