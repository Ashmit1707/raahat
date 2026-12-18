"""Our own optimiser, in plain Python with nothing to install. Same rules, sharing and checks as solve.py.

It starts from the greedy plan, takes back the goods of a few groups that compete for the same offers, shares them out again,
and keeps the result if it is worth more. Repeated a fixed number of times, so the same input gives the same plan.

What a plan is worth, most important first:
  1. units for vulnerable people in the cold, then for everybody else, then second blankets and people who are warm
  2. within each of these, shares by urgency: every further unit for the same people is worth less (as in solve.py)
  3. safe trips rather than risky ones, few trips, stock that runs out soon, short ways"""
import heapq
import math
import random
from collections import defaultdict

import rules as R
from solve import Job, solve

WAVE = (20000, 10000, 0)                # what one unit is worth in each of the three waves, plus up to SHARE_VALUE
SHARE_VALUE = 9000
RISK_COST, RISK_MOST = 1500, 8000       # per unit and point of risk. Never more than an ordinary unit is worth
TRIP_COST, KM_COST = 3000, 5
TRIES = 300
TOGETHER = 5                            # at most this many groups are shared out again at a time


class ImproveJob(Job):
    def __init__(self, *args):
        super().__init__(*args)
        self.gain = []                  # (item, worth of the greedy plan, worth of this one, proven best?)

    def goods(self, item):
        rows = self.want[item]
        first, ways = {}, {}
        for x, *_ in rows:
            if x.group not in first:
                first[x.group], ways[x.group] = x, self.options(x)
        if not any(ways.values()):
            return
        start, steps = self._greedy(item), self._steps(item)
        need = {g: sum(n for n, _ in s) for g, s in steps.items()}
        arcs = {}                       # (offer, group): (most, least, cost per unit)
        for g, offers in ways.items():
            for o in offers:
                most, least = min(self.left[o], need[g]), self._least(o, g)
                if most >= least:
                    arcs[o, g] = most, least, self._cost(o, g)
        if not arcs:
            return
        greedy = self._worth(start, steps)
        best, worth, proven = start, greedy, False
        for method in self.methods(arcs):
            found, sure = method(arcs, steps, best)
            if (w := self._worth(found, steps)) > worth:
                best, worth = found, w
            proven |= sure
        self.gain.append((item, greedy, worth, proven))
        place = {g: n for n, g in enumerate(first)}
        for (o, g), n in sorted(best.items(), key=lambda k: (place[k[0][1]], k[0][0])):
            self.give(o, first[g], n)

    def methods(self, arcs):
        return [lambda arcs, steps, start: (improve(self.left, steps, arcs, start), False)]

    def _greedy(self, item):
        """What solve.py would do: {(offer, group): units}. Leaves no trace."""
        before = self.save()
        super().goods(item)
        out = {k: n for k, n in self.given.items() if n and self.rec.offers[k[0]].item == item}
        self.restore(before)
        return out

    def _steps(self, item):
        """{group: [(units, worth of each), ...]}, best first. The falling worth is what makes everybody get something."""
        rows = self.want[item]
        top, out = max(w * x.people / (has + 1) for x, _, has, w in rows), defaultdict(list)
        for x, missing, has, weight in rows:
            wave, done = self.wave(x), 0
            while done < missing:                           # 1, 1, 1, 2, 3, 4 ... units: few steps, close to exact
                n = min(missing - done, max(1, (has + done) // 3))
                middle = has + done + (n + 1) / 2
                out[x.group].append((n, WAVE[wave] + round(SHARE_VALUE * weight * x.people / middle / top)))
                done += n
        for s in out.values():
            s.sort(key=lambda p: -p[1])
        return out

    def _least(self, o, g):
        """The smallest load worth a trip."""
        return 1 if self.seen[o, g].km <= R.TINY_KM else math.ceil(R.TINY * self.groups[g].people)

    def _cost(self, o, g):
        r, lasts = self.seen[o, g], self.rec.offers[o].until - self.hour
        return min(RISK_MOST, RISK_COST * r.risk) + round(KM_COST * r.km + 10 * min(24, lasts))

    def _worth(self, plan, steps):
        got, total = defaultdict(int), 0
        for (o, g), n in plan.items():
            got[g] += n
            total -= self._cost(o, g) * n + TRIP_COST
        return total + sum(value_of(steps[g], n) for g, n in got.items())


def value_of(steps, units):
    total = 0
    for size, value in steps:
        if units <= size:
            return total + value * units
        total += value * size
        units -= size
    return total


def improve(stock, steps, arcs, start):
    """stock: {offer: units}. steps: {group: [(units, worth of each)]}. arcs: {(offer, group): (most, least, cost per unit)}.
    start: a plan {(offer, group): units}. Returns a plan that is worth at least as much."""
    rng = random.Random(1)
    ways, users = defaultdict(list), defaultdict(list)
    for (o, g), (_, least, cost) in arcs.items():
        ways[g].append((cost, o, least))
        users[o].append(g)
    for w in ways.values():
        w.sort()
    groups = sorted(ways)
    need = {g: sum(n for n, _ in steps[g]) for g in groups}
    room, trips = {o: stock[o] for o in users}, {g: {} for g in groups}        # trips: {group: {offer: units}}
    cost_of = {k: a[2] for k, a in arcs.items()}

    def worth(g):
        mine = trips[g]
        return value_of(steps[g], sum(mine.values())) - sum(cost_of[o, g] * n + TRIP_COST for o, n in mine.items()) if mine else 0

    def useful(g, here, cost):
        """How many more units are worth more than they cost."""
        step, units, n = here[0], 0, here[1]
        while steps[g][step][1] > cost:
            units, step = units + n, step + 1
            if step == len(steps[g]):
                break
            n = steps[g][step][0]
        return units

    def share_out(some, wild):
        """Unit by unit to whoever gains most after the cost of getting it there, using a trip that is planned anyway if there is one."""
        heap, at = [], {}
        for g in some:
            at[g] = [0, steps[g][0][0], 0]                  # step, units left in it, units so far
            heap.append((-steps[g][0][1], g))
        heapq.heapify(heap)
        while heap:
            minus, g = heapq.heappop(heap)
            here, mine = at[g], trips[g]
            worth_each = steps[g][here[0]][1]
            cheapest = next((c for c, o, least in ways[g] if room[o] >= (1 if o in mine else least)), None)
            if cheapest is None:
                continue
            if worth_each - cheapest < -minus:              # costs more than it seemed: wait for its turn
                heapq.heappush(heap, (cheapest - worth_each, g))
                continue
            load, best = 0, None
            for o in mine:
                if room[o] and cost_of[o, g] < worth_each and (best is None or cost_of[o, g] < cost_of[best, g]):
                    best = o
            if best is not None:
                load = min(here[1], room[best])
            else:
                score = math.inf
                for cost, o, least in ways[g]:
                    if cost >= min(score, worth_each):
                        break                               # sorted by cost: nothing after this can be better
                    if o in mine or room[o] < least:
                        continue
                    units = min(room[o], max(least, useful(g, here, cost)))
                    if units > need[g] - here[2]:
                        continue
                    gain = value_of(steps[g], here[2] + units) - value_of(steps[g], here[2]) - cost * units - TRIP_COST
                    s = cost + TRIP_COST / units
                    if wild:
                        s *= rng.uniform(1, 1.5)
                    if gain > 0 and s < score:
                        best, score, smallest = o, s, least
                if best is None:
                    continue
                load = max(smallest, min(here[1], room[best]))
            mine[best] = mine.get(best, 0) + load
            room[best] -= load
            here[2] += load
            while load:                                     # move on through the steps
                n = min(load, here[1])
                load -= n
                here[1] -= n
                if not here[1]:
                    here[0] += 1
                    if here[0] == len(steps[g]):
                        break
                    here[1] = steps[g][here[0]][0]
            if here[0] < len(steps[g]):
                heapq.heappush(heap, (-steps[g][here[0]][1], g))

    def clear(some):
        for g in some:
            for o, n in trips[g].items():
                room[o] += n
            trips[g] = {}

    def attempt(some, wild):
        old = {g: trips[g] for g in some}
        before = sum(map(worth, some))
        clear(some)
        share_out(some, wild)
        if sum(map(worth, some)) < before:
            clear(some)
            for g, mine in old.items():
                trips[g] = mine
                for o, n in mine.items():
                    room[o] -= n

    for (o, g), n in start.items():
        if (o, g) in arcs:
            trips[g][o] = n
            room[o] -= n
    attempt(groups, False)
    for _ in range(TRIES if len(groups) > 1 or len(arcs) > 1 else 0):
        g = rng.choice(groups)
        some, offers = {g}, [o for _, o, _ in ways[g]]
        size = min(len(groups), rng.randint(1, TOGETHER))
        for _ in range(3 * size):
            if len(some) >= size:
                break
            some.add(rng.choice(users[rng.choice(offers)]))
        attempt(sorted(some), rng.random() < .7)
    return {(o, g): n for g in groups for o, n in trips[g].items()}


def solve_improved(records, ledger, roads, hour, coldest, oclock=None):
    """Same arguments and same kind of plan as solve.solve."""
    return solve(records, ledger, roads, hour, coldest, oclock, ImproveJob)
