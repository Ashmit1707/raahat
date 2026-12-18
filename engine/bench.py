"""How good are the records, the emergency split and the order? Scored against the simulator's hidden truth.

Run: python bench.py [practice|demo|extreme]      never "final" before the end
     python bench.py show SCENE [seed] [hour]     the list a coordinator would see"""
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "simulation"))
from priority import lines
from records import Records

import testset
from consequences import first_come


def incidents(name):
    return [r for r in json.loads(testset.FILE.read_text(encoding="utf-8")) if r["set"] == name]


def read(key):
    """Stands in for the message reader: the facts in the text, never who wrote it or how many they really are."""
    says = key.get("says")
    return {k: says[k] for k in ("size", "place", "situation", "vulnerable")} | {"needs": says["needs"] + says["hinted"]} if says \
        else {"withdrawn": True}


def confirm(rec, e, group, hour):
    """Stands in for the coordinator who calls a group that seems to have left. Whoever only passed a message on cannot speak for it."""
    if e["type"] == "message" and group and group.says_left == e["id"]:
        rec.apply({"id": f"left? {e['id']}", "type": "left_confirmed", "hour": hour, "group": group.id, "message": e["id"], "yes": e["from"] == group.phone})


def forecast(x, hour):
    """Stands in for the weather service: the coldest of the next 6 hours, as if forecasts were perfect."""
    return lambda place: min(x.celsius(place or x.place, hour + n) for n in range(7))


def records_engine(world, ordered=True):
    """Records + emergency split + priority, followed by the simplest matching: first listed offer, whole need.
    Without the later segments, so this shows only what the first three add. The whole engine: bench_plan.py."""
    rec, left, tried, asked, gone, stock = Records(), {}, set(), {}, set(), {}
    for n in range(32):                     # every half hour
        h = n / 2
        for e in world.feed_until(h):
            if e["id"] in rec.seen:
                continue
            if e["type"] in ("failed", "shelter_full"):
                need, quantity = asked.pop(e["receipt"], (None, 0))
                if need:
                    left[need] = left.get(need, 0) - quantity
            group = rec.apply(e, read(world._key[e["id"]]) if e["type"] == "message" else None)
            confirm(rec, e, group, h)
            if e["type"] == "message" and group and e["id"] in group.for_112:
                world.pass_to_112(h, e["id"])
        for g in rec.groups.values():
            if not g.open and g.id not in gone:
                gone.add(g.id)
                for receipt, (need, _) in asked.items():
                    if need[0] == g.id:
                        world.cancel(h, receipt)
        todo = lines(rec, h, forecast(world._x, h))
        if not ordered:
            todo.sort(key=lambda x: (rec.groups[x.group].since, x.group))
        for line in todo:
            need = (line.group, line.item, line.vulnerable)
            for o in rec.live_offers(h):
                want = line.quantity - left.get(need, 0)
                give = min(want, o.quantity - stock.get(o.id, 0))
                if give < 1 or o.item != line.item or (o.id, need) in tried or line.item == "heated_shelter" and give < want:
                    continue
                tried.add((o.id, need))
                receipt = world.send(h, o.listings[0], rec.groups[line.group].messages[-1], give)["receipt"]
                asked[receipt] = (need, give)
                stock[o.id] = stock.get(o.id, 0) + give
                left[need] = left.get(need, 0) + give


def arrival_order(world):
    records_engine(world, ordered=False)


def judge(row):
    """Compare the finished records with the truth, message by message."""
    x, rec, c = testset.make(row), Records(), Counter()
    owner, first_of, stock_of = {}, {}, {}             # record -> true group, true group -> its first record
    for e in x.feed:
        key = x.key[e["id"]]
        if e["type"] == "message":
            facts, before = read(key), len(rec.groups)
            known = e["from"] in rec.by_phone
            got = rec.apply(e, facts)
            confirm(rec, e, got, e["hour"])
            if key["go_to_112"]:
                c["emergency messages"] += 1
                c["emergency messages caught"] += bool(got and (e["id"] in got.for_112 or key["why"].startswith("old") and got.for_112))
            elif got and e["id"] in got.for_112:
                c["false alarms"] += 1
            true = key["group"]
            if not true or facts.get("withdrawn") or not got:
                continue
            new = len(rec.groups) > before
            if new:
                owner[got.id] = true
            if true not in first_of:
                first_of[true] = got.id
                c["real groups heard"] += 1
                c["real groups lost in another"] += not new
            elif not known:
                c["second reports"] += 1
                c["second reports joined"] += not new and owner.get(got.id) == true
                c["second reports joined wrongly"] += not new and owner.get(got.id) != true
                c["second reports flagged maybe"] += new and first_of[true] in got.maybe_same_as
            if new and got.maybe_same_as:
                c["maybe flags"] += 1
        else:
            before = len(rec.offers)
            got = rec.apply(e)
            if e["type"] == "offer":
                true, new = key["offer"], len(rec.offers) > before
                if key["why"] == "same stock listed again":
                    c["copied listings"] += 1
                    c["copied listings joined"] += not new and stock_of.get(got.id) == true
                else:
                    c["real offers"] += 1
                    c["real offers lost in another"] += not new
                if new:
                    stock_of[got.id] = true
    c["records"] = len(rec.groups)
    return c


def show(scene, seed=3, hour=4.0):
    x, rec = testset.make({"scene": scene, "seed": seed}), Records()
    for e in x.feed:
        if e["hour"] <= hour:
            confirm(rec, e, rec.apply(e, read(x.key[e["id"]]) if e["type"] == "message" else None), hour)
    print(f"{scene}, {x.clock(hour)}: {x.s['story']}\n\nStraight to 112")
    for g in rec.groups.values():
        if g.for_112:
            print(f"  {g.id} at {g.place}: {', '.join(g.danger) or 'handed over earlier'}")
    print("\nWho comes first")
    for n, i in enumerate(lines(rec, hour, forecast(x, hour)), 1):
        print(f"  {n:2}. tier {i.tier}  {i.group:4} {i.quantity:3} {i.item:15} for {i.people}{' vulnerable' if i.vulnerable else ''}"
              f"{'' if i.asked else ' (not asked, likely)'}: {i.why}")
    print("\nTo check")
    for g in rec.groups.values():
        if g.open and g.checks():
            print(f"  {g.id} ({g.people} at {g.place}): {' '.join(g.checks())}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    what = (sys.argv[1:] or ["practice"])[0]
    if what == "show":
        show(sys.argv[2], *(f(v) for f, v in zip((int, float), sys.argv[3:])))
        sys.exit()
    rows = incidents(what)
    with ProcessPoolExecutor() as pool:
        total = sum(pool.map(judge, rows), Counter())
    for k, v in total.items():
        print(f"  {k:34}{v}")
    if "records" not in sys.argv:
        for engine in (first_come, arrival_order, records_engine):
            testset.play(what, engine)
