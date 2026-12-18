"""Run: python test_consequences.py [seeds per scene]. Rules the consequences must obey, whatever an engine does.
Stock and road rules are worked out again here from the Incident, not with World's own helpers."""
import copy
import json
import random
import re
import sys
from collections import Counter, defaultdict

from check_taxonomy import load
from consequences import World, first_come
from messages import Writer
from timeline import CLEARED, HOURS, KM, LEGS, Incident, leg_of

NO_QUEUE = float("inf")
PUBLIC = {"id", "hour", "at", "type", "receipt", "offer", "request", "reason", "quantity", "free", "from", "texts"}
ENGINE = ("blankets", "meals", "water", "heated_shelter")


def grab_all(world):
    """The worst engine: every hour, every listing (copies too) in full, to whichever message comes next. Also yields
    anything wrong with what it was shown."""
    wrong, before = Counter(), []
    for h in range(HOURS):
        feed = world.feed_until(h)
        wrong["news from the future"] += any(e["hour"] > h for e in feed)
        wrong["the past was rewritten"] += any(e not in feed for e in before)
        before = feed
        wrong["shelter over capacity"] += crowded(world, h)
        messages = [e["id"] for e in feed if e["type"] == "message"]
        listings = {e["offer"]: e["quantity"] for e in feed if e["type"] == "offer"}
        for n, (offer, quantity) in enumerate(listings.items() if messages else ()):
            receipt = world.send(h, offer, messages[(n + h) % len(messages)], quantity)
            wrong["hidden fact in a receipt"] += leaks(receipt)
        for j in world._jobs[h::7]:                     # change its mind about some, finished or not
            world.cancel(h, j["receipt"])
        for e in messages[h::5]:
            world.pass_to_112(h, e)
    for wrong_one in ((1, [*listings, "offer-0"][0], [*messages, "e000"][0]), (HOURS - 1, "offer-0", "e000")):
        try:
            world.send(*wrong_one, 1)                   # the first is fine except that hour 1 is over
            wrong["accepted an impossible decision"] += 1
        except ValueError:
            pass
    return wrong


def leaks(shown):
    return bool(set(shown) - PUBLIC) or bool(re.search(r"\b[GS]\d+\b", json.dumps(shown)))


def crowded(world, h):
    inside = Counter()
    for s in world._stays:
        inside[s["offer"]] += s["people"] if s["from"] <= h < s["to"] else 0
    return any(inside[o["id"]] + world._walk_ins[o["id"]] > o["real"] for o in world._x.offers if o["item"] == "heated_shelter")


