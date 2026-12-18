"""Run: python test_plan.py. Matching, the safety check and re-planning on small made-up nights."""
import copy

import rules as R
from check import checked, problems
from ledger import Ledger, Trip
from reach import Roads
from records import Records
from solve import Plan, Suggestion, describe, solve

GOOD_ROADS = {" to ".join(s): [(0, "open")] for s in R.STRETCHES}


def night(groups, offers, roads=GOOD_ROADS):
    """groups: {name: facts}. offers: [(item, quantity, place, more)]. Phones are named after the group."""
    rec = Records()
    for n, (name, facts) in enumerate(groups.items()):
        rec.apply({"id": f"m{n}", "type": "message", "hour": 1, "from": name, "texts": [name]},
                  {"place": "gund", "situation": "cold_vehicle", "size": 4, "needs": []} | facts)
    for n, (item, quantity, place, more) in enumerate(offers):
        rec.apply({"id": f"o{n}", "type": "offer", "hour": 1, "offer": f"x{n}", "by": f"Giver{n} House", "kind": "household", "item": item,
                   "quantity": quantity, "place": place, "until_hour": 14, "confirmed": True} | more)
    rec.roads = copy.deepcopy(roads)
    return rec


def plan(rec, led=None, hour=1.0, celsius=-8, safe=True):
    led = led or Ledger()
    led.tidy(rec, hour)
    roads = Roads(rec.roads)
    out = solve(rec, led, roads, hour, lambda place: celsius, 12)
    assert not safe or problems(out, rec, led, roads, hour) == []
    return out


def got(p, item):
    out = {}
    for s in p.suggest:
        if s.item == item:
            out[s.group] = out.get(s.group, 0) + s.quantity
    return out


def start(led, id, group, quantity, item="blankets", offer="O1", tier=2, until="left", hour=1, **more):
    led.ask(Trip(id, offer, group, item, quantity, tier, hour, **more))
    for kind in ("approved", "left")[:{"asked": 0, "approved": 1, "left": 2}[until]]:
        led.apply({"id": id + kind, "type": kind, "hour": hour, "receipt": id})


def send(led, p, hour=1.0, until="asked"):
    """Puts every suggestion on its way, as if approved."""
    for s in p.suggest:
        start(led, f"{s.offer}>{s.group}@{hour}", s.group, s.quantity, s.item, s.offer, s.tier, until, hour, path=s.path)
    return [t.id for t in led.active()]


def event(kind, hour, **more):
    return {"id": f"{kind}{hour}{sorted(more.items())}", "type": kind, "hour": hour} | more


# ------------------------------------------------------------ 5: matching
def test_the_example_agreed_with_the_team():
    rec = night({"A": {"situation": "outside_vehicle", "size": 4}, "B": {"size": 5}, "C": {"situation": "cold_room", "size": 6}},
                [("blankets", 10, "gund", {})])
    assert got(plan(rec), "blankets") == {"R1": 4, "R2": 4, "R3": 2}


def test_enough_for_all_means_all_get_what_they_need():
    rec = night({"A": {"size": 4}, "B": {"situation": "cold_room", "size": 6}}, [("blankets", 50, "gund", {})])
    p = plan(rec)
    assert got(p, "blankets") == {"R1": 4, "R2": 6} and not [r for r in p.short if r["item"] == "blankets"]


def test_vulnerable_people_in_the_cold_come_first():
    rec = night({"A": {"size": 20}, "B": {"size": 2, "vulnerable": ["infant"]}}, [("blankets", 2, "gund", {})])
    assert got(plan(rec), "blankets") == {"R2": 2}


def test_warm_people_wait():
    rec = night({"A": {"situation": "warm_room", "size": 5, "needs": ["blankets"]}, "B": {"size": 5}}, [("blankets", 5, "gund", {})])
    assert got(plan(rec), "blankets") == {"R2": 5}


def test_shelter_takes_the_whole_family_or_nobody():
    rec = night({"A": {"size": 6, "needs": ["heated_shelter"]}, "B": {"size": 3, "needs": ["heated_shelter"]}}, [("heated_shelter", 5, "gund", {})])
    p = plan(rec)
    assert got(p, "heated_shelter") == {"R2": 3} and [r["missing"] for r in p.short if r["item"] == "heated_shelter"] == [6]


