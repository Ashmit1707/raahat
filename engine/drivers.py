"""Pretend volunteer drivers using our phone app, to exercise the travel times in reach.py. Seeded rules only, no AI.

Every rate below is our guess and the roads are the simulator's. So a good result shows only that the mechanism works.
It says nothing about how accurate the times would be on the real road.

  events  = all the engine may see: what the phones sent. `hour` is when it happened, `heard` is when the server got it
  truth   = what really happened on each trip, for scoring only

The way is true to the simulator: World._drive decides what each stretch costs and where a trip fails. We add three things:
the slowdown of a stretch drifts during the night, drivers differ, and some stop for a while.
True driving time = from really setting out to really reaching the place, stops included. Looking for the group at the end
is not counted, it only delays the tap on "arrived".
Two things flatter the engine: its normal times are the simulator's own, and its snow limits (rules.SNOW) are the true limits.

Run: python drivers.py SCENE [seed]     one night, readable
     python drivers.py bench            predicted against true times, practice incidents only"""
import math
import random
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from statistics import median

import rules as R
from bench import incidents, testset
from reach import Roads, spans

from consequences import ASSUMED, World
from timeline import HOURS

TRIPS_PER_HOUR = 2              # guess: trips setting out on the whole road, while there is something to bring to someone
DRIFT = (0.1, 0.5)              # guess: how far a stretch's slowdown swings during the night. 0.5: from / 1.65 to x 1.65
DRIFT_PERIOD_H = (5, 14)        # guess: hours for one swing
PACE = 0.2                      # guess: spread between drivers. 0.2: two in three are within about 20 % of the average
FASTEST_OPEN = 0.9              # guess: a quick driver on an open road needs this share of the normal time. Roads assumes 1
STOP, STOP_H = 0.15, (0.2, 1)   # guess: share who stop for tea, prayer, a phone call, and for how long
NO_ESTIMATE = 0.3               # guess: driver does not say how long it will take
OPTIMISM = (0.8, 0.3)           # guess: typical estimate / what the road is like right now, and its spread
LEFT_LATE, LEFT_NEVER = 0.2, 0.1            # guess: share who tap "left" late, or never
ARRIVED_LATE, ARRIVED_NEVER = 0.25, 0.15    # guess: the same for "arrived" and "could not get there"
LEFT_LATE_H, ARRIVED_LATE_H = (0.1, 0.7), (0.2, 2)      # guess: how late
NO_LOCATION = 0.3               # guess: declines to share the position
PING_EVERY_H = 1 / 6            # guess: how often the app sends the position
PING_AFTER_H = 0.5              # guess: a phone nobody told "arrived" goes on this long
GPS_KM = 0.03                   # guess: usual error
WILD, WILD_KM = 0.03, (1, 12)   # guess: share of positions that are nonsense (phone mast instead of GPS), and how far off
NO_SIGNAL, NO_SIGNAL_H = 0.3, (0.2, 1.5)    # guess: share of trips with a dead spot, on top of the simulator's outages
SENT_TWICE = 0.05               # guess: the phone did not get our answer and sends it again

UNDER_WAY_H = 0.5               # the bench looks at trips under way this long after they really left


# ------------------------------------------------------------ what really happens
def conditions(x, world):
    """slow(i, hour, pace) = how many times longer than normal stretch i really takes."""
    swings = []
    for i in range(len(R.STRETCHES)):
        rng = x.rng("drivers", "drift", i)
        swings.append((rng.uniform(*DRIFT), rng.uniform(*DRIFT_PERIOD_H), rng.uniform(0, 2 * math.pi)))
    base, limits = list(world._slow), [(r["slow"][0], r["slow"][2]) for r in world._roads]

    def slow(i, hour, pace):
        if x.road(i, hour) == "open":
            return max(FASTEST_OPEN, pace)
        size, period, phase = swings[i]
        return min(limits[i][1], max(limits[i][0], base[i] * math.exp(size * math.sin(2 * math.pi * hour / period + phase)) * pace))
    return slow


