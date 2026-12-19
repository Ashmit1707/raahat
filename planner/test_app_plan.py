"""Run: python test_app_plan.py. The app's own rows in, lines the app can save out."""
import copy
import json

from app_plan import CELSIUS_IF_UNKNOWN, published_groups, suggest

NOW = "2026-12-19T10:00:00+00:00"


def group(id, people, place, exposure, vulnerable, **needs):
    return {"id": id, "incidentId": "i", "people": people, "place": place, "exposure": exposure, "vulnerable": vulnerable, "needs": needs}


def offer(id, resource, qty, place="Sonamarg"):
    return {"id": id, "incidentId": "i", "from": id, "place": place, "resource": resource, "qty": qty, "status": "active", "source": "seed"}


def report(id, at, subject, people=4, village="Gund", exposure="unheated", vulnerable=0, **more):
    return {"id": id, "at": f"2026-12-19T{at}:00+00:00", "subject": subject, "people": people, "village": village, "exposure": exposure,
            "vulnerable": vulnerable, "needs": {"meals": people}, **more}


GROUPS = [group("drivers", 12, "Sonamarg", "outdoors", 0, blankets=12, meals=12), group("family", 6, "Sonamarg", "unheated", 2, blankets=6, shelter=6),
          group("pilgrims", 8, "Sonamarg", "heated", 1, meals=8)]
OFFERS = [offer("shop-3", "blankets", 12), offer("hall", "blankets", 12, "Gund"), offer("dhaba", "meals", 20), offer("hotel", "shelter", 6)]


def mark(lines, status):
    return [{**a, "status": status} for a in lines]


def short(p):
    return {(r["groupId"], r["resource"]): r["qty"] for r in p["short"]}


def fails(*a, **k):
    try:
        suggest(*a, **k)
    except ValueError:
        return True


def test_the_rehearsal():
    p = suggest(GROUPS, OFFERS, [], None, NOW, -8)
    assert sum(a["qty"] for a in p["lines"]) == 44 and not p["short"] and not p["alerts"] and not p["dropped"]
    assert all(set(a) == {"id", "offerId", "groupId", "resource", "qty", "status"} for a in p["lines"])
    assert set(p["reasons"]) == {a["id"] for a in p["lines"]}
    approved = mark(p["lines"], "approved")
    cut = [a for a in approved if a["offerId"] != "shop-3"]
    assert 18 - sum(a["qty"] for a in cut if a["resource"] == "blankets") == 12
    p = suggest(GROUPS, OFFERS, ["shop-3"], approved, NOW, -8)
    assert short(p) == {("drivers", "blankets"): 6} and p["dropped"] == ["e-shop-3-drivers-blankets"]
    assert p["lines"][:len(cut)] == cut                                     # what was approved is untouched and keeps its order
    more = OFFERS + [offer("new", "blankets", 6)]
    p = suggest(GROUPS, more, ["shop-3"], p["lines"], NOW, -8)
    assert not p["short"]
    done = mark(p["lines"], "delivered")
    p = suggest(GROUPS, more, ["shop-3", "new"], done, NOW, -8)             # what arrived stays, also after the pledge is withdrawn
    assert p["lines"] == done and not p["short"] and not p["dropped"]


def test_edited_lines_stay_and_ids_never_clash():
    edited = {"id": "e-dhaba-drivers-meals", "offerId": "dhaba", "groupId": "drivers", "resource": "meals", "qty": 5, "status": "proposed", "manual": True}
    old = {"id": "p1", "offerId": "dhaba", "groupId": "pilgrims", "resource": "meals", "qty": 1, "status": "proposed"}
    p = suggest(GROUPS, OFFERS, [], [edited, old], NOW, -8)
    ids = [a["id"] for a in p["lines"]]
    assert p["lines"][0] == edited and "p1" not in ids and len(set(ids)) == len(ids) and "e-dhaba-drivers-meals-2" in ids
    assert sum(a["qty"] for a in p["lines"] if a["groupId"] == "drivers" and a["resource"] == "meals") == 12
    assert suggest(GROUPS, OFFERS, [], p["lines"], NOW, -8)["lines"] == p["lines"]          # running again changes nothing


def test_everyone_gets_a_share():
    two = [group("mohalla", 15, "Kullan", "unheated", 0, meals=15), group("hostel", 30, "Kullan", "unheated", 0, meals=30)]
    p = suggest(two, [offer("kitchen", "meals", 15, "Kullan")], [], [], NOW, -8)
    got = {a["groupId"]: a["qty"] for a in p["lines"]}
    assert got in ({"mohalla": 4, "hostel": 11}, {"mohalla": 5, "hostel": 10}), got


