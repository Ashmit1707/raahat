"""What was promised and what became of it. Everything else (stock left, who is covered, who is under cover) is counted from here.

A trip is asked -> approved -> left -> delivered | sheltered | failed | lost | cancelled. It never goes back a step, however late or often
an event arrives. Goods of a trip that is called off on the road are "turning back" first: they are not with the giver yet.
Whoever leaves a shelter, or sees it close, has "moved out"."""
import math
from dataclasses import dataclass, field, replace
from types import SimpleNamespace

import rules as R
from reach import Roads

ACTIVE = {"asked", "approved", "left"}


@dataclass
class Trip:
    id: str
    offer: str
    group: str
    item: str
    quantity: int
    tier: int
    asked: float
    status: str = "asked"
    loaded: float | None = None             # hour the goods left the giver's stock
    ended: float | None = None
    got: int = 0                            # what really arrived, or how many moved in
    came_back: list = field(default_factory=list)      # [(hour, units)] lent goods that are with the giver again
    set_out: float | None = None
    back_at: float | None = None
    path: tuple | None = None               # (from, to) in km


class Ledger:
    def __init__(self):
        self.trips, self.seen = {}, set()
        self.level = {}                     # shelter -> (hour, free places) as the shelter told us
        self.bad_offers, self.stay_put = {}, {}     # offer or group -> hour. Until there is newer news from them
        self.refused, self.rejected = set(), []
        self.rest = {}                      # offer, or (offer, group) -> do not use before this hour
        self.blocked = []                   # (from km, to km, until hour): a trip had to turn round there
        self.let_down = {}                  # (group, item) -> hour a promise was broken
        self.not_found = {}                 # group -> hour nobody was there
        self.at_least = {}                  # group -> people, learned when a shelter was too small

    def ask(self, trip):
        self.trips.setdefault(trip.id, trip)        # the same request sent again must not start it all over

    def active(self):
        return [t for t in self.trips.values() if t.status in ACTIVE]

    # ------------------------------------------------------------ what came of it
    def apply(self, e):
        """e: {id, hour, type, receipt, quantity?, reason?, free?}. Returns the trip, or None if there is nothing new."""
        t, kind, hour = self.trips.get(e.get("receipt")), e.get("type"), e.get("hour")
        number = {"delivered": "quantity", "sheltered": "quantity", "returned": "quantity", "shelter_full": "free"}.get(kind)
        if not t or e.get("id") in self.seen:
            return None
        if type(hour) not in (int, float) or number and (type(e.get(number)) is not int or e[number] < 0):
            if e not in self.rejected:
                self.rejected.append(e)                 # may be sent again, corrected, under the same id
            return None
        self.seen.add(e["id"])
        if kind == "returned":                      # lent goods are back with the giver
            return self._returned(t, e["quantity"], hour)
        called_off = t.status in ("cancelled", "turning back")
        if t.status not in ACTIVE and not (called_off and kind in ("delivered", "sheltered")):
            return None                             # late news about a trip that is over. But what has arrived, has arrived
        if kind in ("approved", "left", "delivered"):
            t.loaded = hour if t.loaded is None else min(t.loaded, hour)
        if kind == "approved":
            t.status = "approved" if t.status == "asked" else t.status
        elif kind == "left":
            t.status, t.set_out = "left", hour
        elif kind in ("delivered", "sheltered"):
            t.status, t.got, t.ended = kind, e["quantity"], hour
            if kind == "delivered" and t.got < t.quantity:
                self.let_down[t.group, t.item] = hour
        elif kind == "cancelled":
            on_the_road = t.status == "left" and t.item != "heated_shelter"
            t.status, t.ended = "turning back" if on_the_road else "cancelled", hour
            t.back_at = 2 * hour - t.set_out if on_the_road else None       # as long as it took to get this far
        elif kind in ("failed", "shelter_full"):
            t.status, t.ended = "failed", hour
            self.let_down[t.group, t.item] = hour
            self._learn(t, e)
        return t

    def _returned(self, t, units, hour):
        if t.status == "turning back":
            t.status = "cancelled"
        elif t.status in ("delivered", "lost"):
            units = min(units, (t.got or t.quantity) - sum(n for _, n in t.came_back))
            t.came_back.append((hour, units))
        return t

    def _learn(self, t, e):
        """Do not make the same mistake again."""
        hour, why = e["hour"], e.get("reason", "")
        if e["type"] == "shelter_full":
            self.level[t.offer] = (hour, e["free"])
            if e["free"] >= min(t.quantity, R.SIZE_IF_NOT_SAID):    # it had room for what we knew or guessed: so there are more of them
                self.at_least[t.group] = e["free"] + 1
        elif why in R.OFFER_IS_BAD:
            self.bad_offers[t.offer] = hour
        elif why in R.PAIR_IS_BAD:
            self.refused.add((t.offer, t.group))
        elif why in R.STAY_PUT:
            self.stay_put[t.group] = hour
        elif why == "nobody was there":
            self.not_found[t.group] = hour
        elif why in R.ROAD_IS_BAD:
            self.rest[t.offer, t.group] = hour + R.TRY_AGAIN_H
            if t.path:
                self.blocked.append((min(t.path), max(t.path), hour + R.ROAD_AGAIN_H))
        else:                                       # nobody to carry it, got stuck, wrong place
            self.rest[t.offer] = hour + R.TRY_AGAIN_H
        if why in R.GOODS_ARE_LOST:
            t.status = "lost"

    # ------------------------------------------------------------ counted from the trips
    def bad(self, offer):
        """A trip found that this offer is no good, and the giver has not told us anything new since."""
        return offer.id in self.bad_offers and offer.as_of <= self.bad_offers[offer.id]

    def shut(self, offer, hour):
        return not offer.open or self.bad(offer) or offer.until <= hour

    def stays(self, group):
        """They do not want to move, and have not written since that they are in the cold."""
        hour = self.stay_put.get(group.id)
        return hour is not None and not (group.told.get("situation", -math.inf) > hour and group.exposure in R.COLD_PLACES)

    def free(self, offer, without=()):
        """What can still be promised from an offer. `without`: trips about to be called off."""
        return 0 if self.bad(offer) or not offer.open else max(0, self.balance(offer, without))

    def balance(self, offer, without=()):
        """Stock minus promises. Below zero: the giver has less than was promised."""
        hour, n = max((offer.as_of, offer.quantity), self.level.get(offer.id, (-1, 0)), key=lambda x: x[0])
        shelter = offer.item == "heated_shelter"
        for t in self.trips.values():
            if t.offer != offer.id or t.status in ("failed", "cancelled", "moved out") or t.id in without and (shelter or t.status != "left"):
                continue
            taken = t.ended if t.status == "sheltered" else None if shelter else t.loaded
            if taken is None or taken >= hour:      # otherwise the giver's own number already counts it
                n -= t.got if t.status == "sheltered" else t.quantity
            n += sum(units for at, units in t.came_back if at >= hour)
        return n

    def covered(self, group, item, hour, without=()):
        """Units this group has or will get. A meal counts for some hours only."""
        n = 0
        for t in self.trips.values():
            if t.group != group or t.item != item or t.id in without:
                continue
            if t.status in ACTIVE:
                n += t.quantity
            elif t.status == "delivered" and (item != "meals" or hour - t.ended < R.MEAL_LASTS_H):
                n += t.got
        return n

    def inside(self, group):
        return sum(t.got for t in self.trips.values() if t.group == group and t.status == "sheltered")

    def tidy(self, records, hour):
        """People whose shelter closed, or who left it, are no longer inside. Goods that turned round are back. Call before solving."""
        for t in self.trips.values():
            if t.status == "turning back" and hour >= t.back_at:
                t.status = "cancelled"
            if t.status == "sheltered":
                o, g = records.offers.get(t.offer), records.groups.get(t.group)
                if not o or not g:
                    continue
                outside = g.told.get("situation", -math.inf) > t.ended and (g.exposure in R.COLD_PLACES or g.rescue_only)     # they wrote since
                if self.shut(o, hour) or not g.open or outside:
                    t.status = "moved out"
                    if g.open:
                        self.let_down[t.group, t.item] = hour

    def view(self, records):
        """The groups as they are after what we did: some or all under cover, some not where we thought."""
        out = {}
        for id, g in records.groups.items():
            if g.heard <= self.not_found.get(id, -1):       # ask them before sending anything more
                continue
            g, inside = replace(g, size=max(g.size or 0, self.at_least.get(id, 0)) or None), self.inside(id)
            if inside >= g.people:
                g = replace(g, situation="warm_room")
            elif inside:
                g = replace(g, size=g.people - inside)
            out[id] = g
        return SimpleNamespace(groups=out)

    @staticmethod
    def roads(records, **more):
        return Roads(records.roads, **more)