def test_a_busload_may_be_asked_to_split():
    rec = night({"A": {"size": 30, "needs": ["heated_shelter"]}}, [("heated_shelter", 20, "gund", {})])
    p = plan(rec)
    assert got(p, "heated_shelter") == {"R1": 20} and "ask if they agree" in p.suggest[0].notes[-1]


def test_a_guessed_size_never_splits_a_family():
    unknown = {"A": {"size": None, "needs": ["heated_shelter"]}}
    rec, led = night(unknown, [("heated_shelter", 40, "gund", {})]), Ledger()
    p = plan(rec, led)
    assert got(p, "heated_shelter") == {"R1": 12} and "did not say how many" in p.suggest[0].notes[-1]
    id, = send(led, p, until="left")                        # 5 arrive: all are inside, and the other places are free again
    led.apply(event("sheltered", 2, receipt=id, quantity=5))
    assert plan(rec, led, 2.0).suggest == [] and led.free(rec.offers["O1"]) == 35
    rec = night(unknown, [("heated_shelter", 6, "gund", {})])       # no room to spare: ask before they set out
    p = plan(rec)
    assert got(p, "heated_shelter") == {"R1": 4} and p.suggest[0].call_first and "ask how many" in p.suggest[0].notes[-1]
    p.suggest[0].call_first = False
    assert "nobody is told to ask" in problems(p, rec, Ledger(), Roads(rec.roads), 1)[0][1]


def test_one_giver_rather_than_three():
    rec = night({"A": {"size": 6}}, [("blankets", 3, "gund", {}), ("blankets", 3, "gund", {}), ("blankets", 8, "gund", {})])
    assert len([s for s in plan(rec).suggest if s.item == "blankets"]) == 1


def test_closed_road_and_tiny_loads():
    shut = GOOD_ROADS | {"gund to gagangir": [(0, "closed")]}
    rec = night({"A": {"place": "sonamarg"}}, [("blankets", 9, "gund", {})], shut)
    assert plan(rec).suggest == [] and plan(rec).short
    rec = night({"A": {"place": "sonamarg", "size": 40}}, [("blankets", 2, "gund", {})])
    assert plan(rec).suggest == []


def test_people_in_danger_are_for_112_and_unknown_places_for_a_call():
    rec = night({"A": {"situation": "under_avalanche"}, "B": {"place": None}, "C": {}}, [("blankets", 20, "gund", {})])
    p = plan(rec)
    assert set(got(p, "blankets")) == {"R2", "R3"} and [s.call_first for s in p.suggest if s.group == "R2"] == [True]


def test_same_input_same_plan_and_nothing_is_changed():
    rec, led = night({f"P{i}": {"size": i + 1} for i in range(9)}, [("blankets", 20, "gund", {}), ("meals", 9, "kullan", {})]), Ledger()
    before = copy.deepcopy((rec.__dict__, led.__dict__))
    assert plan(rec, led) == plan(rec, led) and before == (rec.__dict__, led.__dict__)


# ------------------------------------------------------------ 7: re-planning
def test_nothing_new_means_nothing_to_do():
    rec, led = night({"A": {}}, [("blankets", 9, "gund", {})]), Ledger()
    send(led, plan(rec, led))
    p = plan(rec, led, 1.1)
    assert p.suggest == p.cancel == []


def test_cancelled_offer_is_replaced():
    rec, led = night({"A": {}}, [("blankets", 4, "gund", {}), ("blankets", 9, "kullan", {"confirmed": False})]), Ledger()
    send(led, plan(rec, led))
    assert led.active()[0].offer == "O1"
    rec.apply(event("offer_cancelled", 1.1, offer="x0"))
    p = plan(rec, led, 1.1)
    assert [c[0] for c in p.cancel] == [led.active()[0].id] and p.suggest[0].offer == "O2" and p.suggest[0].quantity == 4
    assert "can no longer give it. 4 now from Giver1 House." in describe(p, rec, led)[0]


