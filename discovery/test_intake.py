import asyncio
import base64
import json
import os
from pathlib import Path
import socket
import subprocess
import time
from types import SimpleNamespace

import boto3
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
import intake
import service
import phone
import simulate

auth = {"X-Relief":"test"}
path = "/coordinator/intake"
client = TestClient(service.app)
listener = TestClient(phone.app)


@pytest.fixture(scope="module")
def local_table():
    jdk4py = pytest.importorskip("jdk4py")
    if "LOCALAPPDATA" not in os.environ:
        pytest.skip("DynamoDB Local integration needs the Windows setup")
    directory = Path(os.environ["LOCALAPPDATA"])/"Raahat"/"db"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port = sock.getsockname()[1]
    proc = subprocess.Popen([str(jdk4py.JAVA)+".exe", "-Djava.library.path=DynamoDBLocal_lib",
        "-jar","DynamoDBLocal.jar","-inMemory","-sharedDb","-disableTelemetry","-port",str(port)], cwd=directory)
    try:
        db = boto3.resource("dynamodb",endpoint_url=f"http://127.0.0.1:{port}",
            region_name="ap-south-1", aws_access_key_id="test",aws_secret_access_key="test")
        for _ in range(150):
            with socket.socket() as sock:
                sock.settimeout(.1)
                if not sock.connect_ex(("127.0.0.1",port)):
                    break
            time.sleep(.1)
        yield db.create_table(TableName="TestIntake", KeySchema=[dict(AttributeName="id",KeyType="HASH")],
            AttributeDefinitions=[dict(AttributeName="id",AttributeType="S")], BillingMode="PAY_PER_REQUEST")
    finally:
        proc.terminate()
        proc.wait()


@pytest.fixture
def table(local_table,monkeypatch):
    monkeypatch.setattr(service,"table",local_table)
    monkeypatch.setenv("RELIEF_SECRET","test")
    for item in local_table.scan()["Items"]:
        local_table.delete_item(Key={"id":item["id"]})
    return local_table


def test_replay_review_approve_and_privacy(table):
    simulate.replay()
    simulate.replay()
    assert client.get(path).status_code == 403
    assert listener.get(path).status_code == 404
    rows = client.get(path,headers=auth).json()
    assert len(rows) == 4
    mixed = next(r for r in rows if r["id"]=="intake-demoMixed")
    assert mixed["facts"]["vulnerable"] == 1
    assert mixed["vulnerableQuote"] == "एक बच्चा" and "एक बच्चा" in mixed["transcript"]
    assert "one child" in mixed["summary"]["en"] and "एक बच्चे" in mixed["summary"]["hi"]
    sms = next(r for r in rows if r["source"]=="sms")
    assert sms["phone"] and sms["facts"]["needs"]["blankets"] is None
    url = path+"/"+sms["id"]
    body = dict(revision=sms["revision"],facts=sms["facts"])
    assert client.post(url+"/approve",headers=auth,json=body).status_code==422
    body["facts"].update(lifeThreat=False, people=3, vulnerable=1, exposure="unheated", needs=dict(blankets=4))
    saved = client.post(url+"/review",headers=auth,json=body).json()
    assert saved["transcript"] == sms["transcript"]
    assert client.post(url+"/approve",headers=auth,json=body).status_code==409
    body["revision"] = saved["revision"]
    approved = client.post(url+"/approve",headers=auth,json=body)
    assert approved.status_code==200
    assert client.post(url+"/approve",headers=auth,json=body).status_code==409
    state = service.load()
    assert len(state["reports"])==1
    assert state["reports"][0]["channel"]=="sms"
    report_id = state["reports"][0]["id"]
    assert approved.json()["reportId"] == report_id
    assert next(r for r in client.get(path,headers=auth).json() if r["id"]==sms["id"])["reportId"] == report_id
    assert sms["phone"] not in json.dumps(state) and sms["transcript"] not in json.dumps(state)
    assert sms["phone"] not in client.get("/incidents").text
    urgent = next(r for r in rows if r["status"]=="urgent")
    body["revision"] = urgent["revision"]
    assert client.post(path+"/"+urgent["id"]+"/approve",headers=auth,json=body).status_code==422
    key = {"id":sms["id"]}
    table.update_item(Key=key,UpdateExpression="SET expires=:t", ExpressionAttributeValues={":t":0})
    assert sms["phone"] not in client.get(path,headers=auth).text
    assert "phone" not in table.get_item(Key=key)["Item"]


