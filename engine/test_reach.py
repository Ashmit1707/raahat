"""Run: python test_reach.py"""
import math

import rules as R
from reach import Roads, band, km_of, main_place, reach, spans
from records import Group, Offer, Records


def roads(*says, hour=0, **more):
    return Roads({" to ".join(s): [(hour, v)] for s, v in zip(R.STRETCHES, says) if v}, **more)


def offer(place="gund", item="blankets", until=12, **more):
    return Offer("O1", ["x"], item, more.pop("quantity", 5), 5, place, until, "Somebody", more.pop("kind", "household"), more.pop("confirmed", True), **more)


def group(place="sonamarg", situation="cold_vehicle"):
    return Group("R1", "a", 0, 0, place=place, situation=situation)


OPEN = roads("open", "open", "open", "open")


def test_range_and_order_of_road_states():
    ok, slow = (reach(offer(), group(), r, 1) for r in (OPEN, roads("slow", "slow", "slow", "slow")))
    assert ok.ok and slow.ok and ok.low < ok.high < slow.high and ok.risk == slow.risk == 0 and "estimate only" in ok.about


def test_closed_road_in_between_stops_it_but_not_on_the_other_side():
    r = roads("closed", "open", "open", "open")
    assert not reach(offer("kangan"), group(), r, 1).ok and reach(offer("gund"), group(), r, 1).ok
    assert reach(offer("gund"), group("gund"), roads("closed", "closed"), 1).ok             # same village
    near = reach(offer("cherwan"), group("mamar"), r, 1)
    assert near.ok and near.risk >= 3 and "on foot" in near.notes[0]


def test_latest_news_counts_and_future_news_does_not():
    r = Roads({"gund to gagangir": [(0, "open"), (5, "closed")]})
    assert reach(offer("gund"), group(), r, 4).ok and not reach(offer("gund"), group(), r, 5).ok


def test_old_or_missing_news_widens_the_range_and_adds_risk():
    fresh, old, none = (reach(offer(until=30), group(), r, 5) for r in (roads("open", "open", "open", hour=4), OPEN, Roads({})))
    assert fresh.high < old.high == none.high and fresh.risk < old.risk


def test_expiry_uses_the_slow_end():
    assert not reach(offer(until=1.3), group(), OPEN, 1).ok
    tight = reach(offer(until=2), group(), OPEN, 1)
    assert tight.ok and "may be too late" in tight.notes


def test_conditions_and_doubts():
    assert reach(offer(confirmed=False), group(), OPEN, 1).risk == 2
    assert "giver says: families only" in reach(offer(condition="families only"), group(), OPEN, 1).notes
    assert reach(offer(condition="only in daylight", until=30), group(), OPEN, 1, oclock=22).low > 9
    assert not reach(offer("gund", condition="only if the road is open"), group("kullan"), roads("open", "blocked"), 1).ok
    chains = roads("chains_only")
    assert reach(offer("kangan"), group("gund"), chains, 1).risk > reach(offer("kangan", kind="army_camp"), group("gund"), chains, 1).risk
    assert not reach(offer(), group(), OPEN, 1, refused={("O1", "R1")}).ok


def test_warm_people_are_not_moved():
    assert not reach(offer(item="heated_shelter"), group(situation="warm_room"), OPEN, 1).ok
    assert reach(offer(item="heated_shelter"), group(situation=None), OPEN, 1).ok


def test_unknown_place_needs_a_call():
    got = reach(offer(), group(place=None), OPEN, 1, fallback="sonamarg")
    assert got.ok and got.call_first and not reach(offer(), group(place=None), OPEN, 1).ok
    rec = Records()
    rec.groups = {"R1": group("gund"), "R2": group("baltal"), "R3": group("baltal"), "R4": group(None)}
    assert main_place(rec) == "baltal" and main_place(Records()) is None


