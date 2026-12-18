"""Run: python test_engine.py. Plain rules the first three segments must obey."""
import random

from emergency import emergency
from priority import lines
from records import Records, needs

N = iter(range(10 ** 6))


def msg(phone, hour, text="", **facts):
    return {"id": f"m{next(N)}", "type": "message", "hour": hour, "from": phone, "texts": [text or f"message {next(N)}"]}, facts


def offer(id, by="Walnut Dhaba", quantity=40, **more):
    return {"id": f"o{next(N)}", "type": "offer", "hour": 1, "offer": id, "by": by, "kind": "roadside_dhaba", "item": "meals",
            "quantity": quantity, "place": "gund", "until_hour": 5, "confirmed": True} | more


def feed(*events):
    rec = Records()
    for e in events:
        rec.apply(*(e if isinstance(e, tuple) else (e, None)))
    return rec


def order(rec, hour=1, celsius=-8):
    return lines(rec, hour, lambda place: celsius)


COLD = {"place": "gund", "situation": "cold_vehicle", "size": 5, "needs": ["blankets"]}


def test_same_event_twice_changes_nothing():
    e = msg("a", 1, **COLD)
    rec = feed(e)
    assert rec.apply(*e) is None and len(rec.groups) == 1 and len(rec.groups["R1"].messages) == 1


def confirmed(message, group="R1", hour=None, yes=True):
    """The coordinator's answer about one message (event, facts)."""
    e = message[0]
    return {"id": f"ok {e['id']}", "type": "left_confirmed", "hour": hour or e["hour"] + .1, "group": group, "message": e["id"], "yes": yes}, None


def test_latest_message_wins_but_silence_erases_nothing():
    g = feed(msg("a", 1, **COLD, vulnerable=["child"]), msg("a", 2, size=7, situation="crowded_hall")).groups["R1"]
    assert (g.size, g.situation, g.place, g.vulnerable, g.since) == (7, "crowded_hall", "gund", {"child"}, 1)


def test_look_alikes_are_flagged_never_joined():
    rec = feed(msg("a", 1, **COLD), msg("b", 1.2, **COLD))
    assert len(rec.groups) == 2 and rec.groups["R2"].maybe_same_as == {"R1"} and any("same group" in c for c in rec.groups["R2"].checks())


def test_forwarded_message_is_not_a_new_group_and_does_not_reopen_one():
    text = "we are five people stuck in a cold car near gund please help"
    gone = msg("a", 2, withdrawn=True)
    rec = feed(msg("a", 1, text, **COLD), gone, confirmed(gone), msg("b", 3, text, **COLD))
    assert len(rec.groups) == 1 and not rec.groups["R1"].open
    rec.apply(*msg("b", 4, withdrawn=True))                 # whoever passed it on does not become a group by saying they left
    assert len(rec.groups) == 1 and not rec.groups["R1"].open


def test_group_that_left_gets_nothing_and_its_look_alike_is_checked():
    gone = msg("a", 2, withdrawn=True)
    rec = feed(msg("a", 1, **COLD), msg("b", 1.2, **COLD), gone, confirmed(gone))
    assert needs(rec.groups["R1"]) == [] and "have they already left?" in rec.groups["R2"].checks()


def test_only_a_person_can_close_a_request():
    gone = msg("a", 2, withdrawn=True)
    rec = feed(msg("a", 1, **COLD), gone)
    g = rec.groups["R1"]
    assert g.open and needs(g) and "really left" in g.checks()[0]
    rec.apply(*confirmed(gone, yes=False))
    assert g.open and not g.says_left
    second, third = msg("a", 3, withdrawn=True), msg("a", 5, withdrawn=True)
    rec.apply(*second)
    rec.apply(*msg("a", 4, **COLD))                         # they write again before anyone has called
    rec.apply(*third)
    rec.apply(*confirmed(second, hour=5.1))                 # an answer about an earlier message closes nothing
    assert g.open and g.says_left
    rec.apply(*confirmed(third))
    assert not g.open
    rec.apply(*msg("a", 4.5, **COLD))                       # written before they were called
    assert not g.open
    rec.apply(*msg("a", 6, **COLD))
    assert g.open
    rec = feed(msg("new", 1, withdrawn=True))               # a first message that was misread does not vanish
    assert rec.groups["R1"].open and rec.groups["R1"].says_left


