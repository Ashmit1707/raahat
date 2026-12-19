"""Coordinator-only provider discovery. Run from the discovery directory."""
import math
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.responses import FileResponse
from mangum import Mangum
from pydantic import BaseModel, Field, TypeAdapter

ROOT = Path(__file__).parent
Resource = Literal["blankets", "meals", "water", "heated_shelter", "winter_clothing",
                   "medical_supplies", "ambulances"]
CATEGORIES = {
    "blankets": ["home_specialty_store", "department_store", "social_service"],
    "meals": ["restaurant", "catering_and_other_food_services", "gurdwara"],
    "water": ["grocery", "convenience_store"],
    "heated_shelter": ["hotel", "guest_house", "civic-community_center", "hostel"],
    "winter_clothing": ["clothing_and_accessories", "specialty_clothing_store", "camping-hiking_shop"],
    "medical_supplies": ["hospital", "drugstore_or_pharmacy"],
    "ambulances": ["ambulance_services", "hospital"],
}
AWS_ERRORS = (BotoCoreError, ClientError)
def coordinator(credentials: HTTPBasicCredentials | None = Depends(HTTPBasic(auto_error=False))):
    if os.getenv("RAAHAT_MODE", "simulation") == "simulation":
        return
    password = os.getenv("RAAHAT_PASSWORD")
    if not password:
        raise HTTPException(503, "Configure RAAHAT_PASSWORD")
    if not credentials or credentials.username != "coordinator" or not secrets.compare_digest(
        credentials.password.encode(), password.encode()
    ):
        raise HTTPException(401, "Coordinator access required", headers={"WWW-Authenticate": "Basic"})


app = FastAPI(title="Raahat provider discovery", dependencies=[Depends(coordinator)])
handler = Mangum(app, lifespan="off")


class Point(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)

    def position(self):
        return [self.longitude, self.latitude]

    def distance(self, other):
        lat, lon, lat2, lon2 = map(math.radians, [
            self.latitude, self.longitude, other.latitude, other.longitude
        ])
        a = math.sin((lat2-lat)/2)**2 + math.cos(lat)*math.cos(lat2)*math.sin((lon2-lon)/2)**2
        return 12742 * math.asin(min(1, math.sqrt(a)))


class Search(BaseModel):
    disaster_id: str = Field(min_length=1, max_length=100)
    location: Point
    resources: list[Resource] = Field(min_length=1, max_length=len(CATEGORIES))


class Provider(BaseModel):
    id: str
    name: str
    category: str
    location: Point
    capabilities: list[Resource]
    contact: str | None = None
    source: Literal["directory", "simulation", "amazon"] = "directory"
    updated_at: datetime | None = None
    area: str | None = None
    url: str | None = None


def directory(simulation):
    path = ROOT / "simulation.json" if simulation else os.getenv("RAAHAT_DIRECTORY")
    if not path:
        return []
    records = TypeAdapter(list[Provider]).validate_json(Path(path).read_bytes())
    for record in records:
        record.source = "simulation" if simulation else "directory"
    return records


def aws_client(service):
    profile = os.getenv("RAAHAT_LOCATION_PROFILE")
    client = boto3.Session(profile_name=profile).client if profile else boto3.client
    return client(service, region_name=os.getenv("AWS_REGION", "ap-south-1"),
                  config=Config(connect_timeout=2, read_timeout=3, retries={"total_max_attempts": 1}))


