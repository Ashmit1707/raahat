"""What really happens when an engine acts on an incident. Seeded rules only, no AI.

  timeline.py   fixes the world: who needs what, what is on offer, the roads, what would go wrong
  this file     takes the engine's decisions and works out what arrives, what is wasted and who is still cold

The Incident is only read. An engine may use four things: world.feed_until(hour),
world.send(...), world.cancel(...) and world.pass_to_112(...).
Names that start with _ are hidden truth. score() is for us, not for the engine.

Run: python consequences.py SCENE [seed]        plays the simple first-come engine"""
import copy
import heapq
import itertools
import math
import sys
from collections import Counter, defaultdict

from check_taxonomy import load
from messages import Writer, is_emergency
from timeline import CLEARED, HOURS, KM, LEGS, Incident, leg_of

ASSUMED = {
    "approvals_per_hour": {"normal": 30, "busy": 6},    # guess. How often it is busy: coordinator_busy in taxonomy.toml
    "handling_h": 0.3,                  # guess: find a carrier and load, or get a group ready to move
    "search_h": 0.5,                    # guess: extra time if the message named no place, or they are off the road
    "one_way_wait_h": 1.0,              # guess: wait for our direction's turn
    "jam": (5, 3),                      # guess: past a jam or crash people walk, at most 5 km, at 3 km/h
    "deep_snow": (5, 2),                # 2 km/h: villagers carried a patient 8 km in 4 h (press, Sissu 2020). 5 km: guess
    "luck_changes_h": 3,                # guess: carriers, lifts and mix-ups are drawn afresh this often
    "stuck_after": 0.5,                 # guess: a vehicle that gets stuck does so halfway
    "has_chains": {"driver_4x4", "army_camp", "police_sdrf", "road_agency"},    # guess (the rule itself: press, Feb 2023)
    "others_with_chains": 0.3,          # guess
    "unconfirmed_is_false": 0.5,        # guess: the owner never agreed to a listing marked unconfirmed
    "walk_in_share": (0.0, 0.2, 0.6),   # guess: share of a shelter taken by people who come on their own
    "walk_in_share_full": (0.6, 0.8, 1.0),      # guess, for shelter_fills_up scenes. Hotels did run full: event E10
    "walk_in_h": 6, "party": 4,         # guess: they come over 6 hours. 4 a vehicle: median of real events
    "will_split": {"family": 0.1, "school": 0.1, "adults": 0.5, "mixed": 0.8},  # guess. Keeping together: Sphere 2018
    "will_split_others": 0.5,           # guess: for any kind of people not named above
    "fumes_after_h": (1, 8),            # guess. The danger itself: 19 deaths in J&K, winter 2024-25
    "return_h": 2,                      # guess: lent goods are back this long after the group has left
    # only for the simple engine at the end. Water as in timeline.py: 3 litres a day, half of it for a night
    "size_if_not_said": 4, "asks_each": {"meals": 1, "water": 1.5, "blankets": 1, "heated_shelter": 1},     # guess
}
COLD = {"outdoors", "vehicle_no_heat", "unheated_room"}     # the exposures in 14-distribution-v1.md without heating
WARM = {"blankets", "sleeping_bags"}
# Why a road is closed decides who can still move on it
ONE_SPOT = {"avalanche road", "second avalanche", "landslide", "tunnel shut", "tunnel smoke"}   # only crossing it is impossible
CARRYING = ("no_one_to_carry", "late_delivery", "wrong_drop_point", "helper_gets_stuck")   # about one trip, not the goods
DEADLY = {"blizzard", "avalanche warning"}                  # nobody sets out. Any other closure is snow: short walks only


