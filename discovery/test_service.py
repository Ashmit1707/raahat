"""In-process API checks. No AWS credentials or listeners required."""
import copy
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
import service

client = TestClient(service.app)
auth = {"x-relief":"test"}
hub = "sonamarg-avalanche"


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