def test_group_that_leaves_frees_its_goods_and_goods_on_the_road_find_someone():
    rec, led = night({"A": {}, "B": {"situation": "cold_room"}}, [("blankets", 4, "gund", {})]), Ledger()
    first = plan(rec, led)
    first.suggest = [s for s in first.suggest if s.group == "R1"]
    send(led, first, until="left")
    rec.apply(event("message", 1.2, **{"from": "A", "texts": ["bye"]}), {"withdrawn": True})
    assert plan(rec, led, 1.2).cancel == []                 # nothing is called off on the word of the LLM
    rec.apply(event("left_confirmed", 1.2, group="R1", message=rec.groups["R1"].says_left, yes=True))
    p = plan(rec, led, 1.2)
    assert p.cancel[0][2] == "R2"


def test_may_have_left_means_call_first():
    rec = night({"A": {}}, [("blankets", 4, "gund", {})])
    rec.apply(event("message", 1.2, **{"from": "A", "texts": ["we left the car"]}), {"withdrawn": True})
    p = plan(rec, hour=1.2)
    assert p.suggest and all(s.call_first and "may have left" in s.notes[0] for s in p.suggest)
    p.suggest[0].call_first = False
    assert "may have left" in checked(p, rec, Ledger(), Roads(rec.roads), 1.2).alerts[0]


def test_trip_that_has_left_is_not_touched():
    rec, led = night({"A": {"place": "kullan"}}, [("blankets", 4, "gund", {})]), Ledger()
    send(led, plan(rec, led), until="left")
    rec.apply(event("offer_cancelled", 1.1, offer="x0"))
    rec.roads["gund to gagangir"].append((1.1, "closed"))
    assert plan(rec, led, 1.2).cancel == []


def test_road_closes_before_it_leaves():
    rec, led = night({"A": {"place": "sonamarg"}}, [("blankets", 4, "gund", {})]), Ledger()
    send(led, plan(rec, led), until="approved")
    rec.roads["gund to gagangir"].append((1.1, "closed"))
    assert "closed" in plan(rec, led, 1.2).cancel[0][1]


def test_only_what_is_missing_is_sent_again():
    rec, led = night({"A": {"size": 6}}, [("blankets", 20, "gund", {})]), Ledger()
    id, = send(led, plan(rec, led), until="left")
    led.apply(event("delivered", 2, receipt=id, quantity=4))
    p = plan(rec, led, 2)
    assert got(p, "blankets") == {"R1": 2} and "lost an earlier promise" in p.suggest[0].why
    assert led.free(rec.offers["O1"]) == 14


def test_failed_trip_is_not_repeated():
    rec, led = night({"A": {}}, [("blankets", 4, "gund", {}), ("blankets", 4, "gund", {"confirmed": False})]), Ledger()
    id, = send(led, plan(rec, led))
    led.apply(event("failed", 1.2, receipt=id, reason="the owner never agreed to this"))
    assert [s.offer for s in plan(rec, led, 1.2).suggest] == ["O2"]
    id, = send(led, plan(rec, led, 1.2), 1.2)
    led.apply(event("failed", 1.4, receipt=id, reason="nobody could carry it"))
    assert plan(rec, led, 1.5).suggest == [] and plan(rec, led, 1.4 + R.TRY_AGAIN_H).suggest


def test_nobody_else_is_sent_where_a_trip_turned_back():
    rec, led = night({"A": {"place": "kullan"}}, [("blankets", 4, "gund", {}), ("blankets", 9, "mamar", {}), ("blankets", 9, "gagangir", {"confirmed": False})]), Ledger()
    id, = send(led, plan(rec, led))
    assert led.trips[id].offer == "O1"
    led.apply(event("failed", 1.5, receipt=id, reason="the road is closed"))
    assert [s.offer for s in plan(rec, led, 1.6).suggest] == ["O3"]                         # only from the other side
    assert "O1" in [s.offer for s in plan(rec, led, 1.6 + R.ROAD_AGAIN_H).suggest]