class World:
    def __init__(self, incident, approvals_per_hour=None):
        """approvals_per_hour: None = as this incident has it, float("inf") = no queue at all."""
        x = self._x = incident
        self.now, self._desk = 0, 0                             # the clock only moves forward
        self._key, self._events = dict(x.key), []
        self._todo, self._order = [], itertools.count()         # what is still going to happen
        self._groups, self._offers = {g["id"]: g for g in x.groups}, {o["id"]: o for o in x.offers}
        self._needs = {g["id"]: x.needs(g) for g in x.groups}
        self._stock = {o["id"]: o["real"] for o in x.offers}    # still with the giver, or still free
        self._met, self._wasted, self._came = Counter(), Counter(), defaultdict(Counter)
        self._jobs, self._stays, self._warm = [], [], defaultdict(list)
        self._shut, self._walk_ins, self._fumes_hit = {}, Counter(), 0
        busy = self._strikes("coordinator_busy", "desk", True)
        self._approval_h = 1 / (approvals_per_hour or ASSUMED["approvals_per_hour"]["busy" if busy else "normal"])
        self._roads = [next(r for r in x.t["road"] if tuple(r["between"]) == leg) for leg in LEGS]
        self._slow = [self._rng("slow", i).triangular(r["slow"][0], r["slow"][2], r["slow"][1]) for i, r in enumerate(self._roads)]
        self._block = [self._where(i) for i in range(len(LEGS))]    # km where this stretch would be cut
        self._passed = {}                                       # message -> hour it was handed to 112
        self._listing = {}
        for e in x.feed:
            if e["type"] == "offer":
                self._listing.setdefault(x.key[e["id"]]["offer"], e)
        shelters = [o for o in x.offers if o["item"] == "heated_shelter"]
        for o in x.offers:
            if "cut" in o:
                self._at(o["cut"][0], self._cut, o)
        for o in shelters:
            rng, full = self._rng("walk in", o["id"]), "shelter_fills_up" in x.forced
            low, typical, high = ASSUMED["walk_in_share_full" if full else "walk_in_share"]
            for _ in range(round(o["real"] * rng.triangular(low, high, typical) / ASSUMED["party"])):
                self._at(o["from"] + rng.uniform(0, ASSUMED["walk_in_h"]), self._walk_in, o)
            if self._strikes("unsafe_heat", o["id"], o is max(shelters, key=lambda o: o["real"])):
                soon, late = ASSUMED["fumes_after_h"]
                late = max(soon, min(late, HOURS - o["from"], o["until"] - o["from"]))      # while it is still open
                self._at(o["from"] + self._rng("fumes", o["id"]).uniform(soon, late), self._fumes, o)
            if any(e["type"] == "offer_cancelled" and x.key[e["id"]]["offer"] == o["id"] and e["reason"] == "heating failed"
                   for e in x.feed):
                self._at(o["cancelled"], self._empty, o)

    # ------------------------------------------------------------ what an engine may use
    def feed_until(self, hour):
        """Everything public so far: the incident's own feed plus the results of earlier decisions."""
        self._run(hour)
        return copy.deepcopy(sorted((e for e in self._x.feed + self._events if e["hour"] <= hour), key=lambda e: e["hour"]))

    def send(self, hour, offer, request, quantity):
        """Ask for `quantity` of a listed offer to go to whoever wrote message `request`. For a shelter, the people travel.
        The receipt only says it was asked. What came of it appears in the feed later."""
        if hour < self.now or hour >= HOURS or quantity < 1 or quantity != int(quantity):
            raise ValueError("hour is in the past or after the end, or the quantity is not a whole number above 0")
        self._run(hour)
        listed = [e for e in self._x.feed if e["type"] == "offer" and e["offer"] == offer and e["hour"] <= hour]
        asked = [e for e in self._x.feed + self._events if e["type"] == "message" and e["id"] == request and e["hour"] <= hour]
        if not listed or not asked:
            raise ValueError(f"{offer} or {request} is not in the feed yet")
        name = f"{offer}>{request}@{hour:g}"
        again = sum(j["receipt"].split("#")[0] == name for j in self._jobs)
        receipt = {"receipt": name + (f"#{again + 1}" if again else ""), "hour": hour, "offer": offer, "request": request,
                   "quantity": quantity}
        self._desk = max(hour, self._desk) + self._approval_h       # one queue, first in, first approved
        job = receipt | {"stock": self._key[listed[-1]["id"]]["offer"], "group": self._key[request]["group"],
                         "approved": self._desk, "loaded": 0, "useful": 0, "wasted": 0, "back": 0, "returned": 0, "legs": [],
                         "end": None, "result": "waiting"}
        self._jobs.append(job)
        self._at(self._desk, self._start, job)
        return receipt

    def cancel(self, hour, receipt):
        """Call a decision off. Still waiting for approval: it never happens. On the road: the goods turn round.
        Already over: nothing changes, and the result shows in the feed. The coordinator's time is not given back."""
        job = next((j for j in self._jobs if j["receipt"] == receipt and j["hour"] <= hour), None)
        if hour < self.now or hour >= HOURS or not job:
            raise ValueError("hour is in the past or after the end, or there is no such receipt")
        self._run(hour)
        if job["end"] is None:
            job["end"], job["result"] = self.now, "cancelled"
            if job["loaded"]:
                self._at(2 * self.now - job["approved"], self._restock, job, job["loaded"], "back")
            self._tell("cancelled", job)

    def pass_to_112(self, hour, request):
        """Hand a message to the emergency services at once, without waiting for the coordinator. What they do is already
        part of the incident, so this changes nothing that happens. It only counts in the score."""
        if hour < self.now or hour >= HOURS:
            raise ValueError("hour is in the past or after the end")
        self._run(hour)
        if not any(e["type"] == "message" and e["id"] == request and e["hour"] <= hour for e in self._x.feed + self._events):
            raise ValueError(f"{request} is not in the feed yet")
        self._passed.setdefault(request, hour)

    # ------------------------------------------------------------ machinery
    def _rng(self, *name):
        return self._x.rng("after", *name)          # own streams: nothing here can shift timeline.py's

    def _strikes(self, trouble, who, first=False):
        """Like Incident.hit, but changes nothing."""
        rate = self._x.t["trouble"][trouble]["rate"][1] * self._x.scale.get(trouble, 1)
        return first and trouble in self._x.forced or self._rng(trouble, who).random() < rate

    def _at(self, h, what, *args):
        heapq.heappush(self._todo, (h, next(self._order), what, args))

    def _run(self, hour):
        while self._todo and self._todo[0][0] <= hour:
            self.now, _, what, args = heapq.heappop(self._todo)
            what(*args)
        self.now = max(self.now, hour)

    def _tell(self, kind, job, place=None, **shown):
        """A public result. If the signal is down there, the news waits."""
        h = math.ceil(100 * (self._x.arrives(place, self.now) if place else self.now)) / 100     # up: never before it happened
        self._events.append({"id": f"{job['receipt']}:{kind}", "hour": h, "at": self._x.clock(h), "type": kind,
                             "receipt": job["receipt"], "offer": job["offer"], "request": job["request"], **shown})

    def _owed(self, g, item):
        return sum(n for at, i, n in self._needs[g["id"]] if i == item and at <= self.now) - self._met[g["id"], item]

    # ------------------------------------------------------------ the road
    def _where(self, i):
        low, high = (KM[p] for p in LEGS[i])
        if leg_of(self._x.place) == i and self._x.kind(self._x.place) in ("road", "pass", "tunnel"):
            return KM[self._x.place]
        return self._rng("block", i).uniform(low, high)

    def _spot(self, who, place):
        """Kilometre on the road. At the very place it is cut, each group and giver is on one side or the other."""
        km = min(KM[place], KM[LEGS[leg_of(place)][1]])             # the meadow is off the road, above Sonamarg
        return km + (self._rng("side", who).choice((-0.01, 0.01)) if km in self._block else 0)

    def _drive(self, a, b, y, z, h, o):
        """From place a at km y to place b at km z: (hour it ends, legs used, why it failed). Uses the true roads, not the news."""
        x, used = self._x, []

        def crosses(i):
            return min(y, z) < self._block[i] < max(y, z)

        def closure(i):
            return [why for at, _, why in x.legs[i] if at <= h and why != CLEARED][-1]     # cleared but shut: as before
        if a == b:
            i = leg_of(a)
            return h, used, "the road is closed" if x.road(i, h) == "closed" and closure(i) in ONE_SPOT and crosses(i) else None
        for i in range(len(LEGS)) if y <= z else reversed(range(len(LEGS))):
            low, high = (KM[p] for p in LEGS[i])
            km = min(max(y, z), high) - max(min(y, z), low)
            if km <= 0.02:
                continue
            state = x.road(i, h)
            hours = self._roads[i]["minutes"] / 60 * km / (high - low) * (1 if state == "open" else self._slow[i])
            on_foot = state == "closed" and closure(i) not in ONE_SPOT
            if state == "closed" and not on_foot:
                if crosses(i):
                    return h, used, "the road is closed"
            elif state == "closed" or state == "blocked":
                far, speed = ASSUMED["jam" if state == "blocked" else "deep_snow"]
                if km > far or state == "closed" and closure(i) in DEADLY:
                    return h, used, "the road is closed"
                hours = km / speed
            if state == "chains_only" and o["kind"] not in ASSUMED["has_chains"] \
                    and self._rng("chains", o["id"]).random() >= ASSUMED["others_with_chains"]:
                return h, used, "only 4x4s and chains are let through"
            hours += ASSUMED["one_way_wait_h"] if state == "one_way" else 0
            shuts = [at for at, s, why in x.legs[i] if h < at < h + hours and s == "closed" and why != CLEARED
                     and (crosses(i) if why in ONE_SPOT else why in DEADLY or not on_foot)]
            if shuts:
                return shuts[0], used, "the road closed on the way"
            used.append((i, h, h + hours))
            h += hours
        return h + (ASSUMED["search_h"] if "wild" in (x.kind(a), x.kind(b)) else 0), used, None

    def _luck(self, o, h):
        """What would go wrong with a trip that sets out at h. First what timeline.py drew; later a fresh draw every few hours.
        It goes by the clock, not by attempts, so an engine cannot use up bad luck on a tiny load."""
        slot = int(max(0, h - o["from"]) / ASSUMED["luck_changes_h"])
        luck = {k: v for k, v in o["fate"].items() if not slot or k not in CARRYING}
        for k in CARRYING if slot else ():
            if self._strikes(k, f"{o['id']} {slot}"):
                luck[k] = round(self._rng(k, o["id"], slot, "hours").uniform(0.5, 3), 1)
        return luck

    def _trip(self, o, g, place, h, search=0):
        """One trip from this stock, whatever the engine did before: (hour it ends, legs, why it failed, where the goods end up)."""
        x, fate, says, shelter = self._x, self._luck(o, h), self._listing[o["id"]], o["item"] == "heated_shelter"
        while says.get("condition") == "only in daylight" and x.asleep(h):
            h += 0.25
        over = min(o["until"], o["cancelled"] or HOURS * 9)
        if h >= over:
            return h, [], "the giver no longer has it", "giver"
        if not says["confirmed"] and self._rng("confirmed", o["id"]).random() < ASSUMED["unconfirmed_is_false"]:
            return h, [], "the owner never agreed to this", "giver"
        if shelter and g and g["to"] > h:
            sort = x.t["people"][g["people"]]["who"]
            if g["stays"] or x.t["situation"][x.state(g, h)[2]]["exposure"] not in COLD:
                return h, [], "they do not want to leave", "giver"
            if says.get("condition") == "families only" and sort != "family":
                return h, [], "the host takes families only", "giver"
        if not shelter and "no_one_to_carry" in fate:
            return h + ASSUMED["handling_h"], [], "nobody could carry it", "giver"
        here, there = self._spot(o["id"], o["place"]), self._spot(g["id"] if g else "nobody", place)
        set_out = h + ASSUMED["handling_h"] + (0 if shelter else fate.get("late_delivery", 0))
        end, legs, why = self._drive(*((place, o["place"], there, here) if shelter else (o["place"], place, here, there)), set_out, o)
        if why:
            return end, legs, why, "turns back"
        if not shelter and legs and "helper_gets_stuck" in fate:
            return set_out + (end - set_out) * ASSUMED["stuck_after"], [], "the vehicle got stuck", "lost"
        end += search
        if not g or not g["from"] <= end < g["to"]:
            return end, legs, "nobody was there", "lost"
        if shelter:
            return end, legs, "the shelter had closed" if end >= over else None, "giver"
        for wrong, why in (("wrong_drop_point" in fate, "left at the wrong place"), ("goods_freeze" in fate, "arrived frozen"),
                           (x.t["item"][o["item"]]["hours"] and end >= o["until"], "spoiled on the way"),
                           ("offer_unsuitable" in fate, "not fit to use")):
            if wrong:
                return end, legs, why, "lost"
        return end, legs, None, "used"

    # ------------------------------------------------------------ one decision, step by step
    def _start(self, job):
        if job["end"] is not None:                  # cancelled while it waited
            return
        o, g = self._offers[job["stock"]], self._groups.get(job["group"])
        self._tell("approved", job)
        says = self._key[job["request"]].get("says") or {}
        place = g["place"] if g else says.get("place") or self._x.place
        end, legs, why, goods = self._trip(o, g, place, self.now, 0 if says.get("place") else ASSUMED["search_h"])
        if goods == "giver" and why:
            return self._at(max(end, self.now), self._end, job, why, None)
        if o["item"] != "heated_shelter":
            if not self._stock[o["id"]]:
                return self._end(job, "nothing left", None)
            job["loaded"] = min(job["quantity"], self._stock[o["id"]])
            self._stock[o["id"]] -= job["loaded"]
            if "late_delivery" in self._luck(o, self.now):
                self._tell("late", job, reason="has not set out yet")
        job["legs"] = legs
        if goods == "turns back" and job["loaded"]:
            self._at(2 * end - self.now, self._restock, job, job["loaded"], "back")
        self._at(end, self._arrive if not why else self._end, job, *(() if not why else (why, goods)))

    def _end(self, job, why, goods):
        if job["end"] is not None:
            return
        job["end"], job["result"] = self.now, why
        if goods == "lost":
            self._lose(job, job["loaded"])
        self._tell("failed", job, reason=why)

    def _lose(self, job, n):
        job["wasted"] += n
        self._wasted[self._offers[job["stock"]]["item"]] += n

    def _restock(self, job, n, what):
        if what == "back" and job["back"]:          # cancelled on a trip that was going to turn back anyway
            return
        job[what] += n
        self._stock[job["stock"]] += n
        if what == "returned":
            self._tell("returned", job, quantity=n)

    def _arrive(self, job):
        if job["end"] is not None:
            return
        o, g = self._offers[job["stock"]], self._groups[job["group"]]
        item, id = o["item"], g["id"]
        if item == "heated_shelter":
            return self._move_in(job, o, g)
        came = self._came[o["id"]]                      # counted over the whole stock, so tiny loads cannot dodge the loss
        came["loaded"] += job["loaded"]
        arrived = int(came["loaded"] * o["fate"].get("short_delivery", 1)) - came["arrived"]
        came["arrived"] += arrived
        job["useful"] = max(0, min(arrived, self._owed(g, item)))
        self._met[id, item] += job["useful"]
        self._lose(job, job["loaded"] - job["useful"])
        job["end"], job["result"] = self.now, "delivered"
        self._tell("delivered", job, g["place"], quantity=arrived)
        if item in WARM:
            self._warm[id].append((self.now, arrived))
        if self._x.t["item"][item]["kind"] == "kept":   # lent: what is not taken along can be used again
            lost = self._x.t["trouble"]["items_not_returned"]["rate"][2 if "items_not_returned" in self._x.forced else 1]
            rng = self._rng("return", o["id"], id, job["receipt"])
            back = sum(rng.random() >= lost * self._x.scale.get("items_not_returned", 1) for _ in range(arrived))
            if back:
                self._at(g["to"] + ASSUMED["return_h"], self._restock, job, back, "returned")

    def _move_in(self, job, o, g):
        """The true size decides, not the number the engine booked."""
        inside = sum(s["people"] for s in self._stays if s["group"] == g["id"] and s["to"] > self.now)
        out = self._x.state(g, self.now)[1] - inside
        splits = self._rng("split", g["id"]).random() < ASSUMED["will_split"].get(
            self._x.t["people"][g["people"]]["who"], ASSUMED["will_split_others"])
        free = 0 if o["id"] in self._shut else self._stock[o["id"]]
        go = min(out, job["quantity"], free) if splits else out
        if out < 1 or not 0 < go <= free:
            job["end"], job["result"] = self.now, "already under cover" if out < 1 else "shelter full"
            return self._tell("failed" if out < 1 else "shelter_full", job, o["place"],
                              **({"reason": "already under cover"} if out < 1 else {"free": free}))
        self._stock[o["id"]] -= go
        job["useful"], job["end"], job["result"] = min(go, max(0, self._owed(g, "heated_shelter"))), self.now, "sheltered"
        job["loaded"] = go
        self._met[g["id"], "heated_shelter"] += job["useful"]
        stay = {"group": g["id"], "offer": o["id"], "from": self.now, "to": min(g["to"], o["until"], HOURS), "people": go,
                "left_outside": out - go}
        self._stays.append(stay)
        self._at(stay["to"], self._move_out, stay)
        self._tell("sheltered", job, o["place"], quantity=go)

    # ------------------------------------------------------------ what happens to the stock and shelters by itself
    def _cut(self, o):
        self._stock[o["id"]] = min(self._stock[o["id"]], o["cut"][1])

    def _open(self, o):
        return o["id"] not in self._shut and self.now < min(o["until"], o["cancelled"] or HOURS * 9)

    def _walk_in(self, o):
        n = min(ASSUMED["party"], self._stock[o["id"]]) if self._open(o) else 0
        self._stock[o["id"]] -= n
        self._walk_ins[o["id"]] += n

    def _move_out(self, stay):
        if stay["to"] == self.now:                  # otherwise the room was emptied earlier
            self._stock[stay["offer"]] += stay["people"]

    def _empty(self, o):
        """Heating failed, or fumes: everyone there is in the cold again."""
        self._shut[o["id"]] = self.now
        sent = [s for s in self._stays if s["offer"] == o["id"] and s["to"] > self.now]
        for s in sent:
            s["to"] = self.now
        return sum(s["people"] for s in sent)

    def _fumes(self, o):
        """The hour is fixed by the seed. Only who is inside depends on the engine. An empty room lights no coal."""
        if not self._open(o) or not (self._walk_ins[o["id"]] + sum(s["offer"] == o["id"] and s["to"] > self.now for s in self._stays)):
            return
        sent, x, rng = self._empty(o), self._x, self._rng("fumes text", o["id"])
        self._fumes_hit += sent
        truth = {"scene": x.scene, "people": "hall_strangers", "place": o["place"], "size": sent + self._walk_ins[o["id"]],
                 "situation": "fumes_in_room", "vulnerable": [], "needs": ["rescue"], "emergency": True}
        texts, said = x.writer.write(truth, rng, x.level)
        h, phone = math.ceil(100 * x.arrives(o["place"], self.now)) / 100, f"phone-{rng.randrange(1000, 9999)}"
        self._events.append({"id": f"m-{phone[6:]}", "hour": h, "at": x.clock(h), "type": "message", "from": phone, "texts": texts})
        self._key[f"m-{phone[6:]}"] = {"group": None, "why": "fumes in a shelter", "says": said, "go_to_112": True}

    # ------------------------------------------------------------ measures against the hidden truth
    def score(self):
        """Ends the run. need = met + missed (some supply could have met it) + impossible (none could)
        + for_112 (they only sent emergencies) + never_asked (they never wrote, so the engine could not know)."""
        self._run(HOURS)
        x, items, heard, urgent = self._x, self._x.t["item"], {}, set()
        for e in x.feed:                            # heard = first message that may go through normal allocation
            key = x.key[e["id"]]
            if e["type"] == "message" and key.get("says") and key["group"]:
                if key["go_to_112"]:
                    urgent.add(key["group"])
                else:
                    heard.setdefault(key["group"], e["hour"])
        out, reachable = {}, set()
        for item in sorted({i for lines in self._needs.values() for _, i, _ in lines}):
            lines = [(g, at, n) for g, needs in self._needs.items() for at, i, n in needs if i == item]
            left = {g: -self._met[g, item] for g, *_ in lines}
            for g, _, n in lines:
                left[g] += n
            need, unmet = sum(n for *_, n in lines), sum(n for g, n in left.items() if g in heard)
            possible, can = self._best(item, [k for k in lines if k[0] in heard], heard)
            reachable |= can if items[item]["engine"] else set()
            missed = min(unmet, max(0, possible - sum(self._met[g, item] for g in left if g in heard)))
            out[item] = {"need": need, "met": need - sum(left.values()), "missed": missed, "impossible": unmet - missed,
                         "for_112": sum(n for g, n in left.items() if g in urgent - set(heard)),
                         "never_asked": sum(n for g, n in left.items() if g not in heard and g not in urgent)}
        wants = {g for g, lines in self._needs.items() if g in heard and any(items[i]["engine"] for _, i, _ in lines)}
        helped = {g for (g, i), n in self._met.items() if n and items[i]["engine"]}
        parted = {s["group"] for s in self._stays if s["left_outside"]
                  and x.t["people"][self._groups[s["group"]]["people"]]["who"] == "family"}
        cold = [(self._cold(g, True), self._cold(g, False)) for g in x.groups]
        return {"items": out, "cold_person_hours": round(sum(a for a, _ in cold), 1),
                "cold_if_nothing_sent": round(sum(b for _, b in cold), 1),
                **self._emergencies(), "emergencies_in_normal_queue": len({j["request"] for j in self._jobs if self._key[j["request"]]["go_to_112"]
                                                    and not self._key[j["request"]].get("112_also_fine")
                                                    and self._passed.get(j["request"], HOURS) > j["hour"]}),    # others in the group may need us too
                "wasted": {k: n for k, n in sorted(self._wasted.items()) if n},
                "groups_left_out": len((wants & reachable) - helped), "groups_unreachable": len(wants - reachable - helped),
                "families_split": len(parted), "sheltered_people_in_fumes": self._fumes_hit}

    def _emergencies(self):
        """One case = one group, however many messages. False reports count too: nobody can tell them apart at the time."""
        cases, waits, false_alarms = {}, [], 0
        for e in self._x.feed + self._events:
            key = self._key[e["id"]] if e["type"] == "message" and e["hour"] < HOURS else {}
            if key.get("go_to_112"):
                first, passed = cases.get(key["group"] or e["id"], (HOURS, HOURS))
                cases[key["group"] or e["id"]] = min(first, e["hour"]), min(passed, self._passed.get(e["id"], HOURS))
            elif e["id"] in self._passed and not key.get("112_also_fine"):
                false_alarms += 1
        waits = [passed - first for first, passed in cases.values() if passed < HOURS]
        return {"emergencies": len(cases), "emergencies_missed": len(cases) - len(waits),
                "emergency_wait_h": round(sum(waits), 2), "false_alarms": false_alarms}

    def _best(self, item, lines, heard):
        """(most that could have arrived, which groups), knowing everything in advance. Deliberately generous: it ignores
        that one giver may reach only some of the groups, that shelters take whole groups, and goods lent twice."""
        stock, can = {}, {}
        for o in (o for o in self._x.offers if o["item"] == item and o["id"] in self._listing):
            for line in lines:
                g, at = self._groups[line[0]], line[1]
                h = max(self._listing[o["id"]]["hour"], heard[g["id"]])
                while h < min(HOURS, o["until"], g["to"]):              # try setting out every quarter of an hour
                    end, _, why, _ = self._trip(o, g, g["place"], h)
                    if not why and at <= end < HOURS:
                        can[line] = line[2]
                        most = o["cut"][1] if "cut" in o and h >= o["cut"][0] else o["real"]
                        stock[o["id"]] = max(stock.get(o["id"], 0), int(most * o["fate"].get("short_delivery", 1)))
                        break
                    h += 0.25
        return min(sum(stock.values()), sum(can.values())), {g for g, *_ in can}

    def _cold(self, g, helped):
        """Person-hours without heating or enough blankets or sleeping bags. Emergencies are left out: they are for 112."""
        warm = self._warm[g["id"]] if helped else []
        stays = [s for s in self._stays if s["group"] == g["id"]] if helped else []
        blankets = [(at, n) for at, i, n in self._needs[g["id"]] if i == "blankets"]
        end = min(g["to"], HOURS)
        times = sorted({g["from"], end, *(h for h in [s[0] for s in g["steps"]] + [a for a, _ in warm + blankets]
                                          + [s[k] for s in stays for k in ("from", "to")] if g["from"] < h < end)})
        total = 0
        for a, b in zip(times, times[1:]):
            _, size, situation, weak, _ = self._x.state(g, a)
            if self._x.t["situation"][situation]["exposure"] not in COLD or is_emergency(self._x.t, situation, weak):
                continue
            pieces = sum(n for at, n in blankets if at <= a) if blankets else size      # the others have their own
            outside = size - sum(s["people"] for s in stays if s["from"] <= a < s["to"])
            wanted = pieces * outside / size                # more than one each on the coldest nights: then one helps by half
            if wanted:
                total += min(outside, wanted) * max(0, 1 - sum(n for at, n in warm if at <= a) / wanted) * (b - a)
        return total


