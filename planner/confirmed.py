"""Planning for an incident whose quantities a coordinator has already confirmed, as in the Raahat app.

plan = solve_confirmed(groups, offers, locks, hour, celsius). Same order, same sharing and same solver as solve.py. What is different:
- Needs are exactly Group.confirmed. No assumed shelter, no second blanket, no second meal.
- Lines a coordinator approved, edited or saw delivered are locked: they use up stock and need, and are never changed.
- The giver brings goods to the hub, so roads play no part. A giver in the same village is preferred.
- Everyone gets something, down to one unit, if there is enough left after vulnerable people outdoors.
- Nothing is taken back from anyone. If a pledge is withdrawn, only what was delivered from it still counts.

Plan.suggest holds the new lines only. Plan.cancel: locks whose pledge is gone. Plan.short: every confirmed unit still missing.
Plan.alerts: what a person should look at. The order in which groups, offers and locks are given changes nothing."""
from collections import defaultdict
from dataclasses import dataclass, replace
from types import SimpleNamespace

import rules as R
from priority import lines
from reach import Reach
from solve import Job, Plan, solve


@dataclass
class Lock:
    id: str
    offer: str
    group: str
    item: str
    quantity: int
    delivered: bool = False


def _check(groups, offers, locks):
    """A number we cannot trust must stop the plan, not bend it."""
    def whole(n, least):
        return type(n) is int and n >= least
    ids = [[x.id for x in rows] for rows in (groups, offers, locks)]
    if any(len(set(i)) < len(i) for i in ids):
        raise ValueError("an id is used twice")
    for g in groups:
        if g.confirmed is None or any(i not in R.ITEMS or not whole(n, 0) for i, n in g.confirmed.items()):
            raise ValueError(f"{g.id}: confirmed quantities must be whole numbers of {', '.join(R.ITEMS)}")
        if not whole(g.size, 1) or g.weak is not None and not whole(g.weak, 0):
            raise ValueError(f"{g.id}: the number of people must be a whole number")
    for o in offers:
        if o.item not in R.ITEMS or not whole(o.quantity, 0):
            raise ValueError(f"{o.id}: unknown item or quantity")
    item = {o.id: o.item for o in offers}
    for k in locks:
        if item.get(k.offer) != k.item or k.group not in ids[0] or not whole(k.quantity, 1):
            raise ValueError(f"{k.id}: unknown offer, group, item or quantity")


