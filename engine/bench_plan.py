"""The whole engine on the simulator.

python bench_plan.py [practice|demo|extreme]     scores. Never "final" before the end
python bench_plan.py checks                      practice again: did the safety check ever have to step in? How long does a plan take?
python bench_plan.py practice best               the same with the optimiser (needs ortools: .venv/Scripts/python)
python bench_plan.py story SCENE [seed]          what it decides, as it happens"""
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import rules as R
from bench import confirm, forecast, incidents, read, testset
from check import checked
from consequences import HOURS, World
from ledger import Ledger, Trip
from records import Records
from solve import describe, solve

STEP, HANDLING = 0.1, 0.3                   # in the simulator a trip leaves this long after approval
CALL_H = 0.2                                # guess: how long until a coordinator has called a group that seems to have left
RESULTS = {"approved", "late", "delivered", "sheltered", "shelter_full", "failed", "returned", "cancelled"}


def run(world, tell=None, solver=solve):
    """Plays the coordinator's app: feeds news in, shows the first few suggestions, approves nothing itself (the simulator does)."""
    rec, led, leaves, calls, done, count, x = Records(), Ledger(), {}, [], set(), Counter(), world._x
    for n in range(int(HOURS / STEP)):
        h, news = round(n * STEP, 2), n % 5 == 0            # with no news, look again every half hour
        for e in world.feed_until(h):
            if e["id"] in done:
                continue
            done.add(e["id"])
            news = True
            if e["type"] in RESULTS:
                t = led.apply(e)
                if t and e["type"] == "approved":
                    leaves[t.id] = e["hour"] + HANDLING
                if e["type"] == "late":                     # it has not set out, so it can still be changed
                    leaves.pop(e["receipt"], None)
                if tell and e["type"] in ("failed", "shelter_full", "delivered", "sheltered"):
                    tell(h, f"   {e['type']} {e.get('reason', e.get('quantity', ''))}: {e['receipt']}")
                continue
            group = rec.apply(e, read(world._key[e["id"]]) if e["type"] == "message" else None)
            if e["type"] == "message" and group and group.says_left == e["id"]:
                calls.append((h + CALL_H, e, group))
            if e["type"] == "message" and group and e["id"] in group.for_112:
                world.pass_to_112(h, e["id"])
        for at, e, group in [c for c in calls if c[0] <= h]:
            calls.remove((at, e, group))
            confirm(rec, e, group, h)
            news = True
        for id in [i for i, at in leaves.items() if at <= h]:
            led.apply({"id": f"left {id}", "type": "left", "hour": h, "receipt": id})
            del leaves[id]
        led.tidy(rec, h)
        if not news:
            continue
        began, roads = time.perf_counter(), led.roads(rec)
        plan = checked(solver(rec, led, roads, h, forecast(x, h), x.hour(h)), rec, led, roads, h)
        ms = (time.perf_counter() - began) * 1000
        count.update(plans=1, ms=ms, over_100_ms=ms > 100, over_1_s=ms > 1000)
        count.update(f"ALERT {a.split(': ', 1)[-1]}" for a in plan.alerts)
        waiting = {t.id for t in led.active() if t.status == "asked"} - {c[0] for c in plan.cancel}
        plan.suggest = plan.suggest[:max(0, R.ON_DESK - len(waiting))]
        if tell:
            plan.short, short = [], plan.short
            for line in describe(plan, rec, led):
                tell(h, line)
            plan.short = short
        for id, why, _ in plan.cancel:
            count["called off: " + ("moved to someone more urgent" if why.startswith("moved") else why.split(":")[0] if "can no longer" not in why
                                    else "giver can no longer give it")] += 1
            world.cancel(h, id)
            led.apply({"id": f"off {id}", "type": "cancelled", "hour": h, "receipt": id})
        for s in plan.suggest:
            receipt = world.send(h, rec.offers[s.offer].listings[0], rec.groups[s.group].messages[-1], s.quantity)["receipt"]
            led.ask(Trip(receipt, s.offer, s.group, s.item, s.quantity, s.tier, h, path=s.path))
    return rec, led, count


def full_engine(world):
    run(world)


def best_engine(world):
    from optimise import solve_best
    run(world, solver=solve_best)


def counts(row):
    return run(World(testset.make(row)))[2]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    what = (sys.argv[1:] or ["practice"])[0]
    if what == "story":
        x = testset.make({"scene": sys.argv[2], "seed": int((sys.argv[3:] or [3])[0])})
        world = World(x)
        print(x.s["story"])
        _, _, c = run(world, lambda h, text: print(x.clock(h), text))
        print(world.score(), dict(c), sep="\n")
    elif what == "checks":
        with ProcessPoolExecutor() as pool:
            total = sum(pool.map(counts, incidents("practice")), Counter())
        print(f"{total['ms'] / total['plans']:.1f} ms a plan on average")
        print(*(f"  {k:44}{v:.0f}" for k, v in total.most_common() if k != "ms"), sep="\n")
    else:
        testset.play(what, best_engine if "best" in sys.argv else full_engine)