def test_groups_of_a_published_incident():
    rows = [report("c", "08:00", "x", 9, caller="k1"), report("a", "06:00", "y", 5, "Kangan", vulnerable=2), report("b", "07:00", "x", 20, caller="k1"),
            report("d", "09:00", "x", 12, exposure="outdoors", caller="k2")]
    a, b = published_groups("d-a", {"draft": {"reports": rows}})
    assert (a["id"], a["place"], a["people"], a["vulnerable"], a["needs"]) == ("d-a:1", "Kangan", 5, 2, {"meals": 5})
    assert (b["id"], b["people"], b["exposure"], b["needs"]) == ("d-a:2", 12, "outdoors", {"meals": 12})        # 20 was corrected to 9, k2 says 12
    assert b["at"].startswith("2026-12-19T07")
    confirmed = published_groups("d-a", {"draft": {"reports": rows}, "details": {"groupNeeds": [{"meals": 0}, {"blankets": 3}]}})
    assert [g["needs"] for g in confirmed] == [{"meals": 0}, {"blankets": 3}]


def test_waiting_counts_and_unknown_times_lose_nobody_their_turn():
    two = [group("a", 4, "Gund", "unheated", 0, meals=1), group("b", 4, "Gund", "unheated", 0, meals=1)]
    one = [offer("o", "meals", 1, "Gund")]
    two[0]["at"], two[1]["at"] = "2026-12-19T09:00:00Z", "2026-12-19T04:00:00.000Z"
    assert suggest(two, one, [], [], NOW, -8)["lines"][0]["groupId"] == "b"
    two[0]["at"] = "04:40"                                                  # the demo's clock times have no date
    p = suggest(two, one, [], [], NOW, -8)
    assert p["lines"][0]["groupId"] == "a" and p["assumed"] == ["time of first report not known, counted as the earliest one here: a"]
    two[1]["at"] = "2026-12-25T00:00:00Z"                                   # a clock that runs ahead counts as now
    assert "waiting 0.0 h" in suggest(two, one, [], [], NOW, -8)["short"][0]["why"]


def test_no_forecast():
    for unknown in (None, float("nan"), "cold", True):
        p = suggest(GROUPS, OFFERS, [], [], NOW, unknown)
        assert p["assumed"][0] == f"no forecast: we assume {CELSIUS_IF_UNKNOWN} C"
        assert p["lines"] == suggest(GROUPS, OFFERS, [], [], NOW, CELSIUS_IF_UNKNOWN)["lines"]


def test_alerts_use_the_apps_words():
    p = suggest([GROUPS[1]], [offer("x", "shelter", 4), offer("y", "shelter", 4)], [], [], NOW, -8)
    assert p["alerts"][0]["about"] == "family" and "agree to split" in p["alerts"][0]["text"]
    over = {"id": "k", "offerId": "x", "groupId": "family", "resource": "shelter", "qty": 9, "status": "proposed", "manual": True}
    text = json.dumps(suggest([GROUPS[1]], [offer("x", "shelter", 4)], [], [over], NOW, -8)["alerts"])
    assert "heated_shelter" not in text and "more is promised" in text


def test_input_is_never_changed_and_can_be_sent_as_json():
    lines = suggest(GROUPS, OFFERS, [], [], NOW, -8)["lines"]
    before = copy.deepcopy((GROUPS, OFFERS, lines))
    p = suggest(GROUPS, OFFERS, ["shop-3"], lines, NOW, -8)
    assert (GROUPS, OFFERS, lines) == before and json.loads(json.dumps(p)) == p


def test_wrong_input_stops_the_plan():
    g, o = GROUPS[1], OFFERS[0]
    line = {"id": "k", "offerId": "shop-3", "groupId": "family", "resource": "blankets", "qty": 2, "status": "approved"}
    for bad in ({**g, "exposure": "tent"}, {**g, "needs": {"fuel": 1}}, {**g, "needs": {"meals": True}}, {**g, "needs": None}, {**g, "people": 0},
                {**g, "people": "6"}, {**g, "vulnerable": None}, {**g, "vulnerable": -1}, {k: v for k, v in g.items() if k != "exposure"}, None):
        assert fails([bad], OFFERS, [], [], NOW, -8), bad
    for bad in ({**o, "qty": 1.5}, {**o, "qty": -1}, {**o, "resource": "fuel"}, {}, "shop-3"):
        assert fails([g], [bad], [], [], NOW, -8), bad
    for bad in ({**line, "status": "maybe"}, {**line, "qty": 0}, {**line, "offerId": "nobody"}, {**line, "resource": "meals"}, {"id": "k"}):
        assert fails([g], OFFERS, [], [bad], NOW, -8), bad
    assert fails([g, g], OFFERS, [], [], NOW, -8) and fails([g], OFFERS, [], [line, line], NOW, -8) and fails([g], OFFERS, [], [], "today", -8)
    assert suggest([], [], [], [], NOW)["lines"] == []


if __name__ == "__main__":
    tests = [f for name, f in list(globals().items()) if name.startswith("test_")]
    for f in tests:
        f()
    print(len(tests), "tests passed")