def travel(world, normal, slow, o, g, left, pace, stop):
    """([(hour, km)] along the way, why it failed or None). One stretch at a time, so each is as slow as when it is entered.
    stop: None or (which share of the stretches, how far into it, hours)."""
    y, z = world._spot(o["id"], o["place"]), world._spot(g["id"], g["place"])
    way, parts, h = [(left, y)], spans(y, z), left
    for n, (i, _) in enumerate(parts):
        low, high = (R.KM[p] for p in R.STRETCHES[i])
        a, b = (min(high, max(low, k)) for k in (y, z))
        world._slow = [1] * len(normal)                         # our own slowdown is in the minutes instead
        world._roads = [r | {"minutes": r["minutes"] * slow(i, h, pace)} for r in normal]
        end, used, why = world._drive(o["place"], g["place"], a, b, h, o)
        if why:
            return way + [(end, way[-1][1])] * (end > h), why   # where exactly it got stuck does not matter here
        end = used[-1][2]                                       # without the search for the group
        if stop and n == int(stop[0] * len(parts)):             # closures during the stop count from the next stretch on
            at = h + stop[1] * (end - h), a + stop[1] * (b - a)
            way += [at, (at[0] + stop[2], at[1])]
            end += stop[2]
        way.append((end, b))
        h = end
    return way, None


def where(way, hour):
    """Kilometre on the road at that hour."""
    for (h1, k1), (h2, k2) in zip(way, way[1:]):
        if hour < h2:
            return k1 + (k2 - k1) * max(0, hour - h1) / (h2 - h1)
    return way[-1][1]


def position(km):
    """The opposite of reach.km_of."""
    points = sorted((R.KM[p], at) for p, at in R.AT.items())
    (k1, a), (k2, b) = next(p for p in zip(points, points[1:]) if km <= p[1][0])
    return tuple(u + (v - u) * (km - k1) / (k2 - k1) for u, v in zip(a, b))


# ------------------------------------------------------------ what the phones tell us
def phone(x, id, o, g, way, why, right_now, rng):
    """The events of one trip, unsorted and without ids."""
    left, end, out = way[0][0], way[-1][0], []
    dead = rng.uniform(left, end) if rng.random() < NO_SIGNAL else math.inf
    back = dead + rng.uniform(*NO_SIGNAL_H)

    def send(kind, hour, **more):
        near = min(R.KM, key=lambda p: abs(R.KM[p] - where(way, hour)))
        heard = max(hour, x.arrives(near, hour), back + rng.uniform(0, 0.05) if dead <= hour < back else 0)
        out.append({"type": kind, "hour": round(hour, 3), "heard": round(heard, 3), "trip": id, **more})

    def tap(hour, late, never, hours):
        u = rng.random()
        return None if u < never else hour + rng.uniform(*hours) if u < never + late else hour

    says = None if rng.random() < NO_ESTIMATE else max(0.25, round(4 * right_now * rng.lognormvariate(math.log(OPTIMISM[0]), OPTIMISM[1])) / 4)
    began = tap(left, LEFT_LATE, LEFT_NEVER, LEFT_LATE_H)
    if began is not None and began >= end > left:               # there already: no use in tapping "left" now
        began = None
    if began is not None:
        send("trip_left", began, **{"from": o["place"], "to": g["place"], "driver_h": says})
    search = ASSUMED["search_h"] if not why and "wild" in (x.kind(o["place"]), x.kind(g["place"])) else 0
    over = tap(max(end, began or 0) + search, ARRIVED_LATE, ARRIVED_NEVER, ARRIVED_LATE_H)
    if over is not None:
        send("trip_failed", over, reason=why) if why else send("trip_arrived", over)
    if began is not None and rng.random() >= NO_LOCATION:       # the app shares the position from "left" to the end
        h, last = began + PING_EVERY_H, end + PING_AFTER_H if over is None else over
        while h < last:
            lat, lon = position(where(way, h))
            off, turn = (rng.uniform(*WILD_KM) if rng.random() < WILD else abs(rng.gauss(0, GPS_KM))), rng.uniform(0, 2 * math.pi)
            send("trip_seen", h, lat=round(lat + off * math.sin(turn) / 111.2, 5),
                 lon=round(lon + off * math.cos(turn) / 111.2 / math.cos(math.radians(lat)), 5))
            h += PING_EVERY_H
    return out


def news(x):
    """Road news as Records.roads keeps it. The public feed only."""
    out = {}
    for e in x.feed:
        if e["type"] == "road":
            out.setdefault(e["road"], []).append((e["hour"], e["says"]))
    return out


