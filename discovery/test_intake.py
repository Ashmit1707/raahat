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
    assert client.post(url+"/approve",headers=auth,json=body).status_code==200
    assert client.post(url+"/approve",headers=auth,json=body).status_code==409
    state = service.load()
    assert len(state["reports"])==1
    assert state["reports"][0]["channel"]=="sms"
    assert sms["phone"] not in json.dumps(state) and sms["transcript"] not in json.dumps(state)
    assert sms["phone"] not in client.get("/incidents").text
    urgent = next(r for r in rows if r["status"]=="urgent")
    body["revision"] = urgent["revision"]
    assert client.post(path+"/"+urgent["id"]+"/approve",headers=auth,json=body).status_code==422
    key = {"id":sms["id"]}
    table.update_item(Key=key,UpdateExpression="SET expires=:t", ExpressionAttributeValues={":t":0})
    assert sms["phone"] not in client.get(path,headers=auth).text
    assert "phone" not in table.get_item(Key=key)["Item"]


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
        data = dict(lang="en",facts=facts,summary={"en":"Test","hi":"परीक्षण"})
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
            run([("complete","en-IN")],[("done","en")]),
            run([("चार लोग","hi-IN"),("Gund, actually five","en-IN")],[("location","hi"),("done","en")]),
            run([("injured","hi-IN")],[("urgent","hi")]),
            run([("lost","en-IN")]*4,[("location","en")]*3+[("done","en")]),
        ),10)
        assert english["facts"]["people"]==2 and "Gund" not in english["transcript"]
        assert mixed["facts"]["people"]==5 and "चार" in mixed["transcript"]
        assert urgent["facts"]["lifeThreat"]
        assert intake.missing(unclear["facts"])=="location"
    asyncio.run(check())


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
