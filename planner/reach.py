"""Segment 4: can this offer get to this group in time, and how sure are we?

Built only on what was reported. Times are ranges, never one number, and never decide who comes first (priority.py does).
They start coarse and get better: Amazon Location's normal times, then tonight's real trips, the driver's own estimate
and where the driver's phone is."""
import bisect
import math
from collections import Counter
from dataclasses import dataclass, field
from statistics import median

import rules as R


@dataclass
class Reach:
    ok: bool
    low: float = 0                          # hours from now until it is there
    high: float = 0
    km: float = 0
    risk: int = 0                           # 0 = nothing speaks against it. Matching takes the lowest first
    call_first: bool = False                # nobody may set out before someone has asked the group where it is
    notes: list = field(default_factory=list)       # for the coordinator. If not ok: why not
    trips: int = 0                          # real trips behind the estimate

    @property
    def about(self):
        basis = f"from {self.trips} trip{'s' * (self.trips > 1)} tonight" if self.trips else "estimate only"
        return f"{band(self.low, self.high)}, {basis}"


def band(low, high):
    """Coarse on purpose."""
    def h(x):
        return f"{x:.0f}" if x >= 2 else f"{round(x * 2) / 2:g}"
    if high <= 1:
        return "under 1 h"
    return f"{h(low)} to {h(math.ceil(high * 2) / 2)} h" if low >= 0.25 else f"up to {h(math.ceil(high * 2) / 2)} h"


def spans(a_km, b_km):
    """[(stretch, kilometres on it)], in driving order."""
    low, high, out = min(a_km, b_km), max(a_km, b_km), []
    for i, (a, b) in enumerate(R.STRETCHES):
        km = min(high, R.KM[b]) - max(low, R.KM[a])
        if km > 0.02:
            out.append((i, km))
    return out if a_km <= b_km else out[::-1]


def km_of(lat, lon):
    """Kilometre on the road nearest to a phone's position, or None if it is not near the road."""
    points, best = sorted((R.KM[p], at) for p, at in R.AT.items()), (math.inf, None)
    east = 111.2 * math.cos(math.radians(lat))
    for (k1, (la1, lo1)), (k2, (la2, lo2)) in zip(points, points[1:]):
        ax, ay, bx, by = (lo1 - lon) * east, (la1 - lat) * 111.2, (lo2 - lon) * east, (la2 - lat) * 111.2
        dx, dy = bx - ax, by - ay
        t = min(1, max(0, -(ax * dx + ay * dy) / (dx * dx + dy * dy)))
        best = min(best, (math.hypot(ax + t * dx, ay + t * dy), k1 + t * (k2 - k1)))
    return best[1] if best[0] <= R.PING_OFF_ROAD_KM else None


@dataclass
class Trip:
    id: str
    to_km: float
    left: float
    points: list                            # [(hour, km)] from the first tap to the last
    expected: tuple                         # (earliest, latest hour) as promised when it left
    driver_h: float | None = None
    arrived: float | None = None
    failed: float | None = None


