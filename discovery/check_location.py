"""Opt-in Amazon Location check. No raw place or routing data is written."""
import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

import main


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", required=True, action="store_true",
                        help="Allow three billable searches and one route matrix")
    parser.parse_args()
    region = "ap-south-1"
    session = boto3.Session(profile_name="raahat", region_name=region)
    config = Config(retries={"total_max_attempts": 1}, connect_timeout=5, read_timeout=15)
    places = session.client("geo-places", config=config)
    routes = session.client("geo-routes", config=config)
    origin = main.Point(latitude=34.3036, longitude=75.2933)
    now = datetime.now(timezone.utc)
    root = Path(__file__).resolve().parents[1]
    folder = root / "evidence"
    folder.mkdir(exist_ok=True)
    path = folder / now.strftime("location-%Y%m%dT%H%M%SZ.json")
    log = dict(started_utc=now.isoformat(), region=region, sdk=boto3.__version__,
               revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=root,text=True).strip(),
               origin="Sonamarg", retry_limit=0, checks=[])

    def record():
        path.write_text(json.dumps(log, indent=2)+"\n", encoding="utf8")

    def measure(name, action, **fields):
        entry = dict(check=name, **fields)
        log["checks"].append(entry)
        record()
        start = perf_counter()
        try:
            action(entry)
        except ClientError as exc:
            entry.update(error=exc.response["Error"]["Code"],
                         http=exc.response["ResponseMetadata"]["HTTPStatusCode"])
            print(exc.response["Error"]["Message"][:300])
        except Exception as exc:
            entry["error"] = type(exc).__name__
        finally:
            entry["elapsed_ms"] = round(1000*(perf_counter()-start))
            record()
            print(entry, flush=True)

    def capture(parsed, **kwargs):
        current = log["checks"][-1]
        current["http"] = parsed["ResponseMetadata"]["HTTPStatusCode"]
        if "ResultItems" in parsed:
            current["returned"] = len(parsed["ResultItems"])

    for client in (places,routes):
        client.meta.events.register("after-call.*.*", capture)
    targets = {}
    for resource, radius in [("blankets",60),("meals",10),("heated_shelter",10)]:
        def search(entry):
            rows = main.unique(main.nearby(places,origin,resource,radius))
            entry.update(matches=len(rows), with_contact=sum(bool(p.contact) for p in rows))
            if rows:
                nearest = min(rows,key=lambda p: origin.distance(p.location))
                targets.setdefault(nearest.id, nearest)
        measure("SearchNearby",search,resource=resource,radius_km=radius,
                categories=main.CATEGORIES[resource],max_results=30)

    destinations = [p.location for p in targets.values()]
    if not destinations:
        destinations = [main.Point(latitude=34.2586,longitude=75.0655)]
    def matrix(entry):
        result = routes.calculate_route_matrix(
            Origins=[{"Position":origin.position()}],
            Destinations=[{"Position":p.position()} for p in destinations],
            RoutingBoundary={"Unbounded":True},TravelMode="Car")
        cells = result["RouteMatrix"][0]
        entry["durations_returned"] = sum("Duration" in c and not c.get("Error") for c in cells)
        entry["cell_errors"] = [c["Error"] for c in cells if c.get("Error")]
    measure("CalculateRouteMatrix",matrix,origins=1,destinations=len(destinations),
            target="nearest distinct leads" if targets else "Gund fallback")
    log["finished_utc"] = datetime.now(timezone.utc).isoformat()
    record()
    print(path)


if __name__ == "__main__":
    run()