def test_nobody_there_means_ask_first():
    rec, led = night({"A": {}}, [("blankets", 9, "gund", {})]), Ledger()
    id, = send(led, plan(rec, led), until="left")
    led.apply(event("failed", 1.5, receipt=id, reason="nobody was there"))
    assert plan(rec, led, 2).suggest == [] and led.free(rec.offers["O1"]) == 5
    rec.apply(event("message", 2.1, **{"from": "A", "texts": ["we are at the school"]}), {"place": "gund"})
    assert plan(rec, led, 2.2).suggest


def test_shelter_then_heating_fails():
    rec, led = night({"A": {"needs": ["heated_shelter"]}}, [("heated_shelter", 9, "gund", {}), ("heated_shelter", 9, "kullan", {}), ("blankets", 9, "gund", {})]), Ledger()
    p = plan(rec, led)
    assert got(p, "heated_shelter") == {"R1": 4} and got(p, "blankets") == {"R1": 4}        # blankets too: shelter can fall through
    p.suggest = [s for s in p.suggest if s.item == "heated_shelter"]
    id, = send(led, p, until="left")
    led.apply(event("sheltered", 2, receipt=id, quantity=4))
    assert plan(rec, led, 2).suggest == [] and led.free(rec.offers["O1"]) == 5
    rec.apply(event("offer_cancelled", 3, offer="x0"))
    p = plan(rec, led, 3)
    assert [s.offer for s in p.suggest if s.item == "heated_shelter"] == ["O2"] and got(p, "blankets") == {"R1": 4}


def test_shelter_was_too_small_for_them():
    for size, listed in ((4, 6), (None, 30)):               # they said too few, or nothing: either way there are more than 6
        rec, led = night({"A": {"size": size, "needs": ["heated_shelter"]}},
                         [("heated_shelter", listed, "gund", {}), ("heated_shelter", 30, "kullan", {})]), Ledger()
        id, = send(led, plan(rec, led), until="left")
        led.apply(event("shelter_full", 2, receipt=id, free=6))
        p = plan(rec, led, 2)
        assert [(s.offer, s.quantity) for s in p.suggest] == [("O2", 7)]


def test_promise_moves_only_to_the_worst_off_and_only_before_it_leaves():
    for until, moved in (("asked", True), ("approved", True), ("left", False)):
        rec, led = night({"C": {"situation": "cold_room", "size": 4}}, [("blankets", 4, "gund", {})]), Ledger()
        send(led, plan(rec, led), until=until)
        rec.apply(event("message", 1.1, **{"from": "new", "texts": ["baby outside"]}),
                  {"place": "gund", "situation": "outside_vehicle", "size": 3, "vulnerable": ["infant"]})
        p = plan(rec, led, 1.1)
        assert (got(p, "blankets") == {"R2": 3}) == moved == bool(p.cancel)
    rec, led = night({"C": {"size": 4}}, [("blankets", 4, "gund", {})]), Ledger()           # a group in the cold does not lose to another
    send(led, plan(rec, led))
    rec.apply(event("message", 1.1, **{"from": "new", "texts": ["outside"]}), {"place": "gund", "situation": "outside_vehicle", "size": 3})
    assert plan(rec, led, 1.1).cancel == []


def test_same_news_twice():
    rec, led = night({"A": {}}, [("blankets", 9, "gund", {})]), Ledger()
    id, = send(led, plan(rec, led), until="left")
    e = event("delivered", 2, receipt=id, quantity=4)
    assert led.apply(e) and led.apply(e) is None and led.apply(event("failed", 3, receipt=id, reason="nobody was there")) is None
    assert led.free(rec.offers["O1"]) == 5 and led.trips[id].got == 4


SHELTER = {"needs": ["heated_shelter"]}


def test_giver_has_less_than_was_promised():
    rec, led = night({"A": {"situation": "outside_vehicle"}, "B": {"situation": "cold_room"}}, [("blankets", 8, "gund", {})]), Ledger()
    send(led, plan(rec, led))
    rec.apply(event("offer_changed", 1.1, offer="x0", quantity=4))
    p = plan(rec, led, 1.2)
    assert [led.trips[c[0]].group for c in p.cancel] == ["R2"] and any(r["groups"] == ["R2"] for r in p.short)
    assert "less than was promised" in str(problems(solve(rec, Ledger(), Roads(rec.roads), 1.2, lambda _: -8), rec, led, Roads(rec.roads), 1.2))


