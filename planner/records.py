"""Segment 1: the live list of groups and offers, built only from what people sent. Same events in, same list out.

Events may come twice, late or in the wrong order: "hour" is when something was written, and older news never overwrites newer.
An event that makes no sense is put in `rejected` for a person, and may be sent again, corrected, under the same id.

apply(event, facts) takes one feed event. For a message, `facts` is what the reader found in it:
{size, place, situation, needs, vulnerable}, any of them None or empty, and "withdrawn": True if they seem to have left.
{"offline": True} means nobody has read it: it is kept as unread for a person, and can be applied again once it has been read.
"We have left" never closes a request by itself: a person has to confirm it, with the event
{"type": "left_confirmed", "group": "R1", "message": <says_left>, "yes": true or false}. Until then the group keeps its place in the queue.
{"type": "found", "group": "R1"} says that a person has reached a group which a driver could not find, and it still needs help.
A group record is who we THINK is out there. It is never sure, so it says what should be checked."""
import bisect
import hashlib
import math
import re
from dataclasses import dataclass, field

import rules as R
from emergency import emergency


@dataclass
class Group:
    id: str
    phone: str
    since: float                            # hour of the first report
    heard: float                            # hour of the latest
    size: int | None = None
    place: str | None = None
    situation: str | None = None
    vulnerable: set = field(default_factory=set)
    asked: list = field(default_factory=list)
    danger: list = field(default_factory=list)      # reasons for 112 in the latest message
    for_112: list = field(default_factory=list)     # messages to hand over
    messages: list = field(default_factory=list)
    open: bool = True
    maybe_same_as: set = field(default_factory=set)
    says_left: str | None = None            # id of the message that seems to say they have left. Not confirmed by a person yet
    left_twin: bool = False                 # a group this may be a second report of has gone
    unread: list = field(default_factory=list)      # messages the reader could not read: a person must, at once
    unclear: list = field(default_factory=list)     # what the reader wrote that we do not understand
    closed_at: float = -math.inf
    told: dict = field(default_factory=dict)        # fact -> hour it was written
    confirmed: dict | None = None           # {item: units} a coordinator confirmed: exactly these, nothing assumed (confirmed.py)
    weak: int | None = None                 # how many of them are vulnerable, if someone counted

    @property
    def exposure(self):
        return R.EXPOSURE.get(self.situation, R.UNKNOWN_EXPOSURE)

    @property
    def people(self):
        return self.size or R.SIZE_IF_NOT_SAID

    @property
    def rescue_only(self):
        """Everyone is in danger: nothing for us to hand out until that changes."""
        return self.situation in R.WHOLE_GROUP

    def checks(self):
        """What a coordinator should ask, most useful first."""
        out = []
        if self.unread:
            out.append("NOBODY HAS READ THEIR MESSAGE: read it now")
        if self.unclear:
            out.append("not all of their message was understood, read it: " + ", ".join(self.unclear))
        if self.says_left:
            out.append("have they really left? Read their message and call them")
        if self.rescue_only:
            out.append("are they out of danger?")
        if not self.place:
            out.append("where are they?")
        if self.left_twin:
            out.append("have they already left?")
        if not self.size:
            out.append("how many people?")
        elif self.size > R.CHECK_COUNT_ABOVE:
            out.append(f"really {self.size} people?")
        if self.maybe_same_as:
            out.append("same group as " + ", ".join(sorted(self.maybe_same_as)) + "?")
        return out


@dataclass
class Offer:
    id: str
    listings: list                          # public offer ids that share this stock
    item: str
    quantity: int                           # what is left to promise from
    listed: int                             # what was first announced
    place: str
    until: float
    by: str
    kind: str
    confirmed: bool
    condition: str | None = None
    open: bool = True
    as_of: float = 0                        # hour the giver last told us the quantity


def _tidy(words):
    return " ".join(words.lower().split())


