"""In-process API checks. No AWS credentials or listeners required."""
import copy
import time
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
import service

client = TestClient(service.app)
auth = {"x-relief":"test"}
hub = "sonamarg-avalanche"


@pytest.fixture(autouse=True)
def forecasts(monkeypatch):
    """No test asks the weather service: by default there is no forecast."""
    asked = []
    def fetch(*place):
        asked.append(place)
        raise OSError("offline")
    monkeypatch.setattr(service.forecast,"fetch",fetch)
    monkeypatch.setattr(service.forecast,"found",{})
    monkeypatch.delenv("RAAHAT_FORECAST",raising=False)
    return asked


@pytest.fixture(autouse=True)
def state(monkeypatch):
    data = dict(version=0,reports=[],pins={},published={},offers=dict(added=[],cancelled=[]),plans={},receipts={})
    def save(value):
        value["version"] += 1
        data.update(copy.deepcopy(value))
    monkeypatch.setattr(service,"cloud",False)
    monkeypatch.setenv("RELIEF_SECRET","test")
    monkeypatch.setattr(service,"seed",lambda:dict(groups=[],offers=[],reports=[],labels={},calls=[],incidents=[]))
    monkeypatch.setattr(service,"load",lambda:copy.deepcopy(data))
    monkeypatch.setattr(service,"save",save)
    return data


def request():
    return dict(id=str(uuid4()),receipt=str(uuid4()),village="Gund",kind="road",people=4,
                vulnerable=1,exposure="unheated",needs={"blankets":6},lang="hi",at="2026-12-18T09:00:00Z")


def publish(row):
    did = "d-"+row["id"]
    payload = dict(hubId=hub,draft=dict(id=did,reports=[row]))
    result = client.post("/coordinator/incidents",headers=auth,json=dict(version=1,key="published",value={did:payload}))
    assert result.status_code == 200
    return did


def test_private_routes():
    assert client.get("/coordinator/board").status_code==403
    assert client.post("/providers/discover",json={}).status_code==403
    assert client.get("/coordinator/board",headers=auth).status_code==200


def test_status_privacy_and_retry(state):
    row = request()
    for _ in range(2):
        assert client.post("/reports",json=row).status_code==200
    assert len(state["reports"])==1
    url = "/reports/"+row["id"]+"/status"
    headers = {"x-receipt":row["receipt"]}
    assert client.get(url).status_code==404
    assert client.get(url,headers=headers).json()["status"]=="received"
    assert not client.get("/incidents").json()
    iid = publish(row)
    assert client.get(url,headers=headers).json()["status"]=="reviewed"
    public = client.get("/incidents").json()[iid]
    assert public["needs"]==row["needs"]
    assert not {"reports","people","vulnerable","receipt","subject","summary"} & public.keys()


def test_unsafe_or_invalid_request(state):
    for invalid in [dict(lifeThreat=True),dict(vulnerable=6),dict(needs={"meals":-1}),dict(needs={})]:
        assert client.post("/reports",json={**request(),**invalid}).status_code==422
    assert not state["reports"]


def test_pledge_and_plan(state):
    row = request()
    client.post("/reports",json=row)
    iid = publish(row)
    offer = dict(id=str(uuid4()),receipt=str(uuid4()),supplier="S7",place="Gund",incidentId=iid,resource="blankets",qty=6)
    for _ in range(2):
        assert client.post("/coordinator/offers/confirm",headers=auth,json=offer).status_code==200
    assert len(state["offers"]["added"])==1
    assert client.get("/incidents").json()[iid]["needs"]["blankets"]==0
    line = dict(id="1",offerId=offer["id"],groupId=iid+":1",resource="blankets",qty=6,status="approved")
    def put(version,**changes):
        return client.put("/coordinator/plans/"+iid,headers=auth,json=dict(key="plans",version=version,value=[{**line,**changes}])).status_code
    assert put(2)==409
    assert put(3,qty=7)==422
    assert put(3,status="delivered")==422
    assert put(3)==200
    assert put(4,status="delivered")==200
    assert put(5)==422


def test_directory(monkeypatch):
    monkeypatch.setenv("RAAHAT_MODE","directory")
    monkeypatch.setenv("RAAHAT_DIRECTORY",str(service.root/"providers.json"))
    monkeypatch.setattr(service.main,"aws_client",lambda *_:pytest.fail("AWS access"))
    query = {"disaster_id":"x","location":{"latitude":34.3036,"longitude":75.2933},
             "resources":["blankets","meals","heated_shelter"]}
    result = client.post("/providers/discover",headers=auth,json=query).json()
    for group in result["groups"].values():
        assert group["providers"]
        assert all(row["availability"]=="unconfirmed" and row["url"] for row in group["providers"])