def test_sheltered_group_that_writes_from_the_snow_counts_again():
    rec, led = night({"A": SHELTER}, [("heated_shelter", 9, "gund", {}), ("blankets", 9, "gund", {})]), Ledger()
    start(led, "t", "R1", 4, "heated_shelter")
    led.apply(event("sheltered", 2, receipt="t", quantity=4))
    assert plan(rec, led, 3).suggest == []
    rec.apply(event("message", 4, **{"from": "A", "texts": ["outside"]}), {"situation": "outside_vehicle", "vulnerable": ["infant"]})
    assert got(plan(rec, led, 4.1), "blankets") == {"R1": 4}


def test_group_nobody_found_is_listed_and_can_come_back():
    rec, led = night({"A": {}}, [("blankets", 9, "gund", {})]), Ledger()
    start(led, "t", "R1", 4)
    led.apply(event("failed", 1.5, receipt="t", reason="nobody was there"))
    p = plan(rec, led, 2)
    assert p.ask == ["R1"] and any(x.startswith("ASK R1") for x in describe(p, rec, led))
    rec.apply(event("found", 2.1, group="R1"))
    assert plan(rec, led, 2.2).suggest and not plan(rec, led, 2.2).ask


def test_small_group_gets_what_is_too_little_for_the_big_one():
    rec = night({"A": {"size": 40}, "B": {"size": 2}}, [("blankets", 2, "mamar", {})])
    assert got(plan(rec), "blankets") == {"R2": 2}


def test_unknown_names_stop_nobody():
    rec, led = night({"A": {}, "B": {"place": "drass"}}, [("blankets", 9, "gund", {})]), Ledger()
    led.ask(Trip("t", "O1", "R77", "blankets", 1, 2, 1))
    led.ask(Trip("u", "O77", "R1", "water", 1, 2, 1))
    assert "R1" in got(plan(rec, led), "blankets") and "drass" in rec.groups["R2"].checks()[0]


def test_trip_never_goes_back_a_step():
    rec, led = night({"A": {}}, [("blankets", 10, "gund", {})]), Ledger()
    start(led, "t", "R1", 4)
    start(led, "t", "R1", 4, until="asked")                 # sent again
    led.apply(event("approved", 1.2, receipt="t"))          # heard late
    assert led.trips["t"].status == "left"
    bad = {"id": "d", "type": "delivered", "hour": 2, "receipt": "t"}
    assert led.apply(bad) is None and len(led.rejected) == 1 and led.apply(bad | {"quantity": 4}).status == "delivered"
    led = Ledger()
    led.ask(Trip("t", "O1", "R1", "blankets", 4, 2, 1))     # nobody told us that it was approved or had left
    led.apply(event("delivered", 2, receipt="t", quantity=4))
    rec.apply(event("offer_changed", 3, offer="x0", quantity=6))
    assert led.free(rec.offers["O1"]) == 6


def test_stock_is_counted_once():
    rec, led = night({"A": {}, "B": {}}, [("blankets", 10, "gund", {})]), Ledger()
    start(led, "t", "R1", 4)
    led.apply(event("delivered", 2, receipt="t", quantity=4))
    led.apply(event("returned", 5, receipt="t", quantity=40))
    assert led.free(rec.offers["O1"]) == 10                 # never more than was lent
    rec.apply(event("offer_changed", 6, offer="x0", quantity=10))
    assert led.free(rec.offers["O1"]) == 10                 # and not again on top of the giver's own number
    rec, led = night({"A": {}, "B": {}}, [("blankets", 4, "gund", {})]), Ledger()
    start(led, "t", "R1", 4)
    led.apply(event("cancelled", 1.5, receipt="t"))
    assert got(plan(rec, led, 1.6), "blankets") == {}       # still on the road
    assert got(plan(rec, led, 2), "blankets")
    led = Ledger()
    start(led, "t", "R1", 4)
    led.apply(event("cancelled", 1.5, receipt="t"))
    led.apply(event("delivered", 1.4, receipt="t", quantity=4))     # the driver was out of reach
    assert led.covered("R1", "blankets", 2) == 4 and led.free(rec.offers["O1"]) == 0