def test_real_trips_pull_the_range():
    r = roads(None, None, "slow", None)
    before = r.drive(32.5, 45, 1)
    for n, times in enumerate((5, 6)):
        r.left(n, 1, "gagangir", "sonamarg")
        r.arrived(n, 1 + times * 15 / 60)
    assert [round(x, 6) for x in r.slowdowns(2, 2.6)] == [5, 6]
    low, high, *_, trips = r.drive(32.5, 45, 2.6)
    assert trips == 2 and low <= 5.5 * .25 <= high and low > before[0] and high > before[1]
    assert r.slowdowns(2, 2.6 + R.TRIPS_COUNT_FOR_H) == []                                  # forgotten after a while
    r.reports["gagangir to sonamarg"].append((2.55, "open"))
    assert r.slowdowns(2, 2.6) == []                                                        # or when the road changes


def test_phone_position():
    assert all(abs(km_of(*at) - R.KM[p]) < 0.01 for p, at in R.AT.items())
    assert km_of(34.08, 74.79) is None                                                      # Srinagar
    r = roads("slow", "slow", "slow", "slow")
    r.left("t", 1, "kangan", "gund", driver_h=1)
    early, late, _ = r.expect("t", 1.2)
    assert early > 1.5 and late >= 2.5
    r.seen("t", 2, *R.AT["cherwan"])                                                        # an hour for 4.9 km: far behind
    early, late, notes = r.expect("t", 2.1)
    assert early > 2.5 and not notes and "overdue: call the driver" in r.expect("t", late + .1)[2]
    r.seen("t", 2.1, 34.08, 74.79)
    r.seen("t", 2.2, *R.AT["cherwan"])
    assert len(r.trips["t"].points) == 2
    r.arrived("t", 4)
    r.arrived("t", 9)                                                                       # tapped twice
    assert r.trips["t"].arrived == 4 and "overdue: call the driver" not in r.expect("t", 10)[2]


def test_driver_who_disagrees_is_asked():
    r = roads("open")
    r.left("t", 1, "kangan", "gund", driver_h=5)
    assert "ask why" in r.expect("t", 1)[2][0]


def test_forgotten_and_wrong_taps():
    closed = roads("closed")
    assert closed.left("t", 1, "kangan", "gund").expected[1] > 5                            # left anyway: no crash
    r = roads("open", hour=0)
    r.seen("x", 1, *R.AT["gund"])
    r.arrived("x", 1)                                                                       # never heard of it
    r.left("t", 1, "kangan", "gund")
    r.seen("t", 1.3, *R.AT["mamar"])
    r.seen("t", 1.35, *R.AT["gund"])                                                        # 12 km in 3 minutes
    r.seen("t", 1.2, *R.AT["cherwan"])                                                      # heard late
    r.left("t", 2, "kangan", "gund")                                                        # tapped again
    assert [round(k) for _, k in r.trips["t"].points] == [0, 5, 10] and r.trips["t"].left == 1
    r.arrived("t", 1.1)                                                                     # before the last position
    assert r.trips["t"].arrived is None
    r.seen("t", 1.8, *R.AT["gund"])                                                         # there, but forgot to tap
    assert r.trips["t"].arrived == 1.8 and r.expect("t", 9) == (1.8, 1.8, [])
    r.left("late tap", 1.9, "kangan", "gund")
    r.arrived("late tap", 2)
    assert len(r.slowdowns(0, 2)) == 1
    r.left("gave up", 2, "kangan", "gund")
    r.gave_up("gave up", 2.5)
    assert r.expect("gave up", 9)[2] == []


def test_one_bad_trip_does_little():
    good, bad = roads("open"), roads("open")
    for r, last in ((good, 1.5), (bad, 2.9)):
        for n, h in enumerate((1.5, 1.5, last)):
            r.left(n, 1, "kangan", "gund")
            r.arrived(n, h)
    assert bad.drive(0, 21.4, 2.9) == good.drive(0, 21.4, 2.9)


def test_small_things():
    assert [i for i, _ in spans(45, 0)] == [2, 1, 0] and spans(5, 5) == [] and math.isclose(sum(k for _, k in spans(0, 68.5)), 68.5)
    assert band(.2, .9) == "under 1 h" and band(.9, 2.6) == "1 to 3 h" and band(.1, 1.4) == "up to 1.5 h"


if __name__ == "__main__":
    tests = [f for name, f in list(globals().items()) if name.startswith("test_")]
    for f in tests:
        f()
    print(len(tests), "tests passed")