def wrong(e):
    """Why this event cannot be used, or None. One bad event must never stop the planning for everybody."""
    def number(x):
        return type(x) in (int, float) and math.isfinite(x)

    def text(x):
        return isinstance(x, str) and bool(x.strip())
    if not isinstance(e, dict) or not isinstance(e.get("id"), (str, int)) or not number(e.get("hour")):
        return "no id or hour"
    kind = e.get("type")
    if kind == "message":
        texts = e.get("texts")
        return None if isinstance(texts, list) and texts and all(isinstance(t, str) for t in texts) else "no text"
    if kind == "left_confirmed":
        return None if text(e.get("group")) and e.get("message") and type(e.get("yes")) is bool else "group, message or answer missing"
    if kind == "found":
        return None if text(e.get("group")) else "no group"
    if kind == "road":
        road, says = e.get("road"), e.get("says")
        known = text(road) and text(says) and _tidy(road) in {" to ".join(s) for s in R.STRETCHES} and _tidy(says) in R.ROAD_WORDS
        return None if known else "road or state not known"
    if kind in ("offer", "offer_changed", "offer_cancelled"):
        if not isinstance(e.get("offer"), (str, int)) or e["offer"] == "":
            return "no offer id"
        if kind != "offer_cancelled" and (type(e.get("quantity")) is not int or e["quantity"] < 0):
            return "the quantity is not a whole number"
        if kind == "offer" and not (text(e.get("item")) and text(e.get("by")) and text(e.get("kind")) and text(e.get("place")) and e["place"] in R.KM
                                    and number(e.get("until_hour")) and type(e.get("confirmed")) is bool):
            return "item, giver, place, time or confirmation missing or not known"
        return None
    return "unknown kind of event"