def test_nobody_travels_to_a_shelter_that_is_shut():
    rec, led = night({"A": SHELTER, "B": SHELTER}, [("heated_shelter", 9, "gund", {})]), Ledger()
    start(led, "t", "R1", 4, "heated_shelter")
    start(led, "u", "R2", 4, "heated_shelter")
    assert [c[0] for c in plan(rec, led, 14.5).cancel] == ["t", "u"]
    led.apply(event("failed", 1.5, receipt="t", reason="the shelter had closed"))
    assert [c[0] for c in plan(rec, led, 1.6).cancel] == ["u"]
    led = Ledger()
    start(led, "t", "R1", 4, "heated_shelter")
    start(led, "u", "R2", 4, "heated_shelter")
    led.apply(event("shelter_full", 1.5, receipt="t", free=0))
    p = plan(rec, led, 1.6)
    assert [c[0] for c in p.cancel] == ["u"] and not p.alerts


def test_waiting_promise_is_checked_against_what_we_know_now():
    def after(facts, item="blankets", quantity=4, **group):
        rec, led = night({"A": group}, [(item, 40, "gund", {})]), Ledger()
        start(led, "t", "R1", quantity, item, until="approved")
        rec.apply(event("message", 1.2, **{"from": "A", "texts": ["news"]}), facts)
        return plan(rec, led, 1.3)
    assert "112" in after({"situation": "under_avalanche"}).cancel[0][1]
    p = after({"size": 9}, "heated_shelter", **SHELTER)
    assert p.cancel and got(p, "heated_shelter") == {"R1": 9}
    p = after({"size": 4}, quantity=40, size=40)
    assert p.cancel and got(p, "blankets") == {"R1": 4}
    assert not after({"size": 4}).cancel and not after({"size": 5}).cancel
    rec, led = night({"A": {"place": "kullan"}, "B": {"place": "kullan"}}, [("blankets", 8, "gund", {})]), Ledger()
    start(led, "t", "R1", 4, path=(21.4, 24))
    start(led, "u", "R2", 4, until="approved", path=(21.4, 24))
    led.apply(event("failed", 1.5, receipt="t", reason="the road is closed"))
    assert plan(rec, led, 1.6).cancel == []                 # calling these off too left more people with nothing on the practice set
    rec, led = night({"A": {"situation": "cold_room"}}, [("blankets", 4, "gund", {})]), Ledger()
    start(led, "t", "R1", 4, until="asked")                 # promised when they were still in a room
    rec.apply(event("message", 1.2, **{"from": "A", "texts": ["roof gone"]}), {"situation": "outside_vehicle", "vulnerable": ["infant"]})
    rec.apply(event("message", 1.3, **{"from": "N", "texts": ["new"]}), {"place": "gund", "situation": "cold_vehicle", "size": 4})
    assert plan(rec, led, 1.4).cancel == []


def test_bad_marks_end_with_newer_news():
    rec, led = night({"A": {}}, [("blankets", 4, "gund", {})]), Ledger()
    start(led, "t", "R1", 4, until="asked")
    led.apply(event("failed", 1.2, receipt="t", reason="nothing left"))
    assert plan(rec, led, 1.5).suggest == []
    rec.apply(event("offer_changed", 2, offer="x0", quantity=50))
    assert plan(rec, led, 2.1).suggest
    rec, led = night({"A": SHELTER}, [("heated_shelter", 9, "gund", {})]), Ledger()
    start(led, "t", "R1", 4, "heated_shelter", until="asked")
    led.apply(event("failed", 1.2, receipt="t", reason="already under cover"))
    assert got(plan(rec, led, 3), "heated_shelter") == {}
    rec.apply(event("message", 5, **{"from": "A", "texts": ["tent fell"]}), {"situation": "outside_vehicle"})
    assert got(plan(rec, led, 5.1), "heated_shelter") == {"R1": 4}


