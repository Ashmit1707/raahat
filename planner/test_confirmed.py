"""Run: python test_confirmed.py. Planning with confirmed quantities and locked lines, on the app's own incidents."""
import math

import rules as R
from confirmed import Lock, solve_confirmed
from records import Group, Offer

SITUATION = {"outdoors": "outside_vehicle", "unheated": "cold_room", "heated": "warm_room"}


def group(id, people, exposure, weak, confirmed, place="sonamarg", since=0):
    return Group(id, id, since, since, size=people, place=place, situation=SITUATION[exposure], weak=weak, confirmed=confirmed)


def offer(id, item, n, place="sonamarg", open=True):
    return Offer(id, [id], item, n, n, place, math.inf, id, "shop", True, open=open)


def sonamarg(cancelled=False):
    return ([group("drivers", 12, "outdoors", 0, {"blankets": 12, "meals": 12}),
             group("family", 6, "unheated", 2, {"blankets": 6, "heated_shelter": 6}),
             group("pilgrims", 8, "heated", 1, {"meals": 8})],
            [offer("shop-3", "blankets", 12, open=not cancelled), offer("hall-gund", "blankets", 12, "gund"),
             offer("dhaba-1", "meals", 20), offer("hotel-2", "heated_shelter", 6)])


def plan(groups, offers, locks=(), celsius=-8, hour=3):
    return solve_confirmed(groups, offers, list(locks), hour, celsius)


def got(p, item):
    out = {}
    for s in p.suggest:
        if s.item == item:
            out[s.group] = out.get(s.group, 0) + s.quantity
    return out


def lock(p, delivered=False):
    return [Lock(f"{s.offer}>{s.group}", s.offer, s.group, s.item, s.quantity, delivered) for s in p.suggest]


def short(p):
    return {(r["group"], r["item"]): r["missing"] for r in p.short}


def test_sonamarg_gets_exactly_what_was_confirmed():
    for celsius in (4, -8, -12):                    # never a second blanket, never a bed nobody confirmed
        p = plan(*sonamarg(), celsius=celsius)
        assert got(p, "blankets") == {"drivers": 12, "family": 6}, got(p, "blankets")
        assert got(p, "meals") == {"drivers": 12, "pilgrims": 8} and got(p, "heated_shelter") == {"family": 6}
        assert not p.short and not p.cancel and not p.alerts


def test_shop_3_cancels_as_in_the_rehearsal():
    """The README: the shortage is 12 blankets, and running again brings it to 6."""
    first = plan(*sonamarg())
    locks = lock(first)
    assert next(s for s in first.suggest if s.offer == "shop-3").group == "drivers"
    after = [k for k in locks if k.offer != "shop-3"]
    assert 18 - sum(k.quantity for k in after if k.item == "blankets") == 12
    p = plan(*sonamarg(True), locks)
    assert [c[0] for c in p.cancel] == ["shop-3>drivers"]
    assert got(p, "blankets") == {"drivers": 6} and short(p) == {("drivers", "blankets"): 6}
    again = plan(*sonamarg(True), after + lock(p))
    assert not again.suggest and not again.cancel and short(again) == {("drivers", "blankets"): 6}


def test_what_was_delivered_before_a_cancellation_still_counts():
    locks = [Lock("a", "shop-3", "drivers", "blankets", 8, True), Lock("b", "shop-3", "drivers", "blankets", 4)]
    p = plan(*sonamarg(True), locks)
    assert [c[0] for c in p.cancel] == ["b"] and got(p, "blankets") == {"drivers": 4, "family": 6}


def test_everyone_gets_a_share_when_meals_are_short():
    groups = [group("mohalla", 15, "unheated", 0, {"meals": 15}, "kullan"), group("hostel", 30, "unheated", 0, {"meals": 30}, "kullan")]
    for celsius in (-8, 3):
        p = plan(groups, [offer("kitchen", "meals", 15, "kullan")], celsius=celsius)
        assert sum(got(p, "meals").values()) == 15 and got(p, "meals") in ({"mohalla": 5, "hostel": 10}, {"mohalla": 4, "hostel": 11}), got(p, "meals")


def test_rounding_leaves_nobody_with_nothing():
    groups = [group("a", 18, "heated", 0, {"meals": 18}), group("b", 10, "unheated", 5, {"meals": 10}), group("c", 36, "outdoors", 0, {"meals": 36}),
              group("d", 29, "unheated", 28, {"meals": 29}), group("one", 1, "heated", 0, {"meals": 1})]
    m = got(plan(groups, [offer("o", "meals", 34)], hour=8), "meals")
    assert len(m) == 5 and sum(m.values()) == 34 and max(m, key=m.get) == "c", m
    m = got(plan(groups + [group("old", 34, "outdoors", 34, {"meals": 34})], [offer("o", "meals", 34)]), "meals")
    assert m == {"old": 34}, m                                              # vulnerable people outdoors still come first