def test_demo_reset_reopens_approvals_and_live_reset_is_blocked(table, monkeypatch):
    simulate.replay()
    rows = client.get(path,headers=auth).json()
    row = next(r for r in rows if r["status"]=="pending")
    row["facts"]["landmark"] = "School"
    url = path+"/"+row["id"]+"/approve"
    def approve(draft):
        return client.post(url,headers=auth,json=dict(revision=draft["revision"], facts=draft["facts"]))
    assert approve(row).status_code == 200
    reset = dict(version=service.load()["version"],key="reset",value=None)
    monkeypatch.setenv("RAAHAT_TELEPHONY","1")
    assert not client.get("/coordinator/board",headers=auth).json()["canResetDemo"]
    assert client.post("/coordinator/incidents",headers=auth,json=reset).status_code == 403
    assert len(service.load()["reports"]) == 1
    monkeypatch.setenv("RAAHAT_TELEPHONY","0")
    result = client.post("/coordinator/incidents",headers=auth,json=reset).json()
    assert result["canResetDemo"] and not result["reports"]
    after = {r["id"]:r for r in client.get(path,headers=auth).json()}
    for original in rows:
        assert after[original["id"]]["status"] == original["status"]
    reopened = after[row["id"]]
    assert reopened["facts"] == row["facts"] and reopened["transcript"] == row["transcript"]
    assert "reportId" not in reopened and reopened["phone"] == row["phone"]
    assert approve(row).status_code == 409
    assert approve(reopened).status_code == 200
    assert len(service.load()["reports"]) == 1


def test_signed_webhooks(table,monkeypatch):
    monkeypatch.setenv("TWILIO_AUTH_TOKEN","test")
    monkeypatch.setenv("TWILIO_ACCOUNT_SID","ACtest")
    monkeypatch.setenv("TWILIO_PHONE_NUMBER","+12025550101")
    monkeypatch.setenv("TELEPHONY_PUBLIC_URL","https://example.org")
    def fail(name):
        raise RuntimeError("offline")
    monkeypatch.setattr(phone,"aws",fail)
    for route in ["/twilio/sms","/twilio/voice"]:
        data = dict(AccountSid="ACtest", To="+12025550101", From="+12025550102",
                    MessageSid="SM123", CallSid="CA123", Body="Original SMS")
        assert listener.post(route,data=data).status_code==403
        signature = phone.RequestValidator("test").compute_signature(phone.base()+route,data)
        for _ in range(2):
            response = listener.post(route,data=data,headers={"X-Twilio-Signature":signature})
            assert response.status_code == 200
            if route.endswith("voice"):
                assert "wss://example.org/twilio/media" in response.text
    rows = list(intake.records())
    assert len(rows)==2
    assert any(r["status"]=="incomplete" and r["transcript"]=="Original SMS" for r in rows)

    route = "/twilio/media"
    with pytest.raises(WebSocketDisconnect), listener.websocket_connect(route):
        pass
    signature = phone.RequestValidator("test").compute_signature(phone.base()+route,{})
    chunks = []
    class Stream:
        def __init__(self,**kwargs):
            self.input_stream = self
            self.closed = asyncio.Event()

        async def __aenter__(self):
            return self

        async def __aexit__(self,*args):
            pass

        async def start_stream_transcription(self,**kwargs):
            assert kwargs["identify_multiple_languages"]
            return self

        async def send(self,event):
            chunks.append(event.value.audio_chunk)

        async def close(self):
            self.closed.set()

        async def await_output(self):
            async def output():
                await self.closed.wait()
                result = SimpleNamespace(is_partial=False,language_code="hi-IN",
                    alternatives=[SimpleNamespace(transcript="मदद चाहिए")])
                yield phone.TranscriptResultStreamTranscriptEvent(
                    SimpleNamespace(transcript=SimpleNamespace(results=[result])))
            return None, output()

    monkeypatch.setattr(phone,"AsyncTranscribeStreamingClient",Stream)
    monkeypatch.setattr(phone,"speech",lambda key,lang:"AA==")
    with listener.websocket_connect(route,headers={"X-Twilio-Signature":signature}) as ws:
        ws.send_json({"event":"connected"})
        ws.send_json({"event":"start","start":dict(accountSid="ACtest",callSid="CA123",streamSid="M1")})
        assert ws.receive_json()["event"]=="media"
        assert ws.receive_json()["mark"]["name"]=="hello"
        ws.send_json({"event":"media","media":{"payload":base64.b64encode(bytes(800)).decode()}})
        ws.send_json({"event":"stop"})
        assert ws.receive()["type"]=="websocket.close"
    assert len(chunks)==1 and len(chunks[0])==1600
    call = next(r for r in intake.records() if r["source"]=="voice")
    assert call["status"]=="incomplete" and "मदद चाहिए" in call["transcript"]