def test_walking_is_limited_in_total():
    shut = GOOD_ROADS | {"gagangir to sonamarg": [(0, "closed")], "sonamarg to zojila": [(0, "closed")]}
    rec = night({"A": {"place": "nilgrar"}}, [("blankets", 9, "hung", {})], shut)
    assert plan(rec).suggest == []


# ------------------------------------------------------------ 6: the safety check catches a broken plan
def test_check_repairs_until_nothing_is_wrong():
    rec, led = night({"A": {}, "B": {}}, [("blankets", 4, "gund", {})]), Ledger()
    start(led, "t", "R1", 4)
    broken = Plan(1, [Suggestion("O1", "R2", "blankets", 4, 1, 1, "", "", [])], [["t", "moved", None]])
    out = checked(broken, rec, led, Roads(rec.roads), 1)
    assert out.suggest == out.cancel == [] and out.alerts and problems(out, rec, led, Roads(rec.roads), 1) == []
    led.apply(event("delivered", 2, receipt="t", quantity=4))
    rec.apply(event("offer_changed", 3, offer="x0", quantity=40))
    again = Plan(3, [Suggestion("O1", "R1", "blankets", 9, 1, 1, "", "", [])])
    assert "more than the group needs" in problems(again, rec, led, Roads(rec.roads), 3)[0][1]
    rec = night({"A": {"place": "baltal"}}, [("blankets", 9, "sonamarg", {})], GOOD_ROADS | {"sonamarg to zojila": [(0, "closed")]})
    part = Plan(1, [Suggestion("O1", "R1", "blankets", 4, 1, 1, "", "", [])])
    assert "closed" in problems(part, rec, Ledger(), Roads(rec.roads), 1)[0][1]


def test_every_rule_is_caught():
    shut = GOOD_ROADS | {"kangan to gund": [(0, "closed")]}
    rec = night({"A": {"size": 4, "needs": ["heated_shelter"]}, "B": {"size": 5, "place": None}, "D": {"situation": "under_avalanche"}},
                [("blankets", 9, "gund", {}), ("heated_shelter", 9, "gund", {}), ("blankets", 9, "kangan", {})], shut)
    led, roads = Ledger(), Roads(rec.roads)

    def wrong(change):
        p = plan(rec, led)
        s = next(s for s in p.suggest if (s.group, s.item) == ("R1", "blankets"))
        change(p, s)
        out = checked(p, rec, led, roads, 1)
        return " ".join(out.alerts), out, s
    shelter = next(s for s in plan(rec, led).suggest if s.item == "heated_shelter" and s.group == "R1")
    for change, words in (
            (lambda p, s: setattr(s, "quantity", 0), "whole number"), (lambda p, s: setattr(s, "quantity", 10), "than the giver has"),
            (lambda p, s: setattr(s, "quantity", 10), "more than the group"), (lambda p, s: setattr(s, "offer", "O2"), "something else"),
            (lambda p, s: setattr(s, "offer", "O9"), "unknown"), (lambda p, s: setattr(s, "offer", "O3"), "closed"),
            (lambda p, s: setattr(s, "group", "R3"), "112"), (lambda p, s: setattr(s, "instead_of", "nothing"), "must not be taken"),
            (lambda p, s: (setattr(s, "group", "R2"), setattr(s, "call_first", False)), "told to call"),
            (lambda p, s: (p.suggest.remove(s), setattr(next(x for x in p.suggest if x.item == "heated_shelter" and x.group == "R1"), "quantity", 2)),
             "family would be split"),
            (lambda p, s: p.cancel.append(["nothing", "", None]), "not under way")):
        alerts, out, s = wrong(change)
        assert words in alerts, (words, alerts)
        if "under way" not in words and "split" not in words:
            assert s not in out.suggest
    assert shelter.quantity == 4


if __name__ == "__main__":
    tests = [f for name, f in list(globals().items()) if name.startswith("test_")]
    failed = 0
    for f in tests:
        try:
            f()
        except AssertionError as e:
            import traceback
            failed += 1
            print("FAILED", f.__name__, traceback.extract_tb(e.__traceback__)[-1].line, e)
    print(len(tests) - failed, "of", len(tests), "tests passed")