def test_left_but_in_danger_still_reaches_112():
    g = feed(msg("a", 1, **COLD, vulnerable=["unconscious"]), msg("a", 2, withdrawn=True)).groups["R1"]
    assert g.danger == ["unconscious"]                      # "we left" clears nothing
    g = feed(msg("a", 1, withdrawn=True, size=4, place="gund", situation="walking_in_snow", vulnerable=["unconscious"])).groups["R1"]
    assert g.for_112 and g.says_left and g.place == "gund"


def test_unread_message_is_never_taken_for_no_danger():
    m, facts = msg("a", 1, **COLD, vulnerable=["unconscious"])
    rec = feed((m, {"offline": True, "why": "no network"}))
    g = rec.groups["R1"]
    assert g.unread == [m["id"]] and "NOBODY HAS READ" in g.checks()[0] and needs(g)
    assert rec.apply(m, {"offline": True}) is None and g.unread == [m["id"]]
    rec.apply(m, facts)                                     # the reader is back: the same message again
    assert g.unread == [] and g.for_112 == [m["id"]] and g.size == 5
    rec.apply(msg("a", 2)[0], {"offline": True})
    assert g.danger == ["unconscious"] and len(g.unread) == 1
    assert rec.apply(m, facts) is None


def test_broken_events_stop_nobody_and_can_be_corrected():
    rec, good, road = feed(msg("a", 1, **COLD)), offer("x"), {"id": "r", "type": "road", "hour": 1, "road": "kangan to gund", "says": "open"}
    bad = [good | {"place": "srinagar"}, good | {"place": ["gund"]}, good | {"quantity": "40"}, good | {"quantity": True}, good | {"by": ""},
           good | {"until_hour": None}, good | {"hour": float("nan")}, {"id": "m", "type": "message", "hour": 1, "from": "b"},
           road | {"road": "srinagar to leh"}, road | {"says": "fine"}, {"type": "message"}, {"id": "z", "hour": 1, "type": "?"}, None]
    assert not any(rec.apply(e) for e in bad)
    assert len(rec.rejected) == len(bad) and not rec.offers and not rec.roads and order(rec)
    assert rec.apply(good) and len(rec.offers) == 1
    assert len(feed(msg(None, 1, **COLD), msg(None, 1.1, **COLD)).groups) == 2             # two strangers without a number


def test_passing_a_message_on_changes_nobody():
    plea, buried = "avalanche hit us near gund five people buried please send help", {"size": 5, "place": "gund", "situation": "under_avalanche"}
    rec = feed(msg("b", 1, size=3, place="baltal", situation="in_tent"), msg("a", 1.1, plea, **buried), msg("b", 1.5, plea, **buried))
    assert (rec.groups["R1"].size, rec.groups["R1"].situation) == (3, "in_tent") and len(rec.groups) == 2
    rec = feed(msg("a", 1, plea, **buried), msg("b", 1.2, plea, **buried), msg("b", 2, size=9, place="baltal", situation="in_tent"))
    assert rec.groups["R1"].danger and rec.groups["R2"].size == 9 and rec.groups["R2"].maybe_same_as == {"R1"}


def test_old_news_does_not_overwrite_new():
    new = msg("a", 3, size=6, place="gund", situation="walking_in_snow", vulnerable=["unconscious"])
    old = msg("a", 1, size=4, place="kangan", situation="warm_vehicle", vulnerable=["child", "injured"])
    g = feed(new, old).groups["R1"]
    assert (g.size, g.place, g.situation, g.since, g.heard) == (6, "gund", "walking_in_snow", 1, 3)
    assert g.danger == ["unconscious"] and "child" in g.vulnerable and len(g.for_112) == 2
    change = {"type": "offer_changed", "offer": "x"}
    rec = feed(offer("x"), change | {"id": "2", "hour": 4, "quantity": 5}, change | {"id": "1", "hour": 2, "quantity": 30})
    assert rec.offers["O1"].quantity == 5
    rec = feed({"id": "c", "type": "offer_cancelled", "hour": 2, "offer": "x"}, offer("x"))
    assert rec.live_offers(2) == []                         # cancelled before the offer itself reached us
    road = {"type": "road", "road": "Kangan  to Gund"}
    rec = feed(road | {"id": "1", "hour": 5, "says": "Closed "}, road | {"id": "2", "hour": 2, "says": "open"})
    assert rec.roads == {"kangan to gund": [(2, "open"), (5, "closed")]}