def test_recorded_openrouter_needs_and_locations(monkeypatch):
    import check_bedrock
    for language, transcript, expected in check_bedrock.cases():
        facts = expected.model_dump()
        if language == "hi-IN":
            facts["location"] = "सोनमर्ग"
        for item in ("blankets","meals","shelter"):
            facts["needs"].setdefault(item, None)
        quote = {"en-IN":"including 2 children", "hi-IN":"एक बच्चा", "Hinglish":"एक बच्चा"}[language]
        output = dict(lang="en", facts=facts, summary={"en":"Test","hi":"परीक्षण"}, vulnerableQuote=quote)
        monkeypatch.setattr(phone,"generate",lambda *_: ("openrouter",json.dumps(output)))
        row = dict(source="voice", transcript=transcript)
        phone.extract(row)
        assert row["facts"] == expected.model_dump()
        assert intake.missing(row["facts"]) == ("needs" if language=="Hinglish" else None)
        assert row["transcript"] == transcript


def test_only_caller_can_request_unknown_quantities(monkeypatch):
    output = dict(lang="en", summary={"en":"Test","hi":"परीक्षण"},
                  facts=dict(location="Gund bridge",needs={"shelter":None,"meals":None}),
                  needQuotes={"shelter":"somewhere warm tonight"})
    monkeypatch.setattr(phone,"generate",lambda *_: ("bedrock",json.dumps(output)))
    row = dict(source="voice", transcript="Raahat: How many meals?\nCaller: We need somewhere warm tonight.")
    phone.extract(row)
    assert row["facts"]["needs"] == {"shelter":None}
    assert row["facts"]["location"] == "Gund bridge"


def test_openrouter_diagnostic(monkeypatch):
    import check_bedrock
    monkeypatch.setenv("OPENROUTER_API_KEY","test-secret")
    response = phone.httpx.Response(403,json={"error":{
        "message":"Budget exceeded for test-secret", "metadata":{"limit_source":"workspace","raw":"private"}}})
    message = check_bedrock.openrouter_error(response)
    assert "403" in message and "Budget exceeded" in message and "workspace" in message
    assert "test-secret" not in message and "private" not in message
    assert "No structured error" in check_bedrock.openrouter_error(phone.httpx.Response(403,text="<html>"))


def test_optional_fallback(monkeypatch):
    error = {"Code":"ThrottlingException","Message":"Too many tokens per day"}
    def converse(**kwargs):
        raise phone.ClientError({"Error":error},"Converse")
    monkeypatch.setattr(phone,"aws",lambda name:SimpleNamespace(converse=converse))
    monkeypatch.setenv("OPENROUTER_API_KEY","test-key")
    monkeypatch.delenv("OPENROUTER_FALLBACK_MODEL",raising=False)
    requests = []
    def post(url, **kwargs):
        requests.append(kwargs["json"])
        output = dict(lang="hi",summary=dict(en="Injury",hi="चोट"),facts=dict(lifeThreat=True))
        return phone.httpx.Response(200,request=phone.httpx.Request("POST",url),
            json={"choices":[{"message":{"content":json.dumps(output)}}]})
    monkeypatch.setattr(phone.httpx,"post",post)
    row = dict(source="sms",transcript="चोट लगी है",phone="+12025550100")
    with pytest.raises(phone.ClientError):
        phone.extract(row)
    monkeypatch.setenv("OPENROUTER_FALLBACK_MODEL","test/model")
    error["Code"] = "AccessDeniedException"
    with pytest.raises(phone.ClientError):
        phone.extract(row)
    assert not requests
    error["Code"] = "ThrottlingException"
    phone.extract(row)
    assert len(requests)==1 and requests[0]["provider"]=={"zdr":True,"data_collection":"deny"}
    assert row["phone"] not in json.dumps(requests)
    assert row["extractionProvider"]=="openrouter" and row["lang"]=="hi"
    assert intake.status(row["facts"])=="urgent"


def test_bedrock_region_is_independent(monkeypatch):
    monkeypatch.setattr(phone, "region", "ap-south-1")
    monkeypatch.delenv("BEDROCK_REGION", raising=False)
    monkeypatch.delenv("BEDROCK_MODEL_ID", raising=False)
    calls = []

    def session(region_name):
        def client(name, config):
            calls.append((name, region_name))
            return SimpleNamespace(converse=converse)
        return SimpleNamespace(client=client)

    def converse(**kwargs):
        assert kwargs["modelId"] == "us.amazon.nova-lite-v1:0"
        data = dict(lang="en", summary=dict(en="Test", hi="परीक्षण"), facts={})
        return {"output":{"message":{"content":[{"text":json.dumps(data)}]}}}

    monkeypatch.setattr(phone.boto3, "Session", session)
    phone.extract(dict(source="sms", transcript="Test"))
    monkeypatch.setenv("BEDROCK_REGION", "us-west-2")
    phone.aws("bedrock-runtime")
    phone.aws("polly")
    assert calls == [("bedrock-runtime","us-east-1"), ("bedrock-runtime","us-west-2"),
                     ("polly","ap-south-1")]


