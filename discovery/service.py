"""Shared relief API. Conditional writes keep the small session consistent."""
import hashlib
import hmac
import json
import logging
import os
import secrets
import sys
from pathlib import Path
from typing import Literal
from uuid import UUID

import boto3
from fastapi import FastAPI, HTTPException, Request, Response, Depends
from mangum import Mangum
from pydantic import BaseModel, Field, ConfigDict
import brief
import forecast
import main

app = FastAPI()
handler = Mangum(app, lifespan="off", api_gateway_base_path="/api")
root = Path(__file__).parent
sys.path.append(str(root/"planner" if (root/"planner").exists() else root.parent/"planner"))  # in the Lambda package, or in the repo
cloud = bool(os.getenv("AWS_LAMBDA_FUNCTION_NAME"))
items = Literal["blankets", "shelter", "meals"]
table = None


def database():
    global table
    if table is None:
        port = 18766 if os.getenv("RAAHAT_INTAKE_DRILL") == "1" else 8766
        options = {} if cloud else dict(endpoint_url=f"http://127.0.0.1:{port}",
            region_name="ap-south-1", aws_access_key_id="local", aws_secret_access_key="local")
        db = boto3.resource("dynamodb", **options)
        name = os.getenv("RELIEF_TABLE", "Relief")
        if not cloud:
            try:
                db.create_table(TableName=name, KeySchema=[dict(AttributeName="id",KeyType="HASH")],
                    AttributeDefinitions=[dict(AttributeName="id",AttributeType="S")], BillingMode="PAY_PER_REQUEST")
            except db.meta.client.exceptions.ResourceInUseException:
                pass
        table = db.Table(name)
    return table


def load():
    row = database().get_item(Key={"id":"session"}, ConsistentRead=True).get("Item")
    if row:
        return json.loads(row["body"])
    return dict(version=0, reports=[], pins={}, published={}, offers=dict(added=[],cancelled=[]), plans={}, receipts={})


def save(state):
    version = state["version"]
    state["version"] += 1
    body = json.dumps(state, ensure_ascii=False)
    if len(body.encode()) > 390000:
        raise HTTPException(507, "Session full")
    db = database()
    try:
        db.put_item(Item=dict(id="session", revision=version+1, body=body),
            ConditionExpression="attribute_not_exists(id) OR revision = :v",
            ExpressionAttributeValues={":v":version})
    except db.meta.client.exceptions.ConditionalCheckFailedException:
        raise HTTPException(409, "Refresh and retry")


def staff(request: Request):
    if cloud:
        claims = request.scope["aws.event"]["requestContext"].get("authorizer",{}).get("jwt",{}).get("claims",{})
        groups = str(claims.get("cognito:groups","")).strip("[]").replace(",", " ").split()
        if claims.get("token_use") == "access" and "coordinators" in groups:
            return
    else:
        key = os.getenv("RELIEF_SECRET")
        if key and secrets.compare_digest(request.headers.get("x-relief",""),key):
            return
    raise HTTPException(403)


def seed():
    # In the cloud, RAAHAT_SEED=demo loads the fictional demo incidents that infra/seed.mjs bundles.
    path = root / ("seed.json" if cloud else "session.json")
    if path.exists() and (not cloud or os.getenv("RAAHAT_SEED") == "demo"):
        return json.loads(path.read_text("utf8"))
    return dict(groups=[],offers=[],incidents=[],calls=[],reports=[],labels={})


def groups(state, iid):
    if iid not in state["published"]:
        return [g for g in seed()["groups"] if g["incidentId"] == iid]
    # Same rules and order as subjects() in web/src/relief/reports.ts; web/tests/groups.json checks both.
    callers = {}
    for report in sorted(state["published"][iid]["draft"]["reports"], key=lambda r: (r["at"],r["id"])):
        group = callers.setdefault(report["subject"], {})
        group.setdefault(report.get("caller") or report["id"], {}).update(report["needs"])
    needs = {}
    for subject, group in callers.items():
        needs[subject] = {}
        for said in group.values():
            for resource, qty in said.items():
                needs[subject][resource] = max(needs[subject].get(resource,0),qty)
    confirmed = state["published"][iid].get("details", {}).get("groupNeeds")
    return [dict(id=f"{iid}:{i+1}", needs=confirmed[i] if confirmed is not None else n)
            for i,n in enumerate(needs.values())]


def offers(state, iid):
    return {o["id"]:o for o in seed()["offers"] + state["offers"]["added"] if o["incidentId"] == iid}


