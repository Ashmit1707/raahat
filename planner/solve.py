"""Segments 5 and 7: who gets what, from where, and what to change when things change.

plan = solve(records, ledger, roads, hour, coldest) only suggests. It changes nothing, and the same input gives the same plan.
A trip that has left is not touched unless the group is gone. Everything not yet promised is worked out afresh each time."""
import heapq
import math
from collections import defaultdict
from dataclasses import dataclass, field, replace

import rules as R
from priority import lines
from reach import main_place, reach


@dataclass
class Suggestion:
    offer: str
    group: str
    item: str
    quantity: int
    tier: int
    hours_left: float
    why: str                                # why this group now
    about: str                              # how long it may take
    notes: list
    call_first: bool = False
    instead_of: str | None = None           # the trip this is taken from
    path: tuple | None = None               # (from, to) in km


@dataclass
class Plan:
    hour: float
    suggest: list = field(default_factory=list)         # most urgent first. The coordinator sees the first few
    cancel: list = field(default_factory=list)          # [[trip id, why, group nearby that could take what is on the road]]
    short: list = field(default_factory=list)           # what is missing, and where
    ask: list = field(default_factory=list)             # groups nobody could find: a person has to reach them first (event "found")
    alerts: list = field(default_factory=list)          # filled by check.py
    gain: list = field(default_factory=list)            # filled by improve.py and optimise.py: how much better than the greedy plan


class Still:
    """The roads at one moment. Hundreds of groups ask about the same few roads, so each answer is worked out once."""

    def __init__(self, roads):
        self.roads, self.drives = roads, {}

    def state(self, i, hour):
        return self.roads.state(i, hour)

    def drive(self, *args):
        if args not in self.drives:
            self.drives[args] = self.roads.drive(*args)
        low, high, risk, notes, trips = self.drives[args]
        return low, high, risk, list(notes), trips          # the caller adds its own notes


