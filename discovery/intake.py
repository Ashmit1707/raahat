"""Local coordinator intake. Only reviewed facts enter the shared session."""
import json
import time
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid5, NAMESPACE_URL
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
import service

router = APIRouter(prefix="/coordinator/intake", dependencies=[Depends(service.staff)])


class Facts(BaseModel):
    model_config = ConfigDict(extra="forbid")
    location: str | None = Field(None, max_length=250)
    landmark: str | None = Field(None, max_length=250)
    kind: Literal["road","power","roof","avalanche","other"] | None = None
    lifeThreat: bool | None = None
    people: int | None = Field(None, ge=1, le=999)
    vulnerable: int | None = Field(None, ge=0, le=999)
    exposure: Literal["outdoors","heated","unheated"] | None = None
    needs: dict[service.items, int | None] = Field(default_factory=dict)


class Review(BaseModel):
    revision: int
    facts: Facts


def missing(f):
    for key in ("location","kind","lifeThreat","people","needs","exposure","vulnerable"):
        if f[key] is None or f[key] == "" or (key == "needs" and
                (not f[key] or any(n is None or not 1 <= n <= 999 for n in f[key].values()))):
            return key
    if f["vulnerable"] > f["people"]:
        return "vulnerable"


def create(sid, source, phone, text=""):
    row = dict(id="intake-"+sid, source=source, at=datetime.now(timezone.utc).isoformat(),
               transcript=text, lang="en", summary={}, facts=Facts().model_dump(),
               status="active", revision=0)
    db = service.database()
    try:
        db.put_item(Item=dict(id=row["id"], body=json.dumps(row), revision=0,
                              phone=phone, expires=int(time.time())+86400),
                    ConditionExpression="attribute_not_exists(id)")
    except db.meta.client.exceptions.ConditionalCheckFailedException:
        return None
    return row


def store(row):
    version = row["revision"]
    updated = dict(row, revision=version+1)
    db = service.database()
    try:
        db.update_item(Key={"id":row["id"]}, UpdateExpression="SET body=:b, revision=:n",
                       ConditionExpression="revision=:v", ExpressionAttributeValues={
                           ":v":version, ":n":version+1, ":b":json.dumps(updated, ensure_ascii=False)})
    except db.meta.client.exceptions.ConditionalCheckFailedException:
        raise HTTPException(409, "Refresh intake")
    row.update(updated)


def records():
    db = service.database()
    args = dict(FilterExpression="begins_with(id,:prefix)", ExpressionAttributeValues={":prefix":"intake-"})
    while True:
        page = db.scan(**args)
        for item in page["Items"]:
            row = json.loads(item["body"])
            if item.get("phone") and item["expires"] > time.time():
                row["phone"] = item["phone"]
                row["expires"] = int(item["expires"])
            elif "phone" in item:
                db.update_item(Key={"id":row["id"]}, UpdateExpression="REMOVE phone")
            yield row
        if "LastEvaluatedKey" not in page:
            break
        args["ExclusiveStartKey"] = page["LastEvaluatedKey"]


@router.get("")
def inbox():
    return sorted(records(), key=lambda r:r["at"], reverse=True)


def editable(rid, revision):
    if not rid.startswith("intake-"):
        raise HTTPException(404)
    item = service.database().get_item(Key={"id":rid}, ConsistentRead=True).get("Item")
    if not item:
        raise HTTPException(404)
    row = json.loads(item["body"])
    if row["revision"] != revision or row["status"] not in ("pending","incomplete","urgent"):
        raise HTTPException(409)
    return row


@router.post("/{rid}/review")
def review(rid: str, data: Review):
    row = editable(rid, data.revision)
    f = data.facts.model_dump()
    row.update(facts=f, status="urgent" if f["lifeThreat"] else "incomplete" if missing(f) else "pending")
    store(row)
    return row


@router.post("/{rid}/approve")
def approve(rid: str, data: Review):
    row = editable(rid, data.revision)
    f = data.facts.model_dump()
    if missing(f) or f["lifeThreat"] or f["location"] not in ("Gund","Sonamarg","Kangan"):
        raise HTTPException(422, "Resolve missing or unsupported fields")
    f.pop("landmark")
    f.pop("lifeThreat")
    report = service.Report(id=uuid5(NAMESPACE_URL,rid), receipt=service.digest("internal-"+rid),
        at=row["at"], village=f.pop("location"), lang=row["lang"], **f)
    previous = row["status"]
    row.update(status="approving", facts=data.facts.model_dump())
    store(row)
    try:
        service.report(report)
    except Exception:
        row["status"] = previous
        store(row)
        raise
    row["status"] = "approved"
    store(row)
    return row