def problems(x, world):
    """Check every finished decision against the hidden truth."""
    offers, groups = {o["id"]: o for o in x.offers}, {g["id"]: g for g in x.groups}
    out, late_out, arrived = Counter(), Counter(), Counter()
    for j in world._jobs:
        o, g, done = offers[j["stock"]], groups.get(j["group"]), j["result"] in ("delivered", "sheltered")
        shelter = o["item"] == "heated_shelter"
        if not shelter:
            kept = j["loaded"] - j["back"] - j["returned"]
            out[o["id"]] += kept
            # a load that was already out at the cut and came back may go out again
            late_out[o["id"]] += kept if j["approved"] >= o.get("cut", (0,))[0] else -j["back"] - j["returned"]
            if done or j["result"] in ("nobody was there", "left at the wrong place", "spoiled on the way"):
                yield "goods appear or vanish", j["loaded"] != j["useful"] + j["wasted"]
        taken = j["loaded"] > 0
        yield "taken from an offer that was over", taken and (j["approved"] >= o["until"] or (o["cancelled"] or 99) <= j["approved"])
        yield "approved before it was asked", j["approved"] < j["hour"]
        yield "help reached nobody real", done and not g
        if not done or not g:
            continue
        yield "arrived when the group was not there", not g["from"] <= j["end"] < g["to"]
        yield "moved people who refuse", shelter and g["stays"]
        yield "split a group that refuses", any(s["left_outside"] for s in world._stays if s["group"] == g["id"]) \
            and x.t["people"][g["people"]]["who"] == "family" and x.rng("after", "split", g["id"]).random() > 0.5
        a, b = sorted(min(KM[p], KM[LEGS[leg_of(p)][1]]) for p in (o["place"], g["place"]))
        block = [world._block[i] for i in range(len(LEGS))]
        sides = sorted((world._spot(o["id"], o["place"]), world._spot(g["id"], g["place"])))
        spots = {"avalanche road", "second avalanche", "landslide", "tunnel shut", "tunnel smoke"}
        i = leg_of(g["place"])
        yield "crossed an avalanche in one place", o["place"] == g["place"] and sides[0] < block[i] < sides[1] and any(
            s == "closed" and why in spots and begin <= j["approved"] and j["end"] < stop
            for (begin, s, why), (stop, *_) in zip(x.legs[i], x.legs[i][1:] + [(HOURS * 9, "", "")]))
        legs, hours = {i: (start, end) for i, start, end in j["legs"]}, 0
        for i, (low, high) in enumerate(LEGS):
            km = min(b, KM[high]) - max(a, KM[low])
            if o["place"] == g["place"] or km <= 0.02:
                continue
            hours += km / 60                                # nobody drives faster than 60 km/h up there
            start, end = legs.get(i, (0, HOURS))
            states = x.legs[i] + [(HOURS * 9, "", "")]
            for n, ((begin, s, why), (stop, *_)) in enumerate(zip(states, states[1:])):
                why = states[n - 1][2] if why == CLEARED else why       # cleared but not opened: same rule as before
                if s == "closed" and begin < end and start < stop:
                    if why in spots:
                        yield "crossed an avalanche or a shut tunnel", sides[0] < block[i] < sides[1]
                    else:
                        yield "went over a closed road", why in ("blizzard", "avalanche warning") or km > 5 or end - start < km / 2 - 0.02     # 0.02: sides are 10 m apart
        yield "arrived too fast", j["end"] - j["approved"] < hours
    for id, o in offers.items():
        yield "more taken than was really there", out[id] > o["real"]
        yield "more taken than was left after the cut", late_out[id] > o.get("cut", (0, o["real"]))[1]
    listed = {(e["offer"], x.key[e["id"]]["offer"]) for e in x.feed if e["type"] == "offer"}
    stock_of, twice = dict(listed), Counter(public for public, _ in listed)     # two offers can draw the same public id
    for e in world._events:                                 # the same again from public results alone, copies added up
        if e["type"] == "delivered" and twice[e["offer"]] == 1 and x.t["item"][offers[stock_of[e["offer"]]]["item"]]["kind"] != "kept":
            arrived[stock_of[e["offer"]]] += e["quantity"]
    yield "duplicates delivered more than was there", any(n > offers[id]["real"] for id, n in arrived.items())
    for j in world._jobs:
        yield "a cancelled decision still did something", j["result"] == "cancelled" and (j["useful"] or j["wasted"] or j["returned"])
        yield "goods of a cancelled trip never came back", j["result"] == "cancelled" and j["loaded"] != j["back"] \
            and 2 * j["end"] - j["approved"] <= HOURS
    for s in world._stays:
        yield "sent into a closed shelter", s["from"] > min(world._shut.get(s["offer"], 99), offers[s["offer"]]["until"])
    yield "negative stock", any(n < 0 for n in world._stock.values())
    for e in world._events:
        yield "hidden fact in a public result", leaks(e)


def score_problems(s):
    for n in s["items"].values():
        yield "need does not add up", n["need"] != sum(v for k, v in n.items() if k != "need")
        yield "negative number in the score", min(n.values()) < 0
    yield "help made people colder", s["cold_person_hours"] > s["cold_if_nothing_sent"] + 0.01


def replay(x, decisions):
    """Same decisions again, no coordinator queue: a queue rightly delays everything behind an extra decision."""
    world = World(x, NO_QUEUE)
    for d in decisions:
        world.send(*d)
    world.feed_until(HOURS)
    return world