@app.get("/incidents")
def public():
    state = load()
    result = {}
    for iid in seed()["incidents"] + list(state["published"]):
        stock = offers(state,iid)
        remaining = {}
        for g in groups(state,iid):
            for r,n in g["needs"].items():
                remaining[r] = remaining.get(r,0)+n
        for oid,o in stock.items():
            if oid not in state["offers"]["cancelled"]:
                r = o["resource"]
                remaining[r] = max(0,remaining.get(r,0)-o["qty"])
        # A cancellation only withdraws the undelivered portion of a pledge.
        for line in state["plans"].get(iid, []):
            if line["status"] == "delivered" and line["offerId"] in state["offers"]["cancelled"]:
                r = line["resource"]
                remaining[r] = max(0, remaining.get(r,0) - line["qty"])
        result[iid] = {"needs":remaining}
        if iid in state["published"]:
            entry = state["published"][iid]
            d = entry["draft"]
            result[iid].update(hubId=entry["hubId"],kind=d["kind"], village=d["village"],
                lat=round(d["lat"],2),lon=round(d["lon"],2),at=d["reports"][0]["at"])
            if entry.get("details"):
                result[iid]["details"] = {k:v for k,v in entry["details"].items() if k != "groupNeeds"}
    return result


class IncidentText(BaseModel):
    en: str = Field(min_length=1, max_length=500)
    hi: str = Field(min_length=1, max_length=500)


class IncidentDetails(BaseModel):
    title: IncidentText
    location: IncidentText
    summary: IncidentText
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    severity: Literal["severe", "serious"]
    groupNeeds: list[dict[items, int]]


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    receipt: str = Field(min_length=32,max_length=80)


class Report(Submission):
    channel: Literal["call","sms","app"] = "app"
    village: Literal["Sonamarg","Gund","Kangan"]
    kind: Literal["power","roof","avalanche","road","other"]
    exposure: Literal["outdoors","unheated","heated"]
    people: int = Field(gt=0,le=999)
    vulnerable: int = Field(ge=0)
    needs: dict[items,int] = Field(min_length=1)
    lang: Literal["en","hi"]
    at: str
    caller: str | None = Field(default=None,max_length=60)  # phone number or device ID, stored only as a keyed hash
    another: bool = False  # this caller is now reporting a different group


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def caller_key(value):
    """Who sent it, as a keyed hash. A plain hash of a phone number can be reversed by trying them all."""
    value = "".join(str(int(c)) if c.isdecimal() else c.lower() for c in value or "" if c.isalnum())
    if value.isdigit():
        value = value[-10:]
    if not value:
        return None
    key = os.getenv("RELIEF_SECRET")
    if not key:
        logging.warning("RELIEF_SECRET is not set: repeat callers cannot be recognised")
        return None
    return hmac.new(key.encode(),("caller:"+value).encode(),hashlib.sha256).hexdigest()[:32]


def subject(s, data, who):
    """The people a report is about. When one caller speaks for several groups in a village, we cannot tell
    which one a later report means, so it stays separate for the coordinator."""
    if not who or data.another or any(r.get("caller")==who and r["village"]==data.village and r["subject"]==r["id"] for r in s["reports"]):
        return str(data.id)
    return who+":"+data.village


def register(s, data):
    key = str(data.id)
    token = digest(data.receipt)
    if key in s["receipts"]:
        if token != s["receipts"][key]:
            raise HTTPException(409)
        return False
    s["receipts"][key] = token
    return True


@app.post("/reports")
def report(data: Report):
    from datetime import datetime, timedelta, timezone
    if data.vulnerable > data.people or any(not 1 <= v <= 999 for v in data.needs.values()):
        raise HTTPException(422)
    s = load()
    if register(s,data):
        village,lat,lon = {"Sonamarg":("सोनमर्ग",34.30,75.29),"Gund":("गुंड",34.26,75.07),
            "Kangan":("कंगन",34.26,74.91)}[data.village]
        lang = dict(en="English",hi="अंग्रेज़ी") if data.lang=="en" else dict(en="Hindi",hi="हिंदी")
        exposure = {"unheated":"बिना हीटिंग","heated":"हीटिंग के साथ","outdoors":"खुले में"}[data.exposure]
        row = data.model_dump(mode="json",exclude={"receipt","lang","caller","another"})
        who = caller_key(data.caller)
        if who:
            row["caller"] = who
        en, hi = {"call":("Call","कॉल"),"sms":("SMS","एसएमएस"),"app":("App","ऐप")}[data.channel]
        location = {"unheated":"Indoors without heating","heated":"Indoors with heating","outdoors":"Outdoors"}[data.exposure]
        at = datetime.now(timezone.utc)
        if s["reports"]:  # always after the last one, so a quick correction never ties with what it corrects
            at = max(at, datetime.fromisoformat(s["reports"][-1]["at"]) + timedelta(microseconds=1))
        row.update(at=at.isoformat(timespec="microseconds"),subject=subject(s,data,who),lat=lat,lon=lon,language=lang,
                   summary=dict(en=f"{en} · {data.village} · {data.people} people · {location}",hi=f"{hi} · {village} · {data.people} लोग · {exposure}"))
        s["reports"].append(row)
        save(s)
    return {"status":"received"}