def nearby(client, location, resource, radius):
    result = client.search_nearby(
        QueryPosition=location.position(), QueryRadius=radius * 1000,
        Filter={"IncludeCategories": CATEGORIES[resource], "IncludeCountries": ["IND"]},
        MaxResults=30, AdditionalFeatures=["Contact"], IntendedUse="SingleUse"
    )
    for item in result.get("ResultItems", []):
        if not all(item.get(k) for k in ("PlaceId", "Title", "Position", "Categories")):
            continue
        categories = {c["Id"] for c in item["Categories"]}
        matches = [key for key, values in CATEGORIES.items() if categories.intersection(values)]
        if resource not in matches:
            continue
        lon, lat = item["Position"]
        contacts = item.get("Contacts", {})
        contact = next((entry["Value"] for kind in ("Phones", "Emails", "Websites")
                        for entry in contacts.get(kind, []) if entry.get("Value")), None)
        yield Provider(id="aws:" + item["PlaceId"], name=item["Title"],
                       category=next(c for c in CATEGORIES[resource] if c in categories),
                       location=Point(latitude=lat, longitude=lon), capabilities=matches,
                       contact=contact, source="amazon")


def unique(records):
    found = {}
    for record in records:
        key = "".join(c for c in record.name.casefold() if c.isalnum())
        existing = found.get(record.id)
        if not existing and key:
            existing = next((p for p in found.values()
                             if key == "".join(c for c in p.name.casefold() if c.isalnum())
                             and p.location.distance(record.location) <= 0.1), None)
        if existing:
            existing.capabilities = sorted(set(existing.capabilities + record.capabilities))
            existing.contact = existing.contact or record.contact
        else:
            found[record.id] = record.model_copy()
    return list(found.values())


def durations(origin, candidates):
    result = aws_client("geo-routes").calculate_route_matrix(
        Origins=[{"Position": origin.position()}],
        Destinations=[{"Position": p.location.position()} for p in candidates],
        RoutingBoundary={"Unbounded": True}, TravelMode="Car"
    )
    return {p.id: cell["Duration"] for p, cell in zip(candidates, result["RouteMatrix"][0])
            if not cell.get("Error") and "Duration" in cell}


@app.get("/")
def index():
    return FileResponse(ROOT / "index.html", headers={"Cache-Control": "no-store"})


@app.post("/providers/discover")
def discover(query: Search, response: Response):
    response.headers["Cache-Control"] = "no-store"
    simulation = os.getenv("RAAHAT_MODE", "simulation") == "simulation"
    if not simulation and os.getenv("RAAHAT_MODE") not in ("live","directory"):
        raise HTTPException(503, "Unknown discovery mode")
    records = directory(simulation)
    warnings = []
    places = None
    live = os.getenv("RAAHAT_MODE") == "live"
    if live:
        try:
            places = aws_client("geo-places")
        except AWS_ERRORS:
            warnings.append("places_unavailable")

    groups = {}
    for resource in dict.fromkeys(query.resources):
        leads = [p for p in records if resource in p.capabilities]
        for radius in (10, 30, 60):
            if places:
                try:
                    leads.extend(nearby(places, query.location, resource, radius))
                except AWS_ERRORS:
                    warnings.append("places_unavailable")
                    places = None
            candidates = unique(p for p in leads if query.location.distance(p.location) <= radius)
            if len(candidates) >= 5:
                break

        def rank(p):
            return (p.source == "amazon", query.location.distance(p.location), p.id)

        candidates = sorted(candidates, key=rank)[:20]
        times = {}
        routable = [p for p in candidates if not p.area][:10]
        if routable and live:
            try:
                times = durations(query.location, routable)
            except AWS_ERRORS:
                pass
            if len(times) < len(routable):
                warnings.append("routes_incomplete")
        candidates.sort(key=lambda p: (p.source == "amazon", times.get(p.id, math.inf),
                                        query.location.distance(p.location), p.id))
        groups[resource] = {
            "radius_km": radius,
            "providers": [
                {**p.model_dump(), "distance_km": round(query.location.distance(p.location), 2),
                 "travel_seconds": times.get(p.id), "accessibility": "unknown",
                 "availability": "unconfirmed",
                 "reason": "category_match" if p.source == "amazon" or p.area else "listed_capability"}
                for p in candidates[:10]
            ]
        }
    return {"disaster_id": query.disaster_id, "simulation": simulation, "live": live, "groups": groups,
            "retrieved_at": datetime.now(timezone.utc), "warnings": sorted(set(warnings))}