def test_coordinator_live_lookup_and_fallback(monkeypatch):
    from botocore.exceptions import ProfileNotFound
    monkeypatch.setenv("RAAHAT_MODE","live")
    monkeypatch.setenv("RAAHAT_DIRECTORY",str(service.root/"providers.json"))
    query = dict(disaster_id="snow", location=dict(latitude=34.30,longitude=75.29), resources=["meals"])
    calls = []

    class Location:
        def search_nearby(self, **params):
            calls.append(params["QueryRadius"])
            return {"ResultItems":[dict(PlaceId=str(i), Title=f"Kitchen {i}", Position=[75.29,34.305+i/1000],
                Categories=[{"Id":"restaurant"}]) for i in range(14)]}

        def calculate_route_matrix(self, **params):
            calls.append(len(params["Destinations"]))
            return {"RouteMatrix":[[{"Duration":60} for _ in params["Destinations"]]]}

    monkeypatch.setattr(service.main,"aws_client",lambda name:Location())
    assert client.post("/providers/discover",json=query).status_code == 403
    assert not calls
    response = client.post("/providers/discover",headers=auth,json=query)
    result = response.json()
    assert result["live"] and response.headers["cache-control"] == "no-store"
    assert calls == [10000,10]
    providers = result["groups"]["meals"]["providers"]
    assert any(p["source"]=="amazon" and p["travel_seconds"]==60 for p in providers)
    assert all(p["availability"]=="unconfirmed" for p in providers)

    def unavailable(name):
        raise ProfileNotFound(profile="raahat")
    monkeypatch.setattr(service.main,"aws_client",unavailable)
    result = client.post("/providers/discover",headers=auth,json=query).json()
    assert result["warnings"] == ["places_unavailable"]
    assert {p["source"] for p in result["groups"]["meals"]["providers"]} == {"directory"}


def call(caller, **changes):
    row = {**request(),"caller":caller,**changes}
    assert client.post("/reports",json=row).status_code==200
    return row


def test_same_caller_is_one_group(state):
    first = call("+91 90000 00001",people=20,needs={"blankets":20})
    for spelling in ["9000000001","090000-00001","९००००००००१"]*10:
        call(spelling,people=12,needs={"blankets":12})
    call("9000000002")
    rows = state["reports"]
    assert len({r["subject"] for r in rows[:31]})==1 and rows[31]["subject"]!=rows[0]["subject"]
    state["published"]["d-x"] = dict(hubId=hub,draft=dict(id="d-x",reports=rows[:31]))
    assert [g["needs"] for g in service.groups(state,"d-x")]==[{"blankets":12}]
    assert "9000000001" not in repr(state) and "90000 00001" not in repr(state)
    assert first["id"]==rows[0]["id"]


def test_one_caller_for_several_groups(state):
    call("9000000001")
    call("9000000001",village="Kangan")
    call("9000000001",another=True)
    call("9000000001")  # unclear which of the two Gund groups is meant
    assert len({r["subject"] for r in state["reports"]})==4


def test_other_group_first(state):
    # A phone that was offline may deliver its second report before its first.
    call("9000000001",another=True)
    call("9000000001")
    assert len({r["subject"] for r in state["reports"]})==2


def test_unknown_caller_or_missing_key(state, monkeypatch, caplog):
    for caller in (None,"","-"):
        call(caller)
    monkeypatch.delenv("RELIEF_SECRET")
    call("9000000001")
    assert "RELIEF_SECRET" in caplog.text
    assert all(r["subject"]==r["id"] and "caller" not in r for r in state["reports"])


def test_caller_stays_private(state):
    row = call("9000000001")
    who = state["reports"][0]["caller"]
    status = client.get("/reports/"+row["id"]+"/status",headers={"x-receipt":row["receipt"]})
    iid = publish(row)
    public = client.get("/incidents")
    assert iid in public.json()
    for text in (status.text,public.text):
        assert who not in text and "caller" not in text and "9000000001" not in text
    assert client.get("/coordinator/board").status_code==403


def test_groups_match_the_app(state):
    import json
    example = json.loads((service.root.parent/"web/tests/groups.json").read_text("utf8"))
    for rows in (example["reports"],example["reports"][::-1]):
        state["published"]["d-x"] = dict(hubId=hub,draft=dict(id="d-x",reports=rows))
        assert [g["needs"] for g in service.groups(state,"d-x")]==example["needs"]


