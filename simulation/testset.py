"""The fixed test set: the same incidents for every version of every engine.

  demo       5 incidents to show people
  practice   100 to build and tune on: 80 at their story's size, 20 as real strandings
  final      50 to run once, at the end. Never tune on these, or the result means nothing
  extreme    6 to find where an engine breaks: 2,600 people, unreadable messages, twice the trouble

Run: python testset.py practice        scores the simple first-come engine
     python testset.py check           are these still the incidents we froze?
     python testset.py freeze          choose and store them again. Old scores can then no longer be compared
Own engine: from testset import play; play("practice", my_engine)     my_engine(world) makes its decisions and returns nothing"""
import hashlib
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

from check_taxonomy import load
from consequences import World, first_come
from messages import Writer
from timeline import Incident, can_be_sized

FILE = Path(__file__).with_name("testset.json")
DEMO = ["three_buses_one_minute", "hotels_full", "one_pot_three_lists", "smoke_in_tunnel", "pass_blizzard_families"]
ENGINE_ITEMS = ("blankets", "meals", "water", "heated_shelter")
_made = {}


def choose(t):
    """Practice and final never share a scene at story size. Both cover as many kinds of incident as they can."""
    rng, rows = random.Random("test set 1"), [{"set": "demo", "scene": s, "seed": 3} for s in DEMO]
    scenes, by_kind = rng.sample(sorted(t["scene"]), len(t["scene"])), {}
    for s in scenes:
        by_kind.setdefault(t["scene"][s]["incident"], []).append(s)
    final = [names[-1] for names in by_kind.values() if len(names) > 1]
    final += [s for s in scenes if s not in final][:40 - len(final)]
    practice = [names[0] for names in by_kind.values()]
    practice += [s for s in scenes if s not in final and s not in practice][:80 - len(practice)]
    rows += [{"set": "practice", "scene": s, "seed": 100 + n % 5} for n, s in enumerate(practice)]
    rows += [{"set": "final", "scene": s, "seed": 200 + n % 5} for n, s in enumerate(final)]
    roads = [s for s in scenes if can_be_sized(t, s)]
    for name, seed, sizes in (("practice", 110, ["small"] * 10 + ["typical"] * 7 + ["large"] * 3),
                              ("final", 210, ["small"] * 5 + ["typical"] * 4 + ["large"])):
        rows += [{"set": name, "scene": roads[n % len(roads)], "seed": seed, "size": size} for n, size in enumerate(sizes)]
    double = {k: 2 for k, v in t["trouble"].items() if "rate" in v}
    rows += [{"set": "extreme", "scene": s, "seed": 300, **more} for s, more in (
        (roads[0], {"size": "extreme"}), (roads[1], {"size": "extreme"}), (roads[2], {"size": "typical", "level": "awful"}),
        (practice[0], {"level": "awful"}), (roads[3], {"size": "typical", "scale": double}), (practice[1], {"scale": double}))]
    return rows


def make(row):
    if not _made:                       # once per process: reading the word lists is slow
        _made["t"] = load()
        _made["w"] = Writer(_made["t"])
    return Incident(_made["t"], _made["w"], row["scene"], row["seed"], row.get("level", "messy"), row.get("scale"), row.get("size"))


def fingerprint(row):
    """Changes if anything about the incident changes. Rounded, so another computer gets the same."""
    def plain(v):
        if isinstance(v, float):
            return round(v, 3)
        if isinstance(v, dict):
            return {str(k): plain(x) for k, x in v.items()}
        return [plain(x) for x in v] if isinstance(v, (list, tuple)) else v
    x = make(row)
    text = json.dumps(plain([x.groups, x.offers, x.legs, x.outages, x.temps, x.feed, x.key]), sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def score(job):
    row, engine = job
    world = World(make(row))
    engine(world)
    return world.score()


def play(name, engine=first_come, show=True):
    """Every incident counts the same, so a few huge ones do not decide the result."""
    rows = [r for r in json.loads(FILE.read_text(encoding="utf-8")) if r["set"] == name]
    with ProcessPoolExecutor() as pool:
        if list(pool.map(fingerprint, rows)) != [r["print"] for r in rows]:
            raise SystemExit("These are no longer the incidents we froze, so scores cannot be compared. See: testset.py check")
        scores = list(pool.map(score, [(r, engine) for r in rows]))
    out = {"incidents": len(scores)}
    for item in ENGINE_ITEMS:
        n = [s["items"][item] for s in scores if item in s["items"]]
        could = [x["met"] / (x["met"] + x["missed"]) for x in n if x["met"] + x["missed"]]
        out[item] = {"of_what_was_possible": round(sum(could) / len(could), 3) if could else None,
                     "of_all_need": round(sum(x["met"] / x["need"] for x in n) / len(n), 3) if n else None, "incidents": len(could)}
    cold = [1 - s["cold_person_hours"] / s["cold_if_nothing_sent"] for s in scores if s["cold_if_nothing_sent"]]
    out["cold_time_avoided"] = round(sum(cold) / len(cold), 3) if cold else None
    for k in ("emergencies", "emergencies_missed", "emergency_wait_h", "false_alarms", "emergencies_in_normal_queue",
              "groups_left_out", "families_split", "sheltered_people_in_fumes"):
        out[k] = round(sum(s[k] for s in scores), 2)
    out["wasted"] = sum(sum(s["wasted"].values()) for s in scores)
    if show:
        print(f"{name}, engine: {engine.__name__}", *(f"  {k:28}{v}" for k, v in out.items()), sep="\n")
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    what = (sys.argv[1:] or [""])[0]
    if what == "freeze":
        rows = choose(load())
        with ProcessPoolExecutor() as pool:
            prints = list(pool.map(fingerprint, rows))
        lines = [json.dumps(r | {"print": p}) for r, p in zip(rows, prints)]
        FILE.write_text("[\n" + ",\n".join(lines) + "\n]\n", encoding="utf-8", newline="\n")
        print(len(rows), "incidents frozen")
    elif what == "check":
        rows = json.loads(FILE.read_text(encoding="utf-8"))
        with ProcessPoolExecutor() as pool:
            changed = [r for r, p in zip(rows, pool.map(fingerprint, rows)) if p != r["print"]]
        print(f"{len(rows)} incidents, {len(changed)} changed", *(f"  {r['set']} {r['scene']} {r['seed']}" for r in changed), sep="\n")
        sys.exit(bool(changed))
    elif what in ("demo", "practice", "final", "extreme"):
        play(what)
    else:
        sys.exit(__doc__)