def test_nobody_is_hungry_again():
    groups, offers = sonamarg()
    fed = [Lock("m", "dhaba-1", "drivers", "meals", 12, True)]
    assert "drivers" not in got(plan(groups, offers, fed, hour=30), "meals")


def test_a_count_of_vulnerable_people():
    def who(**more):
        groups = [group("a", 10, "unheated", 0, {"blankets": 10}), group("b", 10, "unheated", 0, {"blankets": 10})]
        for k, v in more.items():
            setattr(groups[1], k, v)
        p = plan(groups, [offer("o", "blankets", 10)], hour=0)
        return p.suggest[0].group, p.suggest[0].why
    assert who()[0] == "a" and who(weak=3)[0] == "b" and "3 vulnerable" in who(weak=3)[1]
    assert who(weak=0, vulnerable={"infant"})[0] == "b"                     # a count of 0 does not hide the infant they told us about
    p = plan([group("drivers", 12, "outdoors", 0, {"blankets": 12}), group("old", 12, "outdoors", 4, {"blankets": 12})], [offer("o", "blankets", 4)])
    assert got(p, "blankets") == {"old": 4}, got(p, "blankets")             # vulnerable people outdoors come first
    p = plan([group("all", 5, "outdoors", 5, {"blankets": 9})], [offer("o", "blankets", 20)])
    assert got(p, "blankets") == {"all": 9}                                 # confirmed is confirmed, also if it is more than one each


def test_beds():
    six = [group("family", 6, "unheated", 2, {"heated_shelter": 6})]
    def beds(groups, offers, locks=()):
        p = plan(groups, offers, locks)
        return [(s.offer, s.quantity) for s in p.suggest], p
    near_far = [offer("far", "heated_shelter", 6, "gund"), offer("near", "heated_shelter", 20)]
    assert beds(six, near_far)[0] == [("near", 6)]
    out, p = beds(six, [offer("x", "heated_shelter", 4), offer("y", "heated_shelter", 4)])
    assert out == [] and short(p) == {("family", "heated_shelter"): 6} and "agree to split" in p.alerts[0]
    out, p = beds(six, [offer("far", "heated_shelter", 6, "gund")])
    assert out == [("far", 6)] and "travel" in p.suggest[0].notes[0]
    big = [group("bus", 30, "outdoors", 0, {"heated_shelter": 30})]
    assert beds(big, [offer(f"h{n}", "heated_shelter", 8) for n in range(5)])[0] == [("h0", 8), ("h1", 8), ("h2", 8), ("h3", 6)]
    # two beds were placed by hand: the rest of the family goes to the same house if it can
    assert beds(six, near_far, [Lock("k", "far", "family", "heated_shelter", 2)])[0] == [("far", 4)]


def test_a_warm_group_still_gets_what_was_confirmed_but_last():
    groups = [group("warm", 5, "heated", 0, {"blankets": 5, "heated_shelter": 5}), group("cold", 5, "unheated", 0, {"blankets": 5})]
    p = plan(groups, [offer("o", "blankets", 7), offer("h", "heated_shelter", 5)])
    assert got(p, "blankets") == {"cold": 5, "warm": 2} and got(p, "heated_shelter") == {"warm": 5} and short(p) == {("warm", "blankets"): 3}


def test_too_much_was_locked():
    groups, offers = sonamarg()
    p = plan(groups, offers, [Lock("k", "shop-3", "family", "blankets", 14)])
    assert len(p.alerts) == 2 and "family" not in got(p, "blankets") and all(s.offer != "shop-3" for s in p.suggest)


def test_a_withdrawn_pledge_that_delivered_too_much():
    groups, offers = sonamarg(cancelled=True)
    p = plan(groups, offers, [Lock("k", "shop-3", "family", "blankets", 999, delivered=True)])
    assert any(a.startswith("shop-3:") for a in p.alerts)


def test_numbers_we_cannot_trust_stop_the_plan():
    groups, offers = sonamarg()
    for bad in (lambda: plan([group("g", 3, "outdoors", 0, None)], []), lambda: plan([group("g", 3, "outdoors", 0, {"blankets": -1})], []),
                lambda: plan([group("g", 3, "outdoors", 0, {"blankets": 2.5})], []), lambda: plan([group("g", None, "outdoors", 0, {})], []),
                lambda: plan(groups + groups[:1], offers), lambda: plan(groups, offers, [Lock("k", "shop-3", "nobody", "blankets", 1)]),
                lambda: plan(groups, offers, [Lock("k", "shop-3", "family", "meals", 1)])):
        try:
            bad()
        except ValueError:
            continue
        raise AssertionError("accepted")


if __name__ == "__main__":
    tests = [f for name, f in list(globals().items()) if name.startswith("test_")]
    for f in tests:
        f()
    print(len(tests), "tests passed")