def test_concurrent_dialogues(monkeypatch):
    complete = dict(location="Gund", people=2, vulnerable=0, kind="road",
                    exposure="heated", lifeThreat=False, needs={"meals":2})
    def converse(**kwargs):
        text = kwargs["messages"][0]["content"][0]["text"]
        facts = complete.copy()
        if "injured" in text:
            facts = {"lifeThreat":True}
        elif "lost" in text:
            facts = {}
        elif "चार" in text:
            facts["people"] = 5 if "five" in text else 4
            if "five" not in text:
                facts["location"] = None
        data = dict(lang="en",facts=facts,summary={"en":"Test","hi":"परीक्षण"},
                    vulnerableQuote="कोई बच्चा नहीं" if "चार" in text else "no children or elderly")
        return {"output":{"message":{"content":[{"text":json.dumps(data)}]}}}
    monkeypatch.setattr(phone,"aws",lambda name:SimpleNamespace(converse=converse))
    monkeypatch.setattr(intake,"store",lambda row:None)
    monkeypatch.setattr(phone,"speech",lambda key,lang:"AA==")

    async def run(turns, expected):
        row = dict(source="voice",lang="en",transcript="")
        keys = []
        events = asyncio.Queue()
        async def send_json(msg):
            if msg["event"] == "mark":
                key = msg["mark"]["name"]
                keys.append((key,row["lang"]))
                if turns:
                    await events.put(("final",turns.pop(0)))
                else:
                    await events.put(("mark",key))
        await phone.dialogue(SimpleNamespace(send_json=send_json),"stream",row,events)
        assert keys == [("hello","en"),*expected]
        return row

    async def check():
        english, mixed, urgent, unclear = await asyncio.wait_for(asyncio.gather(
            run([("complete, no children or elderly","en-IN")],[("done","en")]),
            run([("चार लोग, कोई बच्चा नहीं","hi-IN"),("Gund, actually five","en-IN")],[("location","hi"),("done","en")]),
            run([("injured","hi-IN")],[("urgent","hi")]),
            run([("lost","en-IN")]*4,[("location","en")]*3+[("done","en")]),
        ),10)
        assert english["facts"]["people"]==2 and "Gund" not in english["transcript"]
        assert mixed["facts"]["people"]==5 and "चार" in mixed["transcript"]
        assert urgent["facts"]["lifeThreat"]
        assert intake.missing(unclear["facts"])=="location"
    asyncio.run(check())


@pytest.mark.parametrize("quote", [None, "two children", "children or elderly"])
def test_unsupported_count_stays_unknown(monkeypatch,quote):
    row = dict(source="voice", transcript="\nRaahat: How many children or elderly?\nCaller: Five people.")
    data = dict(lang="en", summary={"en":"Five people","hi":"पाँच लोग"},
                facts={"people":5,"vulnerable":2}, vulnerableQuote=quote)
    def converse(**kwargs):
        return {"output":{"message":{"content":[{"text":json.dumps(data)}]}}}
    monkeypatch.setattr(phone,"aws",lambda name:SimpleNamespace(converse=converse))
    phone.extract(row)
    assert row["facts"]["people"] == 5
    assert row["facts"]["vulnerable"] is None and row["vulnerableQuote"] is None


def test_disconnect_and_invalid_extraction(monkeypatch):
    monkeypatch.setattr(phone,"speech",lambda key,lang:"AA==")
    async def send_json(msg):
        pass
    def converse(**kwargs):
        return {"output":{"message":{"content":[{"text":'{"facts":{"people":-1}}'}]}}}
    monkeypatch.setattr(phone,"aws",lambda name:SimpleNamespace(converse=converse))
    row = dict(source="voice",lang="en",transcript="",facts={"people":2})
    events = asyncio.Queue()
    events.put_nowait(("partial",("हम फंसे","hi-IN")))
    events.put_nowait(("stop",None))
    with pytest.raises(ValueError):
        asyncio.run(phone.dialogue(SimpleNamespace(send_json=send_json),"sid",row,events))
    assert "हम फंसे" in row["transcript"] and row["facts"]=={"people":2}