def extra_changes(x, world, rng):
    """Add one decision. Nothing about other stock and other groups may change."""
    decisions = [(j["hour"], j["offer"], j["request"], j["quantity"]) for j in world._jobs]
    at = rng.uniform(1, 12)
    feed = [e for e in x.feed if e["hour"] <= at]
    offers, messages = ([e for e in feed if e["type"] == k] for k in ("offer", "message"))
    first = replay(x, decisions)
    yield "not repeatable", (first._jobs, first._events) != (lambda w: (w._jobs, w._events))(replay(x, decisions))
    if not offers or not messages:
        return
    new = (at, rng.choice(offers)["offer"], rng.choice(messages)["id"], rng.randint(1, 30))
    second = replay(x, sorted([*decisions, new], key=lambda d: d[0]))
    job = next(j for j in second._jobs if j["hour"] == at)
    same = [[j for j in w._jobs if j["stock"] != job["stock"] and (j["group"] != job["group"] or not j["group"]) and j is not job]
            for w in (first, second)]
    yield "an extra decision changed something unrelated", same[0] != same[1]


def everything(x):
    return {k: v for k, v in vars(x).items() if k not in ("t", "writer")}


def run(seeds):
    t = load()
    writer, bad, example, scores = Writer(t), Counter(), {}, []
    for scene in t["scene"]:
        for seed in range(seeds):
            x = Incident(t, writer, scene, seed)
            before, found = copy.deepcopy(everything(x)), []
            smoky = copy.copy(x)
            smoky.scale = {"unsafe_heat": 99}               # fumes are rare, so give one engine fumes in every shelter
            simple, greedy, slow = first_come(World(x)), World(smoky, NO_QUEUE), World(x, 6)
            for world in (greedy, slow):
                found += grab_all(world).items()
            scores.append(simple.score())
            found += score_problems(scores[-1])
            urgent = {x.key[e["id"]]["group"] or e["id"] for e in x.feed if x.key[e["id"]].get("go_to_112") and e["hour"] <= HOURS - 0.5}
            found += [("an emergency that was passed on counts as missed", scores[-1]["emergencies_missed"] > scores[-1]["emergencies"] - len(urgent)),
                      ("a true emergency counts as a false alarm", scores[-1]["false_alarms"] > 0),
                      ("ignoring every emergency costs nothing", urgent and World(x).score()["emergencies_missed"] < len(urgent))]
            found += score_problems(greedy.score())
            slow.feed_until(HOURS)
            for world in (simple, greedy, slow):
                found += problems(x, world)
            waits = sorted(j["approved"] for j in slow._jobs)
            found.append(("more approvals than the coordinator can do", any(b - a < 1 / 6 - 1e-6 for a, b in zip(waits, waits[1:]))))
            planned = {(o["id"], h) for h, _, what, (o, *_) in World(smoky)._todo if what.__name__ in ("_fumes", "_empty")}
            found.append(("the hour of the fumes depends on the engine", any(set(w._shut.items()) - planned for w in (simple, greedy))))
            found += extra_changes(x, simple, random.Random(f"{scene} {seed}"))
            found.append(("the incident was changed", before != everything(x)))
            for name, wrong in found:
                if wrong:
                    bad[name] += 1
                    example.setdefault(name, f"{scene} {seed}")
    return bad, example, scores


def report(scores):
    """What the simple first-come engine scores, added up over all runs."""
    items = defaultdict(Counter)
    for s in scores:
        for item in ENGINE:
            items[item].update(s["items"].get(item, {}))
    for item, n in items.items():
        print(f"  {item:15}" + ", ".join(f"{k} {v}" + (f" ({v / n['need']:.0%})" if k != "need" else "") for k, v in n.items()))
    for k in [k for k in scores[0] if k not in ("items", "wasted")]:
        print(f"  {k:28}{sum(s[k] for s in scores):.0f}")
    print("  wasted", dict(sum((Counter(s["wasted"]) for s in scores), Counter())))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    bad, example, scores = run(int((sys.argv[1:] or [2])[0]))
    print(f"{len(scores)} incidents, 3 engines each, problems:", dict(bad) or "none")
    for name, where in example.items():
        print(f"  {name}: e.g. {where}")
    print("first come, first served:")
    report(scores)
    sys.exit(bool(bad))