class Confirmed(Job):
    def __init__(self, rec, locks, roads, hour, coldest, oclock):
        self.rec, self.hour, self.coldest, self.view, self.groups = rec, hour, coldest, rec, rec.groups
        self.plan, self.seen, self.ways = Plan(hour), {}, {}
        self.left = {o.id: o.quantity if o.open else 0 for o in rec.offers.values()}
        self.given, self.planned, self.by_item = defaultdict(int), defaultdict(int), defaultdict(list)
        self.has, self.homes = defaultdict(int), set()      # (group, item) -> units locked. (offer, group) with locked beds
        for o in rec.offers.values():
            self.by_item[o.item].append(o)
        for k in sorted(locks, key=lambda k: k.id):
            if not k.delivered and not rec.offers[k.offer].open:
                self.plan.cancel.append([k.id, f"{rec.offers[k.offer].by} has withdrawn it", None])
                continue
            self.has[k.group, k.item] += k.quantity
            if rec.offers[k.offer].open:
                self.left[k.offer] -= k.quantity
            if k.item == "heated_shelter":
                self.homes.add((k.offer, k.group))
        used = defaultdict(int)
        for k in locks:
            if k.delivered or rec.offers[k.offer].open:
                used[k.offer] += k.quantity
        for id in sorted(used):                             # also for a withdrawn pledge: what it delivered still counts
            if used[id] > rec.offers[id].quantity:
                self.plan.alerts.append(f"{id}: {used[id] - rec.offers[id].quantity} more is promised than it has")
                self.left[id] = 0
        for group, item in sorted(self.has):
            over = self.has[group, item] - rec.groups[group].confirmed.get(item, 0)
            if over > 0:
                self.plan.alerts.append(f"{group}: {over} {item} more is promised than confirmed")
        self.want = self._wants()

    def _wants(self):
        out, have = defaultdict(list), dict(self.has)
        for x in sorted(lines(self.rec, self.hour, self.coldest), key=lambda x: not x.vulnerable):     # what is locked covers them first
            key, exposure = (x.group, x.item), self.groups[x.group].exposure
            got = min(have.get(key, 0), x.quantity)
            have[key] = have.get(key, 0) - got
            if got < x.quantity:
                weight = R.OVERDUE_SHARE if x.hours_left <= 0 and exposure in R.COLD_PLACES else R.SHARE[exposure]
                if x.item == "blankets" and self.has[x.group, "heated_shelter"]:
                    weight *= R.SHELTER_COMING
                out[x.item].append([x, x.quantity - got, got, weight])
        for rows in out.values():
            rows.sort(key=lambda r: (r[0].tier, r[0].hours_left, self.groups[r[0].group].since, r[0].group, not r[0].vulnerable))
        return out

    def reach(self, offer, group):
        """km is only an order here: 0 in the same village, 1 elsewhere."""
        key = offer.id, group.id
        if key not in self.seen:
            self.seen[key] = Reach(True, km=int(offer.place != group.place))
        return self.seen[key]

    def path(self, offer, group):
        return None

    def give(self, offer, x, units, instead_of=None):
        super().give(offer, x, units, instead_of)
        s = next(s for s in self.plan.suggest if (s.offer, s.group) == (offer, x.group))
        s.about = ""                                        # we know nothing about how long it takes
        s.notes = ["in another village: they have to travel"] * (s.item == "heated_shelter" and self.seen[offer, x.group].km > 0)

    def shares(self, item):
        """As in solve.py, but rounding never leaves a group with nothing: it gets one unit from whoever has the most for their claim.
        Not taken: what vulnerable people outdoors get first. Not given: warmth for people who are already warm."""
        out, claim, first, waits = super().shares(item), defaultdict(float), defaultdict(int), {}
        for x, missing, _, weight in self.want[item]:
            claim[x.group] = weight * self.groups[x.group].people
            first[x.group] += missing if self.wave(x) == 0 else 0
            waits.setdefault(x.group, self.wave(x) == 2)
        for group, warm in waits.items():               # most urgent first
            givers = [g for g in out if out[g] - max(first[g], 1 - self.has[g, item]) >= 1 and g != group]
            if not warm and not out[group] and not self.has[group, item] and givers:
                giver = max(givers, key=lambda g: (out[g] / claim[g], g))
                out[giver] -= 1
                out[group] = 1
        return out

    def shelter(self):
        """A family goes together. 13 beds or more may be spread over several places, as few as possible."""
        rows = defaultdict(list)
        for x, n, *_ in self.want["heated_shelter"]:
            rows[x.group].append((x, n))
        for group, found in rows.items():
            x, missing = found[0][0], sum(n for _, n in found)
            together = self.groups[group].confirmed["heated_shelter"] < R.MAY_SPLIT_FROM
            while missing:
                ways = sorted(self.options(x), key=lambda o: ((o, group) not in self.homes, self.seen[o, group].km, self.left[o], o))
                id = next((o for o in ways if self.left[o] >= missing), None)
                if not id and together:
                    if ways:
                        self.plan.alerts.append(f"{group}: no place has {missing} beds together, the largest has {max(self.left[o] for o in ways)}. "
                                                "Ask if they agree to split")
                    break
                if not ways:
                    break
                id = id or max(ways, key=lambda o: self.left[o])
                n = min(missing, self.left[id])
                self.give(id, x, n)
                missing -= n

    def move(self):
        pass

    def redirect(self):
        pass

    def shortages(self):
        for rows in self.want.values():
            for group in dict.fromkeys(r[0].group for r in rows):
                mine = [r for r in rows if r[0].group == group]
                x = mine[0][0]
                n = sum(r[1] for r in mine) - self.planned[group, x.item]
                if n:
                    self.plan.short.append({"group": group, "item": x.item, "missing": n, "tier": x.tier, "hours_left": x.hours_left, "worst": x.why})
        self.plan.short.sort(key=lambda r: (r["tier"], r["hours_left"], r["group"], r["item"]))


def solve_confirmed(groups, offers, locks, hour, celsius):
    """groups: records.Group with `confirmed` and `size`. offers: records.Offer, open=False if withdrawn, quantity as first pledged.
    celsius: lowest temperature expected at the hub."""
    _check(groups, offers, locks)
    rec = SimpleNamespace(groups={g.id: g for g in groups}, offers={o.id: replace(o, until=float("inf")) for o in offers})
    return solve(rec, locks, None, hour, lambda place: celsius, job=Confirmed)