class Roads:
    """What we know about the road tonight. `reports` is Records.roads: {"kangan to gund": [(hour, says), ...]}"""

    def __init__(self, reports, minutes=R.NORMAL_MINUTES):
        self.reports, self.minutes, self.trips = reports, minutes, {}

    def state(self, i, hour):
        """(latest report, its age). (None, None) if there is none."""
        past = [r for r in self.reports.get(" to ".join(R.STRETCHES[i]), ()) if r[0] <= hour]
        return (past[-1][1], hour - past[-1][0]) if past else (None, None)

    # ------------------------------------------------------------ what drivers tell us
    def left(self, trip, hour, from_place, to_place, driver_h=None):
        """The driver tapped "left". driver_h: their own answer to "how long will it take?" """
        if trip in self.trips:                  # tapped twice
            return self.trips[trip]
        a, b = R.KM[from_place], R.KM[to_place]
        low, high, *_ = self.drive(a, b, hour)
        if low is None:                         # through a road reported closed: they may know better. On foot at worst
            low, high = 0, abs(a - b) / R.ON_FOOT["closed"]
        if driver_h:                            # drivers know the road but are often hopeful: believe the later end of the two
            low, high = (low + driver_h * R.DRIVER_RANGE[0]) / 2, max(high, driver_h * R.DRIVER_RANGE[1])
        self.trips[trip] = Trip(trip, b, hour, [(hour, a)], (hour + low, hour + high), driver_h)
        return self.trips[trip]

    def seen(self, trip, hour, lat, lon):
        """The driver's phone shared its position. Ignored if it is off the road, has hardly moved, or nobody could have got
        there so fast. Positions may arrive late and in any order."""
        t, km = self.trips.get(trip), km_of(lat, lon)
        if not t or km is None or t.arrived or t.failed or hour <= t.left:
            return
        if abs(km - t.to_km) < R.PING_STEP_KM and abs(t.points[0][1] - t.to_km) > 2 * R.PING_STEP_KM and self._possible(t.points[-1], (hour, km)):
            return self.arrived(trip, hour)     # they are there and forgot to tap
        i = bisect.bisect(t.points, (hour, km))
        if all(abs(km - p[1]) >= R.PING_STEP_KM for p in t.points[i - 1:i + 1]) and self._possible(t.points[i - 1], (hour, km)):
            t.points.insert(i, (hour, km))

    def _normal_h(self, a_km, b_km):
        return sum(km / self._length(i) * self.minutes[i] / 60 for i, km in spans(a_km, b_km))

    def _possible(self, a, b):
        return b[0] - a[0] >= R.TOO_FAST * self._normal_h(a[1], b[1])

    def arrived(self, trip, hour):
        t = self.trips.get(trip)
        if t and t.arrived is None and t.failed is None and hour >= t.points[-1][0]:
            t.arrived = hour
            t.points.append((hour, t.to_km))

    def gave_up(self, trip, hour):
        """The trip did not work out. What was learned on the way still counts."""
        if trip in self.trips and self.trips[trip].arrived is None:
            self.trips[trip].failed = hour

    def slowdowns(self, i, hour):
        """How many times longer than normal this stretch took on recent trips. One number per trip.
        Trips from before the latest change in the road's state no longer count."""
        history, changed = self.reports.get(" to ".join(R.STRETCHES[i]), ()), -math.inf
        for (_, before), (at, after) in zip(history, history[1:]):
            if before != after and at <= hour:
                changed = at
        out = []
        for t in self.trips.values():
            real = normal = 0
            for (h1, k1), (h2, k2) in zip(t.points, t.points[1:]):
                if h2 > hour or h2 < hour - R.TRIPS_COUNT_FOR_H or h1 < changed:
                    continue
                parts = {j: km / self._length(j) * self.minutes[j] / 60 for j, km in spans(k1, k2)}
                if i in parts:
                    normal += parts[i]
                    real += (h2 - h1) * parts[i] / sum(parts.values())
            if normal > 1 / 60 and real >= R.TOO_FAST * normal:     # faster than possible: Left was tapped late
                out.append(min(R.SLOWEST, real / normal))
        return out

    # ------------------------------------------------------------ how long it takes
    @staticmethod
    def _length(i):
        return R.KM[R.STRETCHES[i][1]] - R.KM[R.STRETCHES[i][0]]

    def drive(self, a_km, b_km, hour, chains=True):
        """(earliest hours, latest hours, risk, notes, trips behind it). Earliest is None if there is no way through."""
        low = high = risk = 0
        notes, trips, walk = [], [], 0
        for i, km in spans(a_km, b_km):
            name, (says, age) = " to ".join(p.title() for p in R.STRETCHES[i]), self.state(i, hour)
            if says in R.ON_FOOT:
                walk += km
                if walk > R.ON_FOOT_MAX_KM:                     # all of it together, not each stretch
                    return None, None, 9, [f"{name} is {says}"], 0
                low, high, risk = low + km / R.ON_FOOT[says], high + 2 * km / R.ON_FOOT[says], risk + 3
                notes.append(f"{name} is {says}: {km:.0f} km on foot")
                continue
            old = says is None or age > R.NEWS_IS_OLD_H
            slow_low, slow_high = R.OPEN if says == "open" else R.SNOW[i]
            if old:                                             # could be anything from clear to very slow
                slow_low, slow_high = 1, R.SNOW[i][1]
            real = self.slowdowns(i, hour)
            if real:        # real trips pull the range towards them. The middle one, so a single forgotten tap does little.
                share, middle = R.GUESS_COUNTS_AS + len(real), median(real)     # drivers differ, so it never gets very narrow
                slow_low = (R.GUESS_COUNTS_AS * slow_low + len(real) * middle * R.TRIPS_DIFFER[0]) / share
                slow_high = (R.GUESS_COUNTS_AS * slow_high + len(real) * middle * R.TRIPS_DIFFER[1]) / share
            elif old:
                risk += 1
                notes.append(f"{name}: " + ("no road news" if says is None else f"road news is {age:.0f} h old"))
            trips.append(len(real))
            normal = km / self._length(i) * self.minutes[i] / 60
            low, high = low + normal * slow_low, high + normal * slow_high
            if says == "one_way":
                low, high = low + R.ONE_WAY_WAIT_H[0], high + R.ONE_WAY_WAIT_H[1]
                notes.append(f"{name}: one way at a time")
            if says == "chains_only" and not chains:
                risk += 2
                notes.append(f"{name}: 4x4 or chains only, ask the driver")
        return low, high, risk, notes, min(trips, default=0)

    def expect(self, trip, hour):
        """For a trip under way: (earliest, latest hour of arrival, notes). The phone's position beats the promise."""
        t, notes = self.trips[trip], []
        (at, km), (early, late) = t.points[-1], t.expected
        ours = self.drive(t.points[0][1], t.to_km, t.left)
        if t.driver_h and ours[0] is not None and not ours[0] / 1.5 <= t.driver_h <= ours[1] * 1.5:
            notes.append(f"driver says {t.driver_h:g} h, we expected {band(*ours[:2])}: ask why")
        if len(t.points) > 1 and not t.arrived:
            low, high, *_ = self.drive(km, t.to_km, at)
            if low is None:
                notes.append("the road ahead is reported closed: call the driver")
            else:
                early, late = at + low, at + high
        if t.arrived or t.failed:
            return t.arrived or t.failed, t.arrived or t.failed, []
        if hour > late:
            notes.append("overdue: call the driver")
        return max(early, hour), max(late, hour), notes