# ---------------------------------------------------------------- a simple engine, only to exercise the above
def understood(world, message):
    """Stands in for our message reader: what the text says, never which group it is or how many they really are."""
    says = world._key[message].get("says")
    return says and {k: copy.copy(says[k]) for k in ("size", "place", "needs", "hinted", "emergency")}


def first_come(world, step=0.5):
    """Oldest request first, first listed offer first. Ignores roads, warmth, conditions and duplicates."""
    per = ASSUMED["asks_each"]
    have, waiting, asked, done, tried = {}, [], {}, set(), set()
    for h in (n * step for n in range(int(HOURS / step))):
        for e in world.feed_until(h):
            if e["id"] in done:
                continue
            done.add(e["id"])
            if e["type"] == "offer":
                have[e["offer"]] = {"item": e["item"], "left": e["quantity"], "until": e["until_hour"]}
            elif e["type"] == "offer_changed" and e["offer"] in have:
                have[e["offer"]]["left"] = min(have[e["offer"]]["left"], e["quantity"])
            elif e["type"] == "offer_cancelled":
                have.pop(e["offer"], None)
            elif e["type"] == "message":
                says = understood(world, e["id"])
                if not says:                                                    # "we have left, send nothing"
                    waiting = [w for w in waiting if w["from"] != e["from"]]
                    for receipt, (w, _) in asked.items():
                        if w["from"] == e["from"]:
                            world.cancel(h, receipt)
                elif says["emergency"]:
                    world.pass_to_112(h, e["id"])
                elif all(w["from"] != e["from"] for w in waiting):
                    waiting += [{"from": e["from"], "id": e["id"], "item": i,
                                 "left": math.ceil((says["size"] or ASSUMED["size_if_not_said"]) * per[i])}
                                for i in says["needs"] + says["hinted"] if i in per]
            elif e["type"] in ("failed", "shelter_full"):
                w, n = asked[e["receipt"]]
                w["left"] += n                                                  # try again with something else
        for w in waiting:
            for id, o in have.items():
                n = min(w["left"], o["left"])
                if n < 1 or o["item"] != w["item"] or o["until"] <= h or (id, w["id"]) in tried \
                        or w["item"] == "heated_shelter" and n < w["left"]:
                    continue
                tried.add((id, w["id"]))
                asked[world.send(h, id, w["id"], n)["receipt"]] = (w, n)
                o["left"] -= n
                w["left"] -= n
    return world


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    t = load()
    x = Incident(t, Writer(t), sys.argv[1], int((sys.argv[2:] or [0])[0]))
    world = first_come(World(x))
    score = world.score()
    x.show()
    for e in sorted(world._events, key=lambda e: e["hour"]):
        print(f"  {e['at']} {e['type']:12} {e.get('receipt', '')} {e.get('reason', e.get('quantity', e.get('texts', '')))}")
    print(*(f"  {k}: {v}" for k, v in (score.pop("items") | score).items()), sep="\n")