@app.get("/reports/{rid}/status")
def status(rid: UUID, request: Request):
    s = load()
    if s["receipts"].get(str(rid)) != digest(request.headers.get("x-receipt","")):
        raise HTTPException(404)
    reviewed = any(r["id"] == str(rid) for p in s["published"].values() for r in p["draft"]["reports"])
    return {"status":"reviewed" if reviewed else "received"}


class Offer(Submission):
    incidentId: str
    resource: items
    qty: int = Field(gt=0,le=999)
    place: str = Field(min_length=1,max_length=60)
    supplier: str = Field(min_length=1,max_length=60)


@app.post("/offers")
def pledge(data: Offer):
    s = load()
    if not groups(s,data.incidentId) or not data.supplier.strip():
        raise HTTPException(422)
    if register(s,data):
        row = data.model_dump(mode="json",exclude={"receipt","supplier"})
        row.update({"from":data.supplier,"status":"active","source":"public"})
        s["offers"]["added"].append(row)
        save(s)
    return {"status":"received"}


@app.post("/coordinator/offers/confirm",dependencies=[Depends(staff)])
def confirm(data: Offer):
    return pledge(data)


def can_reset_demo():
    return os.getenv("RAAHAT_TELEPHONY") != "1"


def private_view(state):
    return dict(**{k:v for k,v in state.items() if k!="receipts"},baseline=seed(),
                livePlaces=os.getenv("RAAHAT_MODE") == "live", intakeEnabled=not cloud, canResetDemo=can_reset_demo())


@app.get("/coordinator/board",dependencies=[Depends(staff)])
def board():
    return private_view(load())


def validate(s,iid,lines):
    stock = offers(s,iid)
    needs = {g["id"]:dict(g["needs"]) for g in groups(s,iid)}
    used = {}
    delivered = {a["id"]:a for a in s["plans"].get(iid,[]) if a["status"]=="delivered"}
    previous = {a['id']:a for a in s["plans"].get(iid,[])}
    if not needs or not isinstance(lines,list):
        raise HTTPException(422)
    seen = set()
    for a in lines:
        if not isinstance(a,dict) or not all(isinstance(a.get(k),str) for k in ('id','offerId','groupId','resource','status')) or 'qty' not in a:
            raise HTTPException(422)
        if a['id'] in seen or a['status'] not in ('proposed','approved','delivered'):
            raise HTTPException(422)
        seen.add(a['id'])
        if a['status']=='delivered':
            old = previous.get(a['id'])
            if not old or old['status']=='proposed' or {**old,'status':'delivered'} != a:
                raise HTTPException(422)
        oid,gid,r,n = a["offerId"],a["groupId"],a["resource"],a["qty"]
        if a["id"] in delivered and delivered.pop(a["id"]) != a:
            raise HTTPException(422)
        if oid not in stock or gid not in needs or stock[oid]["resource"]!=r or type(n)!=int or n<1:
            raise HTTPException(422)
        if a["status"]!="delivered" and oid in s["offers"]["cancelled"]:
            raise HTTPException(422)
        used[oid] = used.get(oid,0)+n
        needs[gid][r] = needs[gid].get(r,0)-n
    if delivered or (all(a["status"]!="proposed" for a in lines) and (
            any(v>stock[k]["qty"] for k,v in used.items()) or any(n<0 for g in needs.values() for n in g.values()))):
        raise HTTPException(422)


def suggestion(s, iid, celsius):
    """The only place that calls the planner. To run it in its own Lambda, send the same plain data there instead."""
    from datetime import datetime, timezone
    from app_plan import published_groups, suggest
    rows = published_groups(iid,s["published"][iid]) if iid in s["published"] else groups(s,iid)
    if not rows:
        raise HTTPException(404)
    try:
        return suggest(rows,list(offers(s,iid).values()),s["offers"]["cancelled"],s["plans"].get(iid),
                       datetime.now(timezone.utc).isoformat(),celsius)
    except ValueError as e:
        raise HTTPException(422, f"Cannot plan: {e}")