def night(x):
    """(events in the order the server hears them, truth per trip). Nobody is sent down a road that is reported closed."""
    world, rng, roads = World(x), x.rng("drivers"), Roads(news(x))
    normal, slow = world._roads, conditions(x, world)
    sent, truth, busy, hour = [], {}, {}, 0
    while (hour := hour + rng.expovariate(TRIPS_PER_HOUR)) < HOURS:
        light = R.DAYLIGHT[0] <= x.hour(hour) < R.DAYLIGHT[1]
        dark_ok = {e["offer"] for e in x.feed if e["type"] == "offer" and (light or e.get("condition") != "only in daylight")}
        offers = [o for o in x.offers if o["item"] != "heated_shelter" and o["from"] <= hour < min(o["until"], o["cancelled"] or 99)
                  and busy.get(o["id"], 0) <= hour and o["copies"][0] in dark_ok]
        pairs = [(o, g) for o in offers for g in x.groups if max(g["from"], g["speaks"]) <= hour < g["to"]
                 and spans(R.KM[o["place"]], R.KM[g["place"]]) and roads.drive(R.KM[o["place"]], R.KM[g["place"]], hour)[0] is not None]
        if not pairs:
            continue
        o, g = rng.choice(pairs)
        id, own = f"T{len(truth) + 1}", x.rng("drivers", "trip", len(truth))
        pace = x.rng("drivers", "pace", o["id"]).lognormvariate(0, PACE)
        stop = (own.random(), own.random(), own.uniform(*STOP_H)) if own.random() < STOP else None
        way, why = travel(world, normal, slow, o, g, hour, pace, stop)
        if len(way) < 2 and not why:                            # the meadow: same spot on the road
            continue
        now = sum(normal[i]["minutes"] / 60 * km / Roads._length(i) * slow(i, hour, pace) for i, km in spans(R.KM[o["place"]], R.KM[g["place"]]))
        sent += phone(x, id, o, g, way, why, now, own)
        busy[o["id"]] = 2 * way[-1][0] - hour                   # and home again
        truth[id] = {"from": o["place"], "to": g["place"], "left": hour, "end": way[-1][0], "why": why, "way": way,
                     "stop_h": stop[2] if stop else 0}
    again = [e | {"heard": round(e["heard"] + rng.uniform(0.01, 0.5), 3)} for e in sent if rng.random() < SENT_TWICE]
    ids = {(e["trip"], e["type"], e["hour"]): f"d{n:03d}" for n, e in enumerate(sorted(sent, key=lambda e: e["heard"]), 1)}
    return sorted(({"id": ids[e["trip"], e["type"], e["hour"]], **e} for e in sent + again), key=lambda e: (e["heard"], e["hour"])), truth


# ------------------------------------------------------------ into the engine
def replay(events, roads):
    """Feed events to Roads in the order the server hears them. Returns what could not be used: Counter of reasons.
    Events that are heard before their trip's "left" wait for it."""
    skipped, done, waiting = Counter(), set(), {}

    def use(e):
        if e["type"] == "trip_seen":
            roads.seen(e["trip"], e["hour"], e["lat"], e["lon"])
        elif e["type"] == "trip_arrived":
            roads.arrived(e["trip"], e["hour"])
        else:
            roads.gave_up(e["trip"], e["hour"])

    for e in sorted(events, key=lambda e: (e["heard"], e["hour"])):
        if e["id"] in done:
            skipped["sent twice"] += 1
            continue
        done.add(e["id"])
        if e["type"] != "trip_left":
            use(e) if e["trip"] in roads.trips else waiting.setdefault(e["trip"], []).append(e)
        elif e["trip"] in roads.trips:
            skipped["left twice"] += 1
        elif e["from"] not in R.KM or e["to"] not in R.KM:
            skipped["left: unknown place"] += 1
        else:
            roads.left(e["trip"], e["hour"], e["from"], e["to"], e.get("driver_h"))
            for late in sorted(waiting.pop(e["trip"], []), key=lambda e: e["hour"]):
                use(late)
    skipped["trip without a usable left"] += sum(map(len, waiting.values()))
    return +skipped