class Records:
    def __init__(self):
        self.groups, self.offers, self.roads = {}, {}, {}
        self.seen, self.by_phone, self.by_text, self.by_listing = set(), {}, {}, {}
        self.passed_on = {}                             # phone -> the group whose message it passed on. It does not speak for them
        self.unread, self.early, self.rejected = set(), {}, []      # early: changes to offers we have not heard of yet

    def apply(self, event, facts=None):
        """Returns the record that changed, or None if this event was already applied, is unusable or changes nothing."""
        if why := wrong(event):
            if (event, why) not in self.rejected:
                self.rejected.append((event, why))
            return None
        id, offline = event["id"], bool(facts and facts.get("offline"))
        if id in self.seen and (id not in self.unread or offline):
            return None
        out = self._apply(event, facts or {}, offline)
        self.seen.add(id)
        if offline:
            self.unread.add(id)
        else:
            self.unread.discard(id)
        return out

    def _apply(self, event, facts, offline):
        kind = event["type"]
        if kind == "message":
            return self._unread(event) if offline else self._message(event, facts)
        if kind == "left_confirmed":
            return self._left_confirmed(event)
        if kind == "found":
            group = self.groups.get(event["group"])
            if group:
                group.heard = max(group.heard, event["hour"])
            return group
        if kind == "offer":
            return self._offer(event)
        if kind == "road":                              # kept with its history, oldest first: sources disagree
            news = self.roads.setdefault(_tidy(event["road"]), [])
            news.insert(bisect.bisect([n[0] for n in news], event["hour"]), (event["hour"], _tidy(event["says"])))
            return None
        offer = self.by_listing.get(event["offer"])
        if not offer:
            self.early.setdefault(event["offer"], []).append(event)
            return None
        return self._offer_news(offer, event)

    # ------------------------------------------------------------ groups
    @staticmethod
    def _phone(e):
        return e.get("from") or f"unknown sender {e['id']}"         # two strangers must not become one group

    def _unread(self, e):
        """Nobody knows what it says, so it changes no facts, but the group is there and a person is told."""
        group = self.by_phone.get(self._phone(e)) or self._new_group(e, set())
        group.unread.append(e["id"])
        self._heard(group, e)
        return group

    def _message(self, e, facts):
        phone, withdrawn = self._phone(e), bool(facts.get("withdrawn"))
        if facts.get("place") and facts["place"] not in R.KM:       # one unknown place must not stop the planning for everybody
            facts = facts | {"place": None, "unclear": [*(facts.get("unclear") or ()), str(facts["place"])[:40]]}
        group, text = self.by_phone.get(phone), re.sub(r"\W+", "", " ".join(e["texts"]).lower())
        text = hashlib.sha256(text.encode()).hexdigest() if len(text) >= R.FORWARD_MIN_LETTERS else None    # no names or numbers are kept
        first = self.by_text.get(text) if text else None
        if first and first is not group and not withdrawn and e["id"] not in self.unread:
            self.passed_on.setdefault(phone, first)     # someone passed an earlier message on, word for word: nothing new about anyone
            return first
        if not group and withdrawn:
            group = self.passed_on.get(phone)           # a person will ask that group, not the one who passed it on
        if not group:                                   # also if it only says "we left": it may have been misread and must not vanish
            maybe = self._look_alikes(facts, e["hour"])
            if phone in self.passed_on:
                maybe = maybe | {self.passed_on[phone].id}
            group = self._new_group(e, maybe)
        if e["id"] in group.unread:
            group.unread.remove(e["id"])
        if text and not withdrawn:
            self.by_text.setdefault(text, group)
        self._update(group, e, facts, withdrawn)
        return group

    def _new_group(self, e, maybe):
        group = Group(f"R{len(self.groups) + 1}", self._phone(e), e["hour"], e["hour"], messages=[e["id"]], maybe_same_as=maybe)
        self.groups[group.id] = self.by_phone[group.phone] = group
        return group

    @staticmethod
    def _heard(g, e):
        g.since, g.heard = min(g.since, e["hour"]), max(g.heard, e["hour"])
        if e["id"] not in g.messages:
            g.messages.append(e["id"])
        if e["hour"] > g.closed_at:                     # written after a person closed the request: they need us again
            g.open = True

    def _update(self, g, e, facts, withdrawn):
        """The latest message wins, but silence never erases a fact. An older one that comes late only fills gaps."""
        hour, newest, was_open = e["hour"], e["hour"] >= g.heard, g.open
        self._heard(g, e)
        if withdrawn:
            g.open = was_open                           # saying again that they left does not reopen a closed request
        for what in ("size", "place", "situation"):
            if facts.get(what) and hour >= g.told.get(what, -math.inf):
                setattr(g, what, facts[what])
                g.told[what] = hour
        said, danger = set(facts.get("vulnerable") or ()), emergency(facts)
        if newest and not withdrawn:                    # children do not vanish; an emergency is as of now
            g.vulnerable, g.danger = (g.vulnerable - R.ONE_PERSON) | said, danger
            g.left_twin, g.says_left = False, None      # they are writing again
        elif newest:
            g.vulnerable, g.danger = g.vulnerable | said, danger or g.danger       # "we left" may be misread: it clears nothing
            if g.open:
                g.says_left = e["id"]
        else:
            g.vulnerable |= said - R.ONE_PERSON
        g.asked = list(dict.fromkeys(g.asked + list(facts.get("needs") or ())))
        g.unclear = list(dict.fromkeys(([] if newest else g.unclear) + list(facts.get("unclear") or ())))
        if danger and e["id"] not in g.for_112:         # always handed over, however late it comes
            g.for_112.append(e["id"])

    def _left_confirmed(self, e):
        group = self.groups.get(e["group"])
        if not group or group.says_left != e["message"]:        # settled already, or the answer is about an earlier message
            return None
        group.says_left = None
        if not e["yes"]:
            group.heard = max(group.heard, e["hour"])       # a person has just spoken to them
            return group
        group.open, group.closed_at = False, e["hour"]
        for g in self.groups.values():
            if g is not group and (group.id in g.maybe_same_as or g.id in group.maybe_same_as):
                g.left_twin = True
        return group

    def _look_alikes(self, facts, hour):
        """Groups this may be a second report of. Never joined by looks: on the practice set that joined 6 reports rightly
        and swallowed 4 real groups, who would have got nothing. A person has to ask."""
        place, situation, size = facts.get("place"), facts.get("situation"), facts.get("size")
        if not place or not situation:
            return set()
        said, found = set(facts.get("vulnerable") or ()), set()
        for g in self.groups.values():
            if g.place != place or g.situation != situation or hour - g.heard > R.SAME_WITHIN_H:
                continue
            if size and g.size and abs(size - g.size) > max(2, size * 0.1):
                continue
            if said and g.vulnerable and not said & g.vulnerable:
                continue
            found.add(g.id)
        return found if len(found) <= R.MAYBE_AT_MOST else set()

    # ------------------------------------------------------------ offers
    def _offer_news(self, offer, e):
        if e["type"] == "offer_cancelled":              # one giver: if one listing is withdrawn, so are its copies
            offer.open = False
        elif e["hour"] >= offer.as_of:
            offer.quantity, offer.as_of = e["quantity"], e["hour"]
            if e["type"] == "offer":                    # the same listing, sent again with new details
                offer.until, offer.confirmed, offer.condition = e["until_hour"], e["confirmed"], e.get("condition")
        return offer

    def _offer(self, e):
        if known := self.by_listing.get(e["offer"]):
            return self._offer_news(known, e)
        offer = self.by_listing[e["offer"]] = self._same_stock(e) or self._new_offer(e)
        for news in sorted(self.early.pop(e["offer"], ()), key=lambda n: n["hour"]):
            self._offer_news(offer, news)
        return offer

    def _same_stock(self, e):
        for o in self.offers.values():
            if o.item == e["item"] and o.place == e["place"] and o.kind == e["kind"] and abs(o.until - e["until_hour"]) <= 0.5 \
                    and abs(o.listed - e["quantity"]) <= max(3, o.listed * 0.1) and self._one_giver(o.by, e["by"]):
                o.listings.append(e["offer"])           # one stock, the smaller number. If it was withdrawn, it stays withdrawn
                o.quantity = min(o.quantity, e["quantity"])
                return o
        return None

    def _new_offer(self, e):
        o = Offer(f"O{len(self.offers) + 1}", [e["offer"]], e["item"], e["quantity"], e["quantity"], e["place"], e["until_hour"],
                  e["by"], e["kind"], e["confirmed"], e.get("condition"), as_of=e["hour"])
        self.offers[o.id] = o
        return o

    @staticmethod
    def _one_giver(a, b):
        """The same name up to its first telling word, or a listing somebody posted for another."""
        a, b = _tidy(a), _tidy(b)
        if a == b or a.startswith("posted by") or b.startswith("posted by"):
            return True
        a, b = ([w for w in x.split() if w not in R.COMMON_GIVER_WORDS] for x in (a, b))
        return bool(a and b and a[0] == b[0])           # "Hotel Snowland" and "Hotel Heaven" are two givers

    def live_offers(self, hour):
        return [o for o in self.offers.values() if o.open and o.until > hour and o.quantity > 0]


def needs(group):
    """[(item, people, quantity, asked?)] for an open group: what they asked for, and what their situation makes likely."""
    if not group.open or group.rescue_only:
        return []
    if group.confirmed is not None:
        return [(i, group.people, n, True) for i, n in group.confirmed.items() if n]
    items = [i for i in group.asked if i in R.ITEMS]
    likely = [i for i in R.ASSUMED_NEEDS.get(group.exposure, ()) if i not in items]
    return [(i, group.people, math.ceil(group.people * R.ITEMS[i]["each"]), i in items) for i in items + likely]
