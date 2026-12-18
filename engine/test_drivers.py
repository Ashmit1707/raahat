"""Run: python test_drivers.py"""
import copy
import random

import rules as R
from drivers import known, news, night, position, replay, testset
from reach import Roads, km_of

X = testset.make({"scene": "pass_blizzard_families", "seed": 3})       # a demo scene
EVENTS, TRUTH = night(X)
NEWS = news(X)
COMMON = {"id", "type", "hour", "heard", "trip"}
SHOWN = {"trip_left": {"from", "to", "driver_h"}, "trip_seen": {"lat", "lon"}, "trip_arrived": set(), "trip_failed": {"reason"}}


def event(id, kind, hour, heard=None, trip="t", **more):
    return {"id": id, "type": kind, "hour": hour, "heard": heard or hour, "trip": trip, **more}


def left(id="1", hour=1, heard=None, trip="t", **more):
    return event(id, "trip_left", hour, heard, trip, **{"from": "kangan", "to": "gund", "driver_h": None} | more)


def points(roads):
    return {t.id: (t.points, t.arrived) for t in roads.trips.values()}


def test_same_seed_same_night():
    assert night(testset.make({"scene": "pass_blizzard_families", "seed": 3})) == (EVENTS, TRUTH)
    assert night(testset.make({"scene": "pass_blizzard_families", "seed": 4}))[0] != EVENTS


def test_events_never_carry_hidden_truth():
    assert EVENTS and all(set(e) == COMMON | SHOWN[e["type"]] for e in EVENTS)


def test_times_make_sense():
    assert all(e["heard"] >= e["hour"] >= TRUTH[e["trip"]]["left"] - 0.001 for e in EVENTS)
    assert all(e["hour"] >= TRUTH[e["trip"]]["end"] - 0.001 for e in EVENTS if e["type"] in ("trip_arrived", "trip_failed"))
    assert [e["heard"] for e in EVENTS] == sorted(e["heard"] for e in EVENTS)
    for t in TRUTH.values():
        hours = [h for h, _ in t["way"]]
        assert hours == sorted(hours) and (t["why"] or t["end"] > t["left"])


def test_no_leak_from_the_future_or_from_the_trip_itself():
    changed = 0
    for id, t in TRUTH.items():
        a, b, now = R.KM[t["from"]], R.KM[t["to"]], t["left"]
        before = known(EVENTS, NEWS, now, id).drive(a, b, now)
        other = copy.deepcopy(EVENTS)
        for e in other:                                         # spoil everything heard later, and all of this trip
            if e["heard"] > now or e["trip"] == id:
                e.update(hour=0.01, **({"lat": 34.2636, "lon": 74.9034} if e["type"] == "trip_seen" else {}))
        later_news = {k: v + [(now + 0.01, "closed")] for k, v in NEWS.items()}
        assert known(other, later_news, now, id).drive(a, b, now) == before
        changed += before != Roads(NEWS).drive(a, b, now)
    assert changed                                              # what was heard in time does count


def test_replay_survives_duplicates_and_disorder():
    clean, messy = Roads(NEWS), Roads(NEWS)
    replay(EVENTS, clean)
    shuffled = EVENTS + EVENTS
    random.Random(1).shuffle(shuffled)
    replay(shuffled, messy)
    assert points(clean) == points(messy)


def test_replay_odd_events():
    r = Roads({})
    skipped = replay([event("2", "trip_arrived", 2), left(heard=3), event("3", "trip_arrived", 2, trip="never left"),
                      left("4", 2.5, 4), event("5", "trip_failed", 5, reason="x"), left("6", trip="u", to="nowhere")], r)
    assert r.trips["t"].arrived == 2 and list(r.trips) == ["t"]
    assert sum(skipped.values()) == 3 and skipped["left twice"] == skipped["trip without a usable left"] == 1
    assert sum(replay([left()], Roads({"kangan to gund": [(0, "closed")]})).values()) == 0


def test_position_is_the_opposite_of_km_of():
    assert all(abs(km_of(*position(km)) - km) < 0.01 for km in (0, 7, 21.4, 30, 50, 68.5))


if __name__ == "__main__":
    tests = [f for name, f in list(globals().items()) if name.startswith("test_")]
    for f in tests:
        f()
    print(len(tests), "tests passed")
