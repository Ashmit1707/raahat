"""Segment 6: a second opinion on every plan. Counts again from the records instead of trusting solve.py.

Suggestions that break a rule are taken out and reported in plan.alerts, so nobody is shown an unsafe one."""
from collections import Counter

import rules as R

UNDER_WAY = ("asked", "approved", "left")


def problems(plan, records, ledger, roads, hour):
    """[(suggestion or None, what is wrong)]"""
    out, off, promised, to_group = [], {id for id, *_ in plan.cancel}, Counter(), Counter()
    for id in off:
        t = ledger.trips.get(id)
        o, g = (records.offers.get(t.offer), records.groups.get(t.group)) if t else (None, None)
        if not t or t.status not in UNDER_WAY:
            out.append((None, f"{id} is called off but is not under way"))
        elif o and g and t.status == "left" and g.open and t.group not in ledger.not_found \
                and not (t.item == "heated_shelter" and (ledger.shut(o, hour) or ledger.balance(o) < 0)):
            out.append((None, f"{id} has left and must not be touched"))
    for s in plan.suggest:
        o, g = records.offers.get(s.offer), records.groups.get(s.group)
        if not o or not g:
            out.append((s, "unknown offer or group"))
            continue
        promised[o.id] += s.quantity
        to_group[g.id, s.item] += s.quantity
        people = max(g.size or 0, ledger.at_least.get(g.id, 0)) or R.SIZE_IF_NOT_SAID
        most = people * {"blankets": 2, "water": 1.5, "meals": 1, "heated_shelter": 1}[s.item] + 1
        size_said = g.size or ledger.at_least.get(g.id) or ledger.inside(g.id)
        if s.item == "heated_shelter" and not size_said:
            most = R.MAY_SPLIT_FROM - 1                     # room for the largest family, see solve.places
        coming = sum(t.quantity for t in ledger.trips.values()
                     if t.group == g.id and t.item == s.item and t.id not in off and t.status in UNDER_WAY)
        if s.item in ("blankets", "water"):                 # what they already have. Meals are eaten
            coming += sum(t.got - sum(n for _, n in t.came_back) for t in ledger.trips.values()
                          if t.group == g.id and t.item == s.item and t.status == "delivered")
        low, high = sorted((R.KM[o.place], R.KM[g.place])) if g.place else (0, 0)
        walk = sum(max(0, min(high, R.KM[b]) - max(low, R.KM[a])) for i, (a, b) in enumerate(R.STRETCHES) if roads.state(i, hour)[0] in R.ON_FOOT)
        closed = walk > R.ON_FOOT_MAX_KM
        taken = ledger.trips.get(s.instead_of)
        for wrong, why in (
                (type(s.quantity) is not int or s.quantity < 1, "the quantity is not a whole number above 0"),
                (o.item != s.item, "the offer is something else"),
                (not o.open or o.until <= hour, "the offer is gone"),
                (not g.open, "the group has left"),
                (g.situation in R.WHOLE_GROUP, "the whole group is in danger: this is for 112"),
                (closed, "the road in between is closed"),
                (to_group[g.id, s.item] + coming > most, "more than the group needs"),
                (s.item == "heated_shelter" and people < R.MAY_SPLIT_FROM and s.quantity < people - ledger.inside(g.id),
                 "a family would be split"),
                (s.item == "heated_shelter" and not size_said and s.quantity < R.MAY_SPLIT_FROM - 1 and not s.call_first,
                 "their number is a guess, and nobody is told to ask"),
                (not g.place and not s.call_first, "nobody knows where they are, and nobody is told to call"),
                (g.says_left and not s.call_first, "they may have left, and nobody is told to call"),
                (s.instead_of and (not taken or taken.status == "left" or taken.tier <= s.tier or s.instead_of not in off
                                   or taken.group in records.groups and R.SHARE[records.groups[taken.group].exposure] > R.SHARE[g.exposure]),
                 "taken from someone it must not be taken from")):
            if wrong:
                out.append((s, why))
    for id, o in records.offers.items():
        waiting = any(t.offer == id and t.id not in off and t.status in ("asked", "approved") for t in ledger.trips.values())
        if waiting and o.open and not ledger.bad(o) and ledger.balance(o, off) < 0:
            out.append((None, f"{id} has less than was promised"))
    for id, n in promised.items():
        if n > ledger.free(records.offers[id], off):
            out += [(s, "more is promised than the giver has") for s in plan.suggest if s.offer == id]
    return out


def checked(plan, records, ledger, roads, hour):
    """The same plan without what is wrong in it."""
    alerts = []
    while True:         # again after each repair: a promise that is put back needs its goods
        found = problems(plan, records, ledger, roads, hour)
        new = [f"{s.quantity} {s.item}, {s.offer} to {s.group}: {why}" if s else why for s, why in found]
        bad = {id(s) for s, _ in found if s}
        for_nothing = {s.instead_of for s in plan.suggest if id(s) in bad} - {None}     # then leave the first promise alone
        protected = {why.split()[0] for s, why in found if not s}
        cancel = [c for c in plan.cancel if c[0] not in for_nothing | protected]
        alerts += [a for a in new if a not in alerts]
        if not bad and len(cancel) == len(plan.cancel):
            break
        plan.cancel, plan.suggest = cancel, [s for s in plan.suggest if id(s) not in bad]
    plan.alerts = alerts
    return plan
