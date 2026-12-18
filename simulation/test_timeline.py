"""Run: python test_timeline.py [seeds per scene] [sizes]. With "sizes", tests real stranding sizes instead. Rules every simulated incident must obey."""
import json
import sys
from collections import Counter
from statistics import median

from check_taxonomy import load
from messages import Writer
from timeline import HOURS, NOT_SIMULATED, SIZES, VEHICLE, Incident, can_be_sized, leg_of, site_of


def problems(x, t):
    groups, offers = {g["id"]: g for g in x.groups}, {o["id"]: o for o in x.offers}
    for g in x.groups:
        times, kind, start = [s[0] for s in g["steps"]], t["place"][g["place"]]["kind"], g["steps"][0]
        yield "group steps out of order", times != sorted(times)
        yield "group ends before it starts", g["to"] <= g["from"]
        yield "empty group", any(s[1] < 1 for s in g["steps"])
        yield "ran out of fuel twice", sum(s[4] == "fuel ran out" for s in g["steps"]) > 1
        yield "more vulnerable kinds than people", any(len(s[3]) > s[1] for s in g["steps"])
        yield "situation impossible there", any(kind not in t["situation"][s[2]]["on"] for s in g["steps"])
        yield "stuck in a vehicle on an open road", not g["parent"] and start[2] in VEHICLE and kind in ("road", "pass", "tunnel") \
            and g["to"] > g["from"] + 2.6 and x.road(leg_of(g["place"]), start[0]) in ("open", "slow")
        yield "need below one", any(n < 1 for _, _, n in x.needs(g))
        first = next((e["hour"] for e in x.feed if x.key[e["id"]].get("group") == g["id"]), HOURS)
        yield "rescued before anyone knew", (g["left"] or "").startswith("taken") and g["to"] < first
        yield "ambulance before anyone knew", any(s[4].startswith("ambulance") and s[0] < first for s in g["steps"])
        yield "wet clothes indoors", "wet_clothes" in start[3] and not g["ours"] \
            and t["situation"][start[2]]["exposure"] != "outdoors" and g["scene"] == x.scene and g["from"] > 0
        yield "silent group wrote", g["silent"] and first < HOURS
    ids = [c for o in x.offers for c in o["copies"]]
    yield "two offers share an id", len(ids) != len(set(ids))
    for o in x.offers:
        yield "offer below zero", o["real"] < 1 or o["says"] < 1 or o.get("cut", (0, 0))[1] < 0
        yield "offer ends before it starts", o["until"] <= o["from"]
        yield "offer cancelled before it was made", o["cancelled"] and o["cancelled"] < o["from"]
    for e in x.feed:
        key = x.key[e["id"]]
        g = groups.get(key.get("group"))
        yield "truth leaked into the feed", any(f'"{i}"' in json.dumps(e) for i in [*groups, *offers])
        yield "outside the run", not 0 <= e["hour"] <= HOURS
        if e["type"] == "message" and g:
            yield "message before the group exists", e["hour"] < g["from"] - 0.01
            yield "message during a signal outage", not {"old", "same"} & set(key["why"].split()) \
                and any(s == site_of(g["place"]) and a + 0.01 <= e["hour"] < b - 0.01 for s, a, b in x.outages)
            yield "written after the group left", key.get("written", 0) > g["to"] + 0.01
        if e["type"] in ("offer_cancelled", "offer_changed"):
            yield "offer changed before it was made", e["hour"] < offers[key["offer"]]["from"] - 0.01
    weather = [c for c, _ in x.temps[site_of(x.place)]]
    yield "heavy snow on a warm day", x.s["incident"] in ("heavy_snow", "blizzard") and sum(weather) / len(weather) > 2.5
    for e in x.feed:
        yield "wrong giver asks for money", e.get("condition") == "asks to be paid" and e["kind"] in (
            "army_camp", "gurdwara", "mosque_committee", "health_centre", "local_ngo", "police_sdrf", "volunteer_group")
    yield "no message at all", not any(e["type"] == "message" for e in x.feed)


def run(seeds):
    t = load()
    writer, bad, example, runs, missed = Writer(t), Counter(), {}, [], Counter()
    for scene in t["scene"]:
        for seed in range(seeds):
            x = Incident(t, writer, scene, seed)
            for name, wrong in problems(x, t):
                if wrong:
                    bad[name] += 1
                    example.setdefault(name, f"{scene} {seed}")
            for trouble in x.missed - set(NOT_SIMULATED):
                missed[trouble] += 1
                example.setdefault(f"({trouble} not shown)", f"{scene} {seed}")
            runs.append(x)
        again, first = Incident(t, writer, scene, 0), runs[-seeds]
        if (again.feed, again.key, again.groups, again.offers) != (first.feed, first.key, first.groups, first.offers):
            bad["not repeatable"] += 1
    return bad, example, runs, missed


def run_sizes(seeds):
    """Road scenes at real stranding sizes."""
    t = load()
    writer, bad = Writer(t), Counter()
    scenes = [n for n in t["scene"] if can_be_sized(t, n)]
    print(f"{len(scenes)} road scenes")
    for size, (people, _) in SIZES.items():
        rows = []
        for scene in scenes:
            for seed in range(1 if size == "extreme" else seeds):
                x = Incident(t, writer, scene, seed, size=size)
                bad.update(name for name, wrong in problems(x, t) if wrong)
                start = [g for g in x.groups if not g["parent"]]
                total = sum(g["steps"][0][1] for g in start)
                if total < people * 0.95:
                    bad[f"{size} too small"] += 1
                supply = x.supply()
                rows.append((total, len(start), sum(g["silent"] for g in start) / len(start),
                             sum(e["type"] == "message" for e in x.feed), len(x.offers),
                             *(supply[i][0] / supply[i][1] if i in supply else 0 for i in ("blankets", "meals", "heated_shelter"))))
        m = [median(c) for c in zip(*rows)]
        print(f"{size}: {m[0]:.0f} people, {m[1]:.0f} groups, {m[2]:.0%} silent, {m[3]:.0f} messages, {m[4]:.0f} offers; "
              f"supply/need: blankets {m[5]:.0%}, meals {m[6]:.0%}, shelter {m[7]:.0%}")
    print("problems:", dict(bad) or "none")
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "sizes" in sys.argv:
        sys.exit(bool(run_sizes(int(sys.argv[1]))))
    bad, example, runs, missed = run(int((sys.argv[1:] or [4])[0]))
    print(f"{len(runs)} incidents, problems:", dict(bad) or "none")
    print("a scene's own trouble did not show:", dict(missed) or "none")
    for name, where in example.items():
        print(f"  {name}: e.g. {where}")
    for name, count in {"groups": lambda x: len(x.groups), "people": lambda x: sum(g["steps"][0][1] for g in x.groups if not g["parent"]),
                        "messages": lambda x: sum(e["type"] == "message" for e in x.feed), "offers": lambda x: len(x.offers)}.items():
        v = sorted(map(count, runs))
        print(f"{name}: middle half {v[len(v) // 4]} to {v[3 * len(v) // 4]}, typical {median(v):.0f}, most {v[-1]}")
    for item in ("blankets", "meals", "water", "heated_shelter"):
        r = sorted(a / b for x in runs if item in x.supply() for a, b in [x.supply()[item]])
        print(f"{item}: typical supply is {median(r):.0%} of need; short in {sum(v < 1 for v in r) / len(r):.0%} of incidents, "
              f"none at all in {sum(v == 0 for v in r) / len(r):.0%}")
    sys.exit(bool(bad or missed))
