"""Segment 3: who comes first. Same facts, same order, and every place in the list can be explained in one line.

Each need becomes up to two lines, vulnerable people and the others, so one infant neither lifts 29 adults nor gets lost among them."""
import math
from dataclasses import dataclass

import rules as R
from records import needs


@dataclass
class Line:
    group: str
    item: str
    people: int
    quantity: int
    vulnerable: bool
    asked: bool
    tier: int
    hours_left: float
    why: str


def tier(item, exposure, vulnerable, celsius):
    """1 cold can harm them tonight, 2 basic need, 3 comfort."""
    warmth, exposed = R.ITEMS[item]["warmth"], exposure in ("outdoors", "vehicle_no_heat")
    if exposed and (vulnerable or warmth and celsius <= 0):
        return 1
    return 3 if warmth and exposure in ("heated_indoor", "vehicle_heated") else 2


def hours_left(item, exposure, vulnerable, celsius, waited):
    """Hours until harm is likely. Below zero means overdue, so waiting always counts."""
    base = R.WARMTH_HOURS[exposure][0 if celsius > 0 else 1 if celsius >= -5 else 2] if R.ITEMS[item]["warmth"] else R.FOOD_HOURS[exposure]
    return base / (R.VULNERABLE_DIVISOR if vulnerable else 1) - math.floor(waited * 2) / 2      # half-hour steps: no jitter


def lines(records, hour, coldest):
    """All open needs, most urgent first. coldest(place) = lowest forecast temperature there in the next hours."""
    out = []
    for g in records.groups.values():
        kinds = sorted(g.vulnerable & R.VULNERABLE)
        weak = min(g.people, R.PEOPLE_PER_KIND * len(kinds) if g.weak is None else max(g.weak, len(kinds)))
        who = " and ".join(kinds) or f"{weak} vulnerable"
        for item, people, quantity, asked in needs(g):
            for count, vulnerable in ((weak, True), (people - weak, False)):
                if not count:
                    continue
                celsius = coldest(g.place)
                left = hours_left(item, g.exposure, vulnerable, celsius, hour - g.since)
                t = tier(item, g.exposure, vulnerable, celsius)
                why = f"{g.exposure.replace('_', ' ')}, {round(celsius)} C" + (f", {who}" if vulnerable else "") \
                    + f", waiting {hour - g.since:.1f} h, " + (f"harm likely in {left:g} h" if left > 0 else f"overdue by {-left:g} h" if left else "harm likely now")
                first = min(quantity, math.ceil(weak * R.ITEMS[item]["each"])) if weak < g.people else quantity
                out.append(Line(g.id, item, count, first if vulnerable else quantity - first, vulnerable, asked, t, left, why))
    groups = records.groups
    # asked-for needs before ones we only assume, then whoever has waited longest. Size and loud words play no part
    return sorted(out, key=lambda x: (x.tier, x.hours_left, not x.asked, groups[x.group].since, x.group, x.item, not x.vulnerable))