class Job:
    """One solve."""

    def __init__(self, records, ledger, roads, hour, coldest, oclock):
        self.rec, self.led, self.roads, self.hour, self.oclock = records, ledger, Still(roads), hour, oclock
        self.main = main_place(records)
        self.coldest = lambda place: coldest(place or self.main)
        self.view, self.plan, self.seen, self.gone = ledger.view(records), Plan(hour), {}, set()
        self.groups = self.view.groups
        self._recheck()
        self.left = {o.id: ledger.free(o, self.gone) for o in records.offers.values() if o.until > hour}
        self.given = defaultdict(int)               # (offer, group) -> units in this plan
        self.planned = defaultdict(int)             # (group, item) -> units in this plan
        self.ways, self.by_item = {}, defaultdict(list)
        for id in self.left:
            o = records.offers[id]
            self.by_item[o.item].append(replace(o, quantity=1))         # how much is left does not matter for getting there
        self.tier_now = {}                          # (group, item) -> how urgent it is today, not when it was promised
        self.want = self._wants()

    def save(self):
        return dict(self.left), self.given.copy(), self.planned.copy(), list(self.plan.suggest)

    def restore(self, saved):
        self.left, self.given, self.planned, self.plan.suggest = saved

    def reach(self, offer, group):
        """Cached. No while the giver or the road needs a rest, or if the group does not want to move."""
        key = offer.id, group.id
        if key not in self.seen:
            r = reach(offer if offer.quantity == 1 else replace(offer, quantity=1), group, self.roads, self.hour, self.oclock, self.main, self.led.refused)
            if max(self.led.rest.get(offer.id, 0), self.led.rest.get(key, 0)) > self.hour \
                    or offer.item == "heated_shelter" and self.led.stays(group) or self._turned_back(*self.path(offer.id, group.id)):
                r = replace(r, ok=False)
            self.seen[key] = r
        return self.seen[key]

    def path(self, offer, group):
        place = self.rec.groups[group].place or self.main
        return R.KM[self.rec.offers[offer].place], R.KM[place] if place else None

    def _turned_back(self, a, b):
        """A trip that covers a piece of road where another just had to turn round would end the same way."""
        return b is not None and any(until > self.hour and min(a, b) <= low and high <= max(a, b) for low, high, until in self.led.blocked)

    # ------------------------------------------------------------ 7: is what was promised still right?
    def _recheck(self):
        for t in self.led.active():
            g, o, why = self.rec.groups.get(t.group), self.rec.offers.get(t.offer), None
            if not g or not o:
                continue
            now, shut = self.groups.get(t.group), not o.open or self.led.bad(o)
            if not g.open:
                why = "they have left or no longer need help"
            elif not now:
                why = "nobody was found there: ask them first"
            elif t.status == "left":
                why = f"{o.by} is no longer open" if t.item == "heated_shelter" and self.led.shut(o, self.hour) else None
            elif now.rescue_only:
                why = "the whole group is in danger: this is for 112 now"
            elif shut:
                why = f"{o.by} can no longer give it"
            elif o.until <= self.hour:
                why = "the offer has run out"
            elif g.told.get("size", -math.inf) > t.asked and not self._fits(t, now.people):
                why = f"they are {now.people} people, not as many as we thought"
            else:
                r = reach(replace(o, quantity=1, until=math.inf), now, self.roads, self.hour, None, self.main)
                why = None if r.ok else r.notes[0]
            if why:
                self._call_off(t, why)
        for o in self.rec.offers.values():          # the giver has less than was promised: the least urgent lose it
            waiting = sorted((t for t in self.led.active() if t.offer == o.id and t.id not in self.gone
                              and (t.status != "left" or t.item == "heated_shelter")),        # better to turn round than to find it full
                             key=lambda t: (t.tier, t.asked, t.id))
            while waiting and self.led.balance(o, self.gone) < 0:
                self._call_off(waiting.pop(), f"{o.by} has less than was promised")

    def _call_off(self, t, why):
        self.gone.add(t.id)
        self.plan.cancel.append([t.id, why, None])

    @staticmethod
    def _fits(t, people):
        """Is the load still right, now that they have said how many they are?"""
        if t.item == "heated_shelter":
            return t.quantity >= people or people >= R.MAY_SPLIT_FROM
        return t.quantity <= math.ceil(people * R.ITEMS[t.item]["each"]) * (2 if t.item == "blankets" else 1)

    # ------------------------------------------------------------ what is still needed
    def _wants(self):
        """{item: [[line, units missing, units it has, weight], ...]}, most urgent first."""
        out, have, found = defaultdict(list), {}, []
        for x in lines(self.view, self.hour, self.coldest):
            g = self.groups[x.group]
            found.append(x)
            if x.item == "blankets" and g.exposure in R.COLD_PLACES and self.coldest(g.place) <= R.SECOND_BLANKET_BELOW:
                found.append(replace(x, asked=False, tier=3, why=x.why + ", second blanket"))
        # what a group already has goes to its vulnerable people first, and to first blankets before second ones
        for x in sorted(found, key=lambda x: (x.tier == 3, not x.vulnerable)):
            g, key = self.groups[x.group], (x.group, x.item)
            self.tier_now[key] = min(x.tier, self.tier_now.get(key, 3))
            if x.item == "heated_shelter" and g.exposure not in R.COLD_PLACES:
                continue
            if key not in have:
                have[key] = self.led.covered(*key, self.hour, self.gone)
            got = min(have[key], x.quantity)
            have[key] -= got
            if x.item == "meals":
                ate = max((t.ended for t in self.led.trips.values() if t.group == x.group and t.item == "meals" and t.status == "delivered"),
                          default=None)
                if ate is not None:                         # hungry again later, counted from the last meal, but not at night
                    if self.oclock is not None and not R.MEAL_HOURS[0] <= self.oclock < R.MEAL_HOURS[1]:
                        continue
                    x = replace(x, hours_left=x.hours_left + ate - g.since)
            if self.hour - self.led.let_down.get(key, -math.inf) < R.LET_DOWN_FOR_H:
                x = replace(x, hours_left=x.hours_left - R.LET_DOWN_H, why=x.why + ", lost an earlier promise")
            if got < x.quantity:
                weight = R.OVERDUE_SHARE if x.hours_left <= 0 and g.exposure in R.COLD_PLACES else R.SHARE[g.exposure]
                if x.item == "blankets" and self.led.covered(x.group, "heated_shelter", self.hour, self.gone):
                    weight *= R.SHELTER_COMING
                out[x.item].append([x, x.quantity - got, got, weight])
        for rows in out.values():
            rows.sort(key=lambda r: (r[0].tier, r[0].hours_left, not r[0].asked, self.groups[r[0].group].since, r[0].group, not r[0].vulnerable))
        return out

    # ------------------------------------------------------------ 5: matching
    def options(self, line):
        """Offers that can get there: safest first, then the soonest to run out, then the nearest."""
        key = line.group, line.item
        if key not in self.ways:
            found = [(self.reach(o, self.groups[line.group]), o) for o in self.by_item[line.item]]
            self.ways[key] = [x[-1] for x in sorted((r.risk, o.until, r.km, o.id) for r, o in found if r.ok)]
        return [id for id in self.ways[key] if self.left[id] > 0]

    @staticmethod
    def wave(x):
        """First (0) vulnerable people in the cold. Last (2) people who are already warm, and second blankets."""
        if x.tier == 1 and x.vulnerable:
            return 0
        return 2 if R.ITEMS[x.item]["warmth"] and x.tier == 3 else 1

    def shares(self, item):
        """{group: units}, wave by wave: everyone gets something, the most urgent the most, nobody more than they need."""
        rows, stock, out, ways = self.want[item], dict(self.left), defaultdict(int), {}

        for n in range(3):
            heap = []
            for i, (x, missing, has, weight) in enumerate(rows):
                if self.wave(x) == n:
                    if x.group not in ways:
                        ways[x.group] = self.options(x)
                    heapq.heappush(heap, (-weight * x.people / (has + 1), i, missing, has))
            step = max(1, sum(h[2] for h in heap) // 400)       # very large incidents: a few units at a time
            while heap:
                _, i, missing, has = heapq.heappop(heap)
                x, weight = rows[i][0], rows[i][3]
                id = next((o for o in ways[x.group] if stock[o] > 0), None)
                if id is None:
                    continue
                units = min(step, missing, stock[id])
                stock[id] -= units
                out[x.group] += units
                if missing > units:
                    heapq.heappush(heap, (-weight * x.people / (has + units + 1), i, missing - units, has + units))
        return out

    def goods(self, item):
        share, first, missing = self.shares(item), {}, defaultdict(int)
        for x, n, *_ in self.want[item]:
            first.setdefault(x.group, x)
            missing[x.group] += n
        for group, x in first.items():
            self._fetch(x, share[group])
        for group, x in first.items():              # what was set aside for loads too small to send, also for those who had no share
            if missing[group] > self.planned[group, item]:
                self._fetch(x, missing[group] - self.planned[group, item])

    def _fetch(self, x, units):
        """As few trips as possible: one offer that has it all, or else the largest."""
        people = self.groups[x.group].people
        while units > 0:
            ways = [o for o in self.options(x) if min(units, self.left[o]) >= R.TINY * people
                    or self.reach(self.rec.offers[o], self.groups[x.group]).km <= R.TINY_KM or self.given[o, x.group]]
            if not ways:
                return
            risk = self.seen[ways[0], x.group].risk
            ways = [o for o in ways if self.seen[o, x.group].risk == risk]
            id = next((o for o in ways if self.left[o] >= units), None) or max(ways, key=lambda o: self.left[o])
            n = min(units, self.left[id])
            self.give(id, x, n)
            units -= n

    def give(self, offer, x, units, instead_of=None):
        self.left[offer] -= units
        new = not self.given[offer, x.group]
        self.given[offer, x.group] += units
        self.planned[x.group, x.item] += units
        if not new:
            next(s for s in self.plan.suggest if (s.offer, s.group) == (offer, x.group)).quantity += units
            return
        r = self.reach(self.rec.offers[offer], self.groups[x.group])
        maybe_left = bool(self.rec.groups[x.group].says_left)
        notes = ["they may have left: call them before anyone sets out"] * maybe_left + r.notes
        if x.item == "heated_shelter" and units > self.groups[x.group].people:
            notes.append(f"they did not say how many they are: {units} places are held")
        self.plan.suggest.append(Suggestion(offer, x.group, x.item, units, x.tier, x.hours_left, x.why, r.about, notes,
                                            r.call_first or maybe_left, instead_of, self.path(offer, x.group)))

    def places(self, group):
        """Shelter places to hold. Our guess of a size is too low for many groups, so until they say it: room for the largest family."""
        return self.groups[group].size or R.MAY_SPLIT_FROM - 1

    def shelter(self):
        """A group goes together, to the nearest place with room. Only more people than a family may be asked to use two places."""
        done = set()
        for x, *_ in self.want["heated_shelter"]:
            if x.group in done or any(t.group == x.group and t.item == x.item and t.id not in self.gone for t in self.led.active()):
                continue
            done.add(x.group)
            people, ways = self.groups[x.group].people, self.options(x)
            ways.sort(key=lambda o: (self.seen[o, x.group].risk, self.seen[o, x.group].km, self.left[o]))
            places = self.places(x.group)
            id = next((o for o in ways if self.left[o] >= places), None)
            if id:
                self.give(id, x, places)
            elif id := next((o for o in ways if self.left[o] >= people), None):     # size not said, and no room to spare
                self.give(id, x, people)
                self.plan.suggest[-1].call_first = True
                self.plan.suggest[-1].notes.append("ask how many they are before anyone sets out: there may not be room for all")
            elif ways and people >= R.MAY_SPLIT_FROM:
                id = max(ways, key=lambda o: self.left[o])
                if self.left[id] >= people * R.TINY:
                    self.give(id, x, self.left[id])
                    self.plan.suggest[-1].notes.append("not enough room for all: ask if they agree to split, vulnerable people first")

    # ------------------------------------------------------------ 7: taking back a promise
    def move(self):
        """People in the worst cold with nothing at all may get what was promised to someone less urgent, if it has not left."""
        for item, rows in self.want.items():
            for x, _, has, _ in rows:
                if x.tier > 1 or has or item == "heated_shelter" or self.planned[x.group, item]:
                    continue
                for t in sorted(self.led.active(), key=lambda t: (-self._tier(t), -t.asked, t.id)):
                    if t.item == item and t.tier > 1 and self._tier(t) > 1 and self._no_worse_off(t, x) and t.status != "left" and t.id not in self.gone and t.group != x.group \
                            and self.reach(self.rec.offers[t.offer], self.groups[x.group]).ok:
                        missing = sum(r[1] for r in rows if r[0].group == x.group and r[0].tier == 1)      # the whole family
                        left = self.led.free(self.rec.offers[t.offer], self.gone | {t.id}) - sum(n for (o, _), n in self.given.items() if o == t.offer)
                        if min(missing, left) < 1:
                            continue                                # calling it off would help nobody
                        self.gone.add(t.id)
                        self.plan.cancel.append([t.id, f"moved to {x.group}, which is more urgent", None])
                        self.left[t.offer] = left
                        self.give(t.offer, x, min(missing, left), t.id)
                        break

    def _no_worse_off(self, t, x):
        return R.SHARE[self.rec.groups[t.group].exposure] <= R.SHARE[self.rec.groups[x.group].exposure]

    def _tier(self, t):
        return self.tier_now.get((t.group, t.item), t.tier)

    def redirect(self):
        """Goods already on the road to someone who has gone: who nearby could use them?"""
        for row in self.plan.cancel:
            t = self.led.trips[row[0]]
            was = self.rec.groups[t.group].place or self.main
            if t.status != "left" or t.item == "heated_shelter" or not was:
                continue
            near = [(abs(R.KM[self.groups[x.group].place] - R.KM[was]), i, x.group) for i, (x, *_) in enumerate(self.want[t.item])
                    if self.groups[x.group].place and x.group != t.group]
            near = [n for n in near if n[0] <= R.TINY_KM]
            row[2] = min(near)[2] if near else None

    def shortages(self):
        rows = {}
        for item, want in self.want.items():
            missing, about = defaultdict(int), {}
            for x, n, *_ in want:
                if x.tier < 3:
                    missing[x.group] += n
                    about.setdefault(x.group, x)
            for group, n in missing.items():
                n -= self.planned[group, item]
                if n < 1:
                    continue
                x, place = about[group], self.groups[group].place
                row = rows.setdefault((place, item), {"place": place, "item": item, "missing": 0, "groups": [], "tier": x.tier,
                                                      "hours_left": x.hours_left, "worst": x.why})
                row["missing"] += n
                row["groups"].append(group)
                if (x.tier, x.hours_left) < (row["tier"], row["hours_left"]):
                    row.update(tier=x.tier, hours_left=x.hours_left, worst=x.why)
        self.plan.short = sorted(rows.values(), key=lambda r: (r["tier"], r["hours_left"], r["item"], r["place"] or ""))


def solve(records, ledger, roads, hour, coldest, oclock=None, job=Job):
    """coldest(place) = lowest forecast temperature there in the next hours. oclock = time of day."""
    job = job(records, ledger, roads, hour, coldest, oclock)
    job.shelter()
    for item in ("blankets", "water", "meals"):
        job.goods(item)
    job.move()
    job.shortages()
    job.redirect()
    job.plan.ask = [g.id for g in records.groups.values() if g.open and g.id not in job.groups]
    job.plan.gain = getattr(job, "gain", [])
    def soon(s):        # within a tier: whatever is lost first, the people's time or the food's
        return min(s.hours_left, records.offers[s.offer].until - hour)
    job.plan.suggest.sort(key=lambda s: (s.tier, soon(s), s.hours_left, records.groups[s.group].since, s.group, s.item, s.offer))
    return job.plan


def describe(plan, records, ledger):
    """What changes and why, in words for the coordinator."""
    def who(group):
        return f"{group} at {records.groups[group].place or 'a place not known'}"
    out = []
    for id, why, nearby in plan.cancel:
        t = ledger.trips[id]
        new = [s for s in plan.suggest if s.group == t.group and s.item == t.item]
        out.append(f"CALLED OFF: {t.quantity} {t.item} from {records.offers[t.offer].by} to {who(t.group)}: {why}."
                   + "".join(f" {s.quantity} now from {records.offers[s.offer].by}." for s in new)
                   + (f" Already on the road: {nearby} nearby could use it." if nearby else ""))
    for s in plan.suggest:
        out.append(f"SEND {s.quantity} {s.item} from {records.offers[s.offer].by} to {who(s.group)}. {s.why}. {s.about}."
                   + (" " + "; ".join(s.notes) + "." if s.notes else ""))
    out += [f"ASK {who(g)}: nobody was found there. Call them, then mark them as found." for g in plan.ask]
    return out + [f"SHORT {r['missing']} {r['item']} at {r['place'] or 'a place not known'} for {len(r['groups'])} group(s)." for r in plan.short]