def test_offer_sent_again_and_two_hotels():
    rec = feed(offer("x"), offer("x", quantity=60, hour=2))
    assert [o.quantity for o in rec.live_offers(2)] == [60]
    rec = feed(offer("x", "Hotel Snowland"), offer("y", "Hotel Heaven"), offer("z", "Army camp"), offer("w", "Army wale"))
    assert len(rec.live_offers(2)) == 3


def test_one_stock_listed_twice():
    rec = feed(offer("x"), offer("y", "Walnut wale", 42), offer("z", "Chinar Dhaba"))
    assert [o.quantity for o in rec.live_offers(1)] == [40, 40]
    rec.apply({"id": "c", "type": "offer_cancelled", "hour": 2, "offer": "y"})
    assert len(rec.live_offers(2)) == 1                     # withdrawing the copy withdraws the stock
    rec.apply(offer("w", "posted by a neighbour", 41))
    assert len(rec.live_offers(2)) == 1                     # and a late copy does not bring it back


def test_emergencies():
    assert emergency({"situation": "under_avalanche"}) and emergency({"vulnerable": ["in_labour"]}) and emergency({"needs": ["oxygen"]})
    assert not emergency({**COLD, "vulnerable": ["child", "diabetic"]})


def test_whole_group_in_danger_is_not_ranked_but_companions_of_one_patient_are():
    assert order(feed(msg("a", 1, situation="under_avalanche", size=5, place="gund"))) == []
    rec = feed(msg("a", 1, **COLD, vulnerable=["unconscious"]))
    assert rec.groups["R1"].for_112 and order(rec)


def test_emergency_is_over_when_they_say_so():
    g = feed(msg("a", 1, **COLD, vulnerable=["injured", "child"]), msg("a", 2, **COLD)).groups["R1"]
    assert g.danger == [] and g.vulnerable == {"child"} and len(g.for_112) == 1


def test_loud_words_and_size_do_not_move_anyone():
    calm, loud = msg("a", 1, "we are cold", **COLD), msg("b", 1.1, "URGENT!!! HURRY!!! EMERGENCY!!!", **COLD | {"size": 60})
    assert order(feed(calm, loud))[0].group == "R1"


def test_colder_longer_or_more_fragile_comes_first():
    def left(hour=1, celsius=-8, **facts):
        return order(feed(msg("a", 1, **COLD | facts)), hour, celsius)[0].hours_left
    assert left(hour=3) < left() and left(celsius=-8) < left(celsius=-2) < left(celsius=3)
    assert left(situation="outside_vehicle") < left() < left(situation="cold_room")
    assert left(vulnerable=["elderly"]) < left()


def test_one_infant_does_not_lift_thirty_adults():
    two = [x for x in order(feed(msg("a", 1, **COLD | {"size": 30}, vulnerable=["infant"]))) if x.item == "blankets"]
    assert [(x.people, x.vulnerable) for x in two] == [(2, True), (28, False)] and two[0].hours_left < two[1].hours_left


def test_unknown_facts_never_lower_a_group():
    vague, warm = order(feed(msg("a", 1, needs=["blankets"]))), order(feed(msg("a", 1, **COLD | {"situation": "warm_room"})))
    assert vague[0].tier < warm[0].tier and feed(msg("a", 1)).groups["R1"].checks()[0] == "where are they?"


def test_order_does_not_depend_on_chance():
    rng, events = random.Random(1), [msg(f"p{i}", 1 + i % 3, **COLD | {"size": i % 7 + 1}) for i in range(40)]
    one = order(feed(*events), 4)
    key = [(x.tier, x.hours_left) for x in one]
    assert key == sorted(key) and [x.why for x in order(feed(*events), 4)] == [x.why for x in one]
    shuffled = one[:]
    rng.shuffle(shuffled)
    assert sorted(shuffled, key=one.index) == one


if __name__ == "__main__":
    tests = [f for name, f in list(globals().items()) if name.startswith("test_")]
    for f in tests:
        f()
    print(len(tests), "tests passed")
