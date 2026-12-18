"""Does segment 4 agree with what really happens to a trip in the simulator? Practice incidents only. Run: python bench_reach.py

Compares at random hours, for random offers and groups: our answer from the news, against the simulator's true roads.
Uses no driver data: the simulator has none, so this is the first trip of the night, our weakest case."""
import random
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from bench import incidents, read, testset
from consequences import World
from reach import Roads, main_place, reach
from records import Records


def judge(row):
    x, c, rng = testset.make(row), Counter(), random.Random(row["seed"])
    for hour in (2, 5, 8, 11):
        world, rec, who = World(x), Records(), {}
        for e in x.feed:
            if e["hour"] > hour:
                break
            got = rec.apply(e, read(x.key[e["id"]]) if e["type"] == "message" else None)
            if got and e["type"] in ("message", "offer"):
                who.setdefault(got.id, x.key[e["id"]]["group" if e["type"] == "message" else "offer"])
        roads, main = Roads(rec.roads), main_place(rec)
        groups = [g for g in rec.groups.values() if g.open and who.get(g.id)]
        offers = [o for o in rec.live_offers(hour) if o.item != "heated_shelter"]
        for _ in range(15 if groups and offers else 0):
            g, o = rng.choice(groups), rng.choice(offers)
            if o.condition == "only in daylight":
                continue
            ours = reach(o, g, roads, hour, fallback=main)
            true_o, true_g = world._offers[who[o.id]], world._groups[who[g.id]]
            set_out = hour + 0.3                                                # the simulator's handling time
            spot_o, spot_g = world._spot(true_o["id"], true_o["place"]), world._spot(true_g["id"], true_g["place"])
            end, _, why = world._drive(true_o["place"], true_g["place"], spot_o, spot_g, set_out, true_o)
            if ours.notes and ours.notes[0] in ("it would be too late", "the giver only goes if the road is open"):
                continue
            c["pairs"] += 1
            level = "no" if not ours.ok else "yes" if not any(w in " ".join(ours.notes) for w in ("foot", "chains", "road news")) else "yes, risky"
            c[f"we said {level}: gets through" if not why else f"we said {level}: does not"] += 1
            if ours.ok and not why:
                took = end - hour
                c["time within our range"] += ours.low <= took <= ours.high
                c["sooner than our range"] += took < ours.low
                c["later than our range"] += took > ours.high
    return c


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with ProcessPoolExecutor() as pool:
        total = sum(pool.map(judge, incidents("practice")), Counter())
    print(*(f"  {k:36}{v}" for k, v in sorted(total.items())), sep="\n")