def known(events, reports, hour, without=None, finished=False):
    """Roads as the server knows them at that hour. without: leave this trip out. finished: only trips heard to have arrived."""
    heard = [e for e in events if e["heard"] <= hour and e["trip"] != without]
    over = {e["trip"] for e in heard if e["type"] == "trip_arrived"}
    roads = Roads({name: [r for r in says if r[0] <= hour] for name, says in reports.items()})
    replay([e for e in heard if not finished or e["trip"] in over], roads)
    return roads


# ------------------------------------------------------------ the bench
def judge(row):
    """[(which table, who predicts, low, high, true hours)] for one incident, and counts."""
    x, out, c = testset.make(row), [], Counter(nights=1)
    (events, truth), reports = night(x), news(x)
    c.update(replay(events, Roads(reports)))
    says = {e["trip"]: e["driver_h"] for e in events if e["type"] == "trip_left"}
    for id, t in truth.items():
        c["trips"] += 1
        if t["why"]:
            c["trips that did not get through, not scored"] += 1
            continue
        a, b, left, took = R.KM[t["from"]], R.KM[t["to"]], t["left"], t["end"] - t["left"]
        guess, done, every = (r.drive(a, b, left) for r in (Roads(reports), known(events, reports, left, id, True), known(events, reports, left, id)))
        ours = [("a  coarse guess only", *guess[:2]), ("b  learning, finished trips", *done[:2]), ("b+ and trips under way", *every[:2])]
        tables = ["all trips"] + ["trips with at least 1 finished trip to learn from on every stretch"] * (done[4] > 0)
        out += [(table, *line, took) for table in tables for line in ours]
        if says.get(id):
            theirs = ("c  driver's own estimate", *(says[id] * f for f in R.DRIVER_RANGE))
            out += [("trips where the driver gave an estimate", *line, took) for line in ours + [theirs]]
        now = left + UNDER_WAY_H
        if now < t["end"]:
            c["under way after half an hour"] += 1
            roads = known(events, reports, now)
            mine = roads.trips.get(id)
            if mine and len(mine.points) > 1:
                table = "under way for half an hour, position known: hour of arrival"
                out += [(table, "promise when it left", *mine.expected, t["end"]),
                        (table, "expect, with positions", *roads.expect(id, now)[:2], t["end"])]
    return out, c


def bench():
    tables, counts = {}, Counter()
    with ProcessPoolExecutor() as pool:
        for out, c in pool.map(judge, incidents("practice")):
            counts += c
            for table, who, *numbers in out:
                tables.setdefault(table, {}).setdefault(who, []).append(numbers)
    for table, lines in tables.items():
        print(f"\n{table}\n  {'':30}{'inside':>8}{'later':>8}{'sooner':>8}{'width h':>9}{'trips':>7}")
        for who, n in lines.items():
            inside, later, sooner = (sum(f) / len(n) for f in zip(*((lo <= t <= hi, t > hi, t < lo) for lo, hi, t in n)))
            print(f"  {who:30}{inside:8.1%}{later:8.1%}{sooner:8.1%}{median(hi - lo for lo, hi, _ in n):9.2f}{len(n):7}")
    print("\ncounts", *(f"  {k:60}{v}" for k, v in counts.items()), sep="\n")


def show(scene, seed=3):
    x = testset.make({"scene": scene, "seed": int(seed)})
    events, truth = night(x)
    print("what the server hears")
    for e in events:
        more = " ".join(f"{k}={v}" for k, v in e.items() if k not in ("id", "type", "hour", "heard", "trip"))
        late = f"  (happened {x.clock(e['hour'])})" if e["heard"] - e["hour"] > 0.02 else ""
        print(f"  {x.clock(e['heard'])} {e['id']} {e['trip']:4}{e['type'][5:]:8} {more}{late}")
    print("\nhidden truth")
    for id, t in truth.items():
        print(f"  {id:4}{t['from']} to {t['to']}, left {x.clock(t['left'])}, " + (f"failed {x.clock(t['end'])}: {t['why']}" if t["why"] else
              f"there {x.clock(t['end'])} after {t['end'] - t['left']:.2f} h") + (f", planned a stop of {t['stop_h']:.1f} h" if t["stop_h"] else ""))
    print("\nnot usable:", dict(replay(events, Roads(news(x)))))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    bench() if sys.argv[1] == "bench" else show(*sys.argv[1:3])
