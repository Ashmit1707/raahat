import boto3
import pytest
from botocore.stub import Stubber
from fastapi.testclient import TestClient

import main

client = TestClient(main.app)
url = "/providers/discover"
query = {"disaster_id": "snow", "location": {"latitude": 34.267, "longitude": 74.91},
         "resources": ["blankets", "meals", "water"]}


@pytest.fixture(autouse=True)
def simulation(monkeypatch):
    monkeypatch.setenv("RAAHAT_MODE", "simulation")


def test_corridor():
    result = client.post(url, json={**query, "resources": list(main.CATEGORIES)}).json()
    assert result["simulation"]
    assert result["groups"]["blankets"]["radius_km"] == 30
    assert result["groups"]["ambulances"]["radius_km"] == 60
    for resource, group in result["groups"].items():
        rows = group["providers"]
        assert rows and len({row["id"] for row in rows}) == len(rows) <= 10
        assert all(resource in row["capabilities"] and row["availability"] == "unconfirmed"
                   and row["travel_seconds"] is None for row in rows)


@pytest.mark.parametrize("invalid", [{"resources": []}, {"resources": ["unknown"]},
                                      {"location": {"latitude": 92, "longitude": 20}}])
def test_invalid(invalid):
    assert client.post(url, json={**query, **invalid}).status_code == 422


def test_remote_area():
    body = {**query, "location": {"latitude": 0, "longitude": 0}}
    assert all(not g["providers"] for g in client.post(url, json=body).json()["groups"].values())


def test_aws(monkeypatch):
    monkeypatch.setenv("RAAHAT_MODE", "live")
    monkeypatch.delenv("RAAHAT_DIRECTORY", raising=False)
    monkeypatch.setenv("RAAHAT_PASSWORD", "test")
    assert client.post(url, json=query).status_code == 401
    services = {name: boto3.client(name, region_name="ap-south-1", aws_access_key_id="dummy",
                                  aws_secret_access_key="dummy") for name in ("geo-places", "geo-routes")}
    monkeypatch.setattr(main, "aws_client", services.__getitem__)
    rows = [{"PlaceId": str(i), "PlaceType": "PointOfInterest", "Title": "Kitchen "+str(i), "Position": [74.91, 34.27+i/1000],
             "Categories": [{"Id": "restaurant", "Name": "Restaurant"}]} for i in range(6)]
    rows[-1]["Title"] = "KITCHEN 4"
    rows[-1]["Position"] = [74.91, 34.2745]
    with Stubber(services["geo-places"]) as places, Stubber(services["geo-routes"]) as routes:
        places.add_response("search_nearby", {"PricingBucket": "Advanced", "ResultItems": rows + rows[:1]})
        routes.add_response("calculate_route_matrix", {
            "RouteMatrix": [[{"Duration": i, "Distance": 100} for i in [80, 60, 40, 20, 10]]],
            "RoutingBoundary": {"Unbounded": True}, "ErrorCount": 0, "PricingBucket": "Core"})
        body = {**query, "resources": ["meals"]}
        auth = ("coordinator", "test")
        result = client.post(url, json=body, auth=auth).json()
        group = result["groups"]["meals"]
        assert group["radius_km"] == 10 and len(group["providers"]) == 5
        assert group["providers"][0]["name"] == "Kitchen 4"
        places.add_response("search_nearby", {"PricingBucket": "Advanced", "ResultItems": rows})
        routes.add_client_error("calculate_route_matrix", "ThrottlingException")
        result = client.post(url, json=body, auth=auth).json()
        assert result["warnings"] == ["routes_incomplete"]
        assert result["groups"]["meals"]["providers"][0]["name"] == "Kitchen 0"
        places.add_client_error("search_nearby", "AccessDeniedException")
        assert client.post(url, json=body, auth=auth).json()["warnings"] == ["places_unavailable"]