@app.post("/coordinator/suggest/{iid}",dependencies=[Depends(staff)])
def suggest_plan(iid: str):
    """A plan to look at. Nothing is saved: the board saves it under this version, so it cannot replace newer work."""
    s = load()
    celsius = forecast.coldest(s["published"].get(iid,{}).get("hubId",iid))
    return {"version":s["version"],"celsius":celsius,**suggestion(s,iid,celsius)}


class Draft(BaseModel):
    reports: list[str] = Field(min_length=1,max_length=200)


@app.post("/coordinator/summary",dependencies=[Depends(staff)])
def summary(data: Draft):
    """For the coordinator only, and nothing is saved. None: the board shows its own sentences."""
    from app_plan import published_groups
    seeded = seed()["reports"]
    known = {r["id"]:r for r in seeded+load()["reports"] if not r.get("lifeThreat")}
    if len(set(data.reports)) != len(data.reports) or any(i not in known for i in data.reports):
        raise HTTPException(404)
    rows = [known[i] for i in data.reports]
    notes = {r["id"]:r["summary"]["en"] for r in seeded}     # reports from the form only repeat their own fields
    return {"summary":brief.write(brief.facts(published_groups("",{"draft":{"reports":rows}}),rows,notes))}


@app.put("/coordinator/plans/{iid}",dependencies=[Depends(staff)])
@app.post("/coordinator/incidents",dependencies=[Depends(staff)])
def update(body: dict, iid: str=""):
    if body.get("key") == "reset" and not can_reset_demo():
        raise HTTPException(403, "Demo reset disabled during live telephony")
    s = load()
    if body.get("version") != s["version"]:
        raise HTTPException(409)
    if 'key' not in body or 'value' not in body:
        raise HTTPException(422)
    key,value = body["key"],body["value"]
    if (key=="plans") != bool(iid):
        raise HTTPException(422)
    if key=="reset":
        s.update(reports=[],pins={},published={},offers=dict(added=[],cancelled=[]),plans={},receipts={})
    elif key=="plans" and iid:
        validate(s,iid,value)
        s["plans"][iid] = value
    elif key=="cancel":
        s["offers"]["cancelled"].append(value)
    elif key=="pins":
        if not isinstance(value,dict) or not all(isinstance(k,str) and isinstance(v,str) for k,v in value.items()):
            raise HTTPException(422)
        s["pins"] = value
    elif key=="published":
        if not isinstance(value,dict):
            raise HTTPException(422)
        available = {r['id']:r for r in seed()['reports']+s['reports'] if not r.get('lifeThreat')}
        used = {r['id'] for p in s['published'].values() for r in p['draft']['reports']}
        for did,p in value.items():
            if did in s["published"]:
                continue
            if not isinstance(p,dict) or p.get('hubId') not in ('sonamarg-avalanche','gund-power','kangan-roof'):
                raise HTTPException(422)
            draft = p.get('draft',{})
            if not isinstance(draft,dict) or draft.get('id')!=did or not did.startswith(('d-','split-')) or not draft.get('reports'):
                raise HTTPException(422)
            rows = []
            for r in draft['reports']:
                if not isinstance(r,dict) or r.get('id') not in available or r['id'] in used:
                    raise HTTPException(422)
                used.add(r['id'])
                rows.append(available[r['id']])
            from collections import Counter
            village = Counter(r['village'] for r in rows).most_common(1)[0][0]
            details = p.get('details')
            if details is not None:
                try:
                    verified = IncidentDetails.model_validate(details)
                except ValueError:
                    raise HTTPException(422, "Invalid incident details")
                if (len(verified.groupNeeds) != len({r['subject'] for r in rows})
                    or any(type(n) is not int or n < 0 or n > 9999 for group in verified.groupNeeds for n in group.values())
                    or not any(n > 0 for group in verified.groupNeeds for n in group.values())
                    or any(not text.strip() for field in [verified.title, verified.location, verified.summary]
                           for text in [field.en, field.hi])):
                    raise HTTPException(422, "Invalid confirmed quantities or details")
                details = verified.model_dump()
            s['published'][did] = dict(hubId=p['hubId'],draft=dict(id=did,reports=rows,kind=rows[0]['kind'],
                village=village,lat=sum(r['lat'] for r in rows)/len(rows),lon=sum(r['lon'] for r in rows)/len(rows)))
            if details is not None:
                s['published'][did]['details'] = details
    else:
        raise HTTPException(422)
    save(s)
    return private_view(s)


@app.post("/providers/discover",dependencies=[Depends(staff)])
def discover(query: main.Search,response: Response):
    return main.discover(query,response)


if not cloud:
    import intake
    app.include_router(intake.router, dependencies=[Depends(staff)])
