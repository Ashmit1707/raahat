"""Between the Raahat app's data and confirmed.py. Plain dicts in the app's own field names in and out.

suggest(groups, offers, cancelled, lines, now, celsius) plans ONE incident. It reads no database and no network, and changes nothing.
- groups: {id, needs, people, vulnerable, exposure, place, at}, as the app's Group plus `at`, the time of their first report.
  published_groups() builds them from a published incident, in the same order and with the same ids as groups() in the app's API.
- offers: the pledges for this incident. cancelled: ids of withdrawn pledges. lines: the plan saved now, or None.
- now: ISO time or datetime. celsius: lowest temperature expected at the hub in the next hours, or None.

Answer: {"lines": what to save, "dropped", "reasons", "notes", "alerts", "short", "assumed"}.
Approved, delivered and edited lines stay exactly as they were. Plain proposals are replaced. Undelivered lines of a withdrawn pledge are dropped.
Input we cannot trust raises ValueError. Only two things may be missing, and then `assumed` says so:
- temperature: CELSIUS_IF_UNKNOWN, cold enough that warmth comes first.
- time of the first report: as long ago as the earliest one known in this incident, so that nobody loses their turn."""
import math
from datetime import datetime, timezone

from confirmed import Lock, solve_confirmed
from records import Group, Offer

ITEM = {"blankets": "blankets", "meals": "meals", "shelter": "heated_shelter"}
NAME = {v: k for k, v in ITEM.items()}
SITUATION = {"outdoors": "outside_vehicle", "unheated": "cold_room", "heated": "warm_room"}
COLDEST_FIRST = list(SITUATION)
CELSIUS_IF_UNKNOWN = -7


def published_groups(iid, entry):
    """Groups of one published incident: state["published"][iid]. Same rules as subjects() in reports.ts and groups() in service.py:
    the newest word of each caller counts; between callers the largest figure and the coldest place count."""
    callers = {}
    for r in sorted(entry["draft"]["reports"], key=lambda r: (r["at"], r["id"])):
        said = callers.setdefault(r["subject"], {})
        who = r.get("caller") or r["id"]
        first = said.get(who, r)
        said[who] = {**first, **{k: r[k] for k in ("people", "vulnerable", "exposure")}, "needs": {**first["needs"], **r["needs"]}}
    confirmed = (entry.get("details") or {}).get("groupNeeds")
    out = []
    for i, said in enumerate(callers.values()):
        said = list(said.values())
        needs = {}
        for r in said:
            for k, n in r["needs"].items():
                needs[k] = max(needs.get(k, 0), n)
        out.append({"id": f"{iid}:{i + 1}", "needs": needs if confirmed is None else confirmed[i], "place": said[0]["village"], "at": said[0]["at"],
                    "people": max(r["people"] for r in said), "vulnerable": max(r["vulnerable"] for r in said),
                    "exposure": min((r["exposure"] for r in said), key=COLDEST_FIRST.index)})
    return out


def _time(x):
    """Not a date and time (the demo's calls only say "04:40"): not known."""
    try:
        x = x if isinstance(x, datetime) else datetime.fromisoformat(x)
        return (x if x.tzinfo else x.replace(tzinfo=timezone.utc)).timestamp() / 3600
    except (TypeError, ValueError):
        return None


def _place(x):
    return " ".join(x.lower().split()) if isinstance(x, str) else None


def _read(groups, offers, cancelled, lines, now):
    """The app's rows as engine records. Hours count from now, so a report of two hours ago is at -2."""
    at = [_time(g.get("at")) for g in groups]
    earliest = min([min(t, now) for t in at if t is not None], default=now)
    people = []
    for g, t in zip(groups, at):
        since = min(earliest if t is None else t, now) - now
        if type(g["vulnerable"]) is not int:
            raise ValueError(f"{g['id']}: vulnerable must be a whole number")
        people.append(Group(g["id"], g["id"], since, since, size=g["people"], place=_place(g.get("place")), situation=SITUATION[g["exposure"]],
                            weak=g["vulnerable"], confirmed={ITEM[k]: n for k, n in g["needs"].items()}))
    gone = [o["id"] for o in offers if o["id"] in cancelled or o.get("status") == "cancelled"]
    stock = [Offer(o["id"], [o["id"]], ITEM[o["resource"]], o["qty"], o["qty"], _place(o.get("place")), math.inf, o.get("from") or o["id"], "app", True,
                   open=o["id"] not in gone) for o in offers]
    if any(a["status"] not in ("proposed", "approved", "delivered") for a in lines):
        raise ValueError("a line has an unknown status")
    kept = [a for a in lines if a["status"] != "proposed" or a.get("manual")]
    locks = [Lock(a["id"], a["offerId"], a["groupId"], ITEM[a["resource"]], a["qty"], a["status"] == "delivered") for a in kept]
    return people, stock, kept, locks, [g["id"] for g, t in zip(groups, at) if t is None]


def suggest(groups, offers, cancelled, lines, now, celsius=None):
    hour = _time(now)
    if hour is None:
        raise ValueError("now must be a date and time")
    try:
        people, stock, kept, locks, undated = _read(groups, offers, cancelled, lines or [], hour)
    except (KeyError, TypeError, AttributeError) as e:
        raise ValueError(f"missing or wrong field: {e!r}") from e
    assumed = []
    if type(celsius) not in (int, float) or not math.isfinite(celsius):
        celsius = CELSIUS_IF_UNKNOWN
        assumed.append(f"no forecast: we assume {celsius} C")
    if undated:
        assumed.append("time of first report not known, counted as the earliest one here: " + ", ".join(undated))
    plan = solve_confirmed(people, stock, locks, 0, celsius)
    dropped = [row[0] for row in plan.cancel]
    out = {"lines": [dict(a) for a in kept if a["id"] not in dropped], "dropped": dropped, "reasons": {}, "notes": {}, "assumed": assumed,
           "alerts": [dict(zip(("about", "text"), a.replace("heated_shelter", "shelter").split(": ", 1))) for a in plan.alerts],
           "short": [{"groupId": r["group"], "resource": NAME[r["item"]], "qty": r["missing"], "why": r["worst"]} for r in plan.short]}
    used = {a["id"] for a in kept}
    for s in plan.suggest:                              # most urgent first. The same match keeps its id from one run to the next
        id = base = f"e-{s.offer}-{s.group}-{NAME[s.item]}"
        n = 1
        while id in used:                               # part of this match is already approved, edited or delivered
            n += 1
            id = f"{base}-{n}"
        used.add(id)
        out["lines"].append({"id": id, "offerId": s.offer, "groupId": s.group, "resource": NAME[s.item], "qty": s.quantity, "status": "proposed"})
        out["reasons"][id] = s.why
        if s.notes:
            out["notes"][id] = s.notes
    return out