def main_place(records):
    """Where most groups are. Stands in for a group that has not said where it is, until someone has asked."""
    places = Counter(g.place for g in records.groups.values() if g.place and g.open)
    return max(sorted(places), key=places.get) if places else None


def reach(offer, group, roads, hour, oclock=None, fallback=None, refused=frozenset()):
    """oclock: time of day at `hour`, for givers who only drive by day. refused: {(offer id, group id)} that can never work."""
    def no(why):
        return Reach(False, notes=[why])
    place = group.place or fallback
    if not place:
        return no("nobody knows where they are")
    if not offer.open or offer.quantity < 1:
        return no("the offer is gone")
    if (offer.id, group.id) in refused:
        return no("already refused")
    shelter = offer.item == "heated_shelter"
    if shelter and group.situation and group.exposure in ("heated_indoor", "vehicle_heated"):
        return no("they are warm where they are")
    a, b = R.KM[offer.place], R.KM[place]
    low, high, risk, notes, trips = roads.drive(a, b, hour, offer.kind in R.HAS_CHAINS or shelter)
    if low is None:
        return no(notes[0])
    if offer.condition == "only if the road is open" and any(roads.state(i, hour)[0] in R.ON_FOOT for i, _ in spans(a, b)):
        return no("the giver only goes if the road is open")
    low, high = low + R.HANDLING_H[0], high + R.HANDLING_H[1]
    if offer.condition == "only in daylight" and oclock is not None and not R.DAYLIGHT[0] <= oclock < R.DAYLIGHT[1]:
        wait = (R.DAYLIGHT[0] - oclock) % 24
        low, high = low + wait, high + wait
        notes.append("sets out in the morning")
    elif offer.condition and offer.condition not in ("only in daylight", "only if the road is open"):
        notes.append(f"giver says: {offer.condition}")
    if hour + low >= offer.until:
        return no("it would be too late")
    if hour + high >= offer.until:
        risk += 2
        notes.append("may be too late")
    if not offer.confirmed:
        risk += 2
        notes.append("the owner has not confirmed this offer")
    if not group.place:
        risk += 1
        notes.append("place not known: call them before anyone sets out")
    return Reach(True, low, high, abs(a - b), risk, not group.place, notes, trips)