def test_quick_corrections_keep_their_order(state):
    for people in range(1,31):
        assert client.post("/reports",json={**request(),"caller":"9000000001","vulnerable":0,"people":people,"needs":{"blankets":people}}).status_code==200
    times = [r["at"] for r in state["reports"]]
    assert times == sorted(set(times))
    state["published"]["d-x"] = dict(draft=dict(reports=state["reports"]))
    assert [g["needs"] for g in service.groups(state,"d-x")] == [{"blankets":30}]


def meals_for_two_groups(state, stock=15):
    rows = [request() for _ in range(2)]
    for row, people, caller in zip(rows,(15,30),("9000000001","9000000002")):
        row.update(people=people,vulnerable=0,needs={"meals":people},caller=caller)
        assert client.post("/reports",json=row).status_code==200
    draft = dict(id="d-two",reports=state["reports"])
    sent = dict(version=state["version"],key="published",value={"d-two":dict(hubId=hub,draft=draft)})
    assert client.post("/coordinator/incidents",headers=auth,json=sent).status_code==200
    offer = dict(id=str(uuid4()),receipt=str(uuid4()),incidentId="d-two",resource="meals",qty=stock,place="Gund",supplier="Dhaba")
    assert client.post("/offers",json=offer).status_code==200
    return "/coordinator/suggest/d-two"


def test_suggestion_shares_a_shortage_and_saves_nothing(state, forecasts):
    url = meals_for_two_groups(state)
    assert client.post(url,json={}).status_code==403
    before = copy.deepcopy(state)
    got = client.post(url,headers=auth,json={}).json()
    assert state==before and got["version"]==state["version"]
    assert {a["groupId"]:a["qty"] for a in got["lines"]}=={"d-two:1":5,"d-two:2":10}
    assert set(got["reasons"])=={a["id"] for a in got["lines"]}
    assert got["celsius"] is None and got["assumed"]==["no forecast: we assume -7 C"]
    assert sum(s["qty"] for s in got["short"])==30
    def put(version, lines):
        return client.put("/coordinator/plans/d-two",headers=auth,json=dict(version=version,key="plans",value=lines)).status_code
    approved = [{**a,"status":"approved"} for a in got["lines"]]
    assert put(got["version"],approved)==200
    assert put(got["version"],got["lines"])==409          # an older suggestion cannot undo an approval
    assert state["plans"]["d-two"]==approved
    assert client.post(url,headers=auth,json={}).json()["lines"]==approved
    assert len(forecasts)==1                               # a failure is not asked again at once


def test_suggestion_for_a_seeded_incident_and_wrong_input(state, monkeypatch):
    group = dict(id="g",incidentId=hub,people=6,place="Gund",exposure="unheated",vulnerable=2,needs={"blankets":6})
    offer = {"id":"o","incidentId":hub,"from":"Shop","place":"Gund","resource":"blankets","qty":4,"status":"active","source":"seed"}
    monkeypatch.setattr(service,"seed",lambda:dict(groups=[group],offers=[offer],reports=[],labels={},calls=[],incidents=[hub]))
    monkeypatch.setattr(service.forecast,"fetch",lambda *place:-11.6)
    got = client.post("/coordinator/suggest/"+hub,headers=auth,json={}).json()
    assert got["celsius"]==-11.6 and sum(a["qty"] for a in got["lines"])==4
    assert all(", -12 C," in why for why in got["reasons"].values())
    assert client.post("/coordinator/suggest/unknown",headers=auth,json={}).status_code==404
    group["people"] = -1
    wrong = client.post("/coordinator/suggest/"+hub,headers=auth,json={})
    assert wrong.status_code==422 and "Cannot plan" in wrong.json()["detail"]


def test_forecast_is_kept_and_never_holds_up_planning(monkeypatch):
    weather, calls = service.forecast, []
    monkeypatch.setattr(weather,"fetch",lambda *place:calls.append(place) or -3.5)
    assert [weather.coldest(hub),weather.coldest(hub)]==[-3.5,-3.5] and len(calls)==1
    assert weather.coldest("another-hub") is None
    monkeypatch.setattr(weather,"WAIT",.1)
    for answer in (lambda *p:time.sleep(1),lambda *p:float("nan"),lambda *p:"cold",lambda *p:999):
        weather.found.clear()
        monkeypatch.setattr(weather,"fetch",answer)
        start = time.monotonic()
        assert weather.coldest(hub) is None and time.monotonic()-start<.8
