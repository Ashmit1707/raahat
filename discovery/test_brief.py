"""The summary may only reword our facts. No test calls a model."""
import json
import pytest
from fastapi.testclient import TestClient
import brief
import service

client = TestClient(service.app)
real_ask = brief.ask
auth = {"x-relief":"test"}
GOOD = {"en":"Power is out in Kullan. 45 people in 2 groups are affected, 3 of them vulnerable. They need 38 blankets and 45 hot meals.",
        "hi":"कुल्लन में बिजली नहीं है। 2 समूह में 45 लोग प्रभावित हैं, 3 ज़्यादा जोखिम में। 38 कंबल और 45 गर्म खाने चाहिए।"}


@pytest.fixture(autouse=True)
def model(monkeypatch):
    sent = []
    monkeypatch.setattr(brief,"made",{})
    monkeypatch.setattr(brief,"calls",0)
    def ask(text):
        sent.append(text)
        return json.dumps(GOOD,ensure_ascii=False)
    monkeypatch.setattr(brief,"ask",ask)
    monkeypatch.setenv("RAAHAT_LLM","on")
    monkeypatch.setenv("RELIEF_SECRET","test")
    monkeypatch.setattr(service,"cloud",False)
    def row(i,subject,people,vulnerable,needs,note,**more):
        return dict(id=i,at=f"2026-12-18T0{i[1]}:00:00.000Z",village="Kullan",kind="power",subject=subject,people=people,vulnerable=vulnerable,
                    exposure="unheated",needs=needs,summary=dict(en=note,hi=note),language=dict(en="Urdu",hi="Urdu"),lat=34.29,lon=75.15,**more)
    reports = [row("r1","kullan-mohalla",15,3,{"blankets":8},"No power since 6 am."),
               row("r2","kullan-mohalla",14,3,{"blankets":8,"meals":15},"Second caller, cannot cook."),
               row("r3","kullan-hostel",30,0,{"blankets":30,"meals":30},"Hostel generator failing."),
               row("r5","buried",2,0,{},"Two buried.",lifeThreat=True)]
    monkeypatch.setattr(service,"seed",lambda:dict(groups=[],offers=[],reports=reports,labels={},calls=[],incidents=[]))
    monkeypatch.setattr(service,"load",lambda:dict(reports=[]))
    return sent


def facts():
    return dict(problem="power cut",total_people=45,total_vulnerable=3,total_needs={"blankets":38,"hot meals":45},groups=[
        dict(place="Kullan",people=15,vulnerable=3,shelter="indoors without heating",needs={"blankets":8,"hot meals":15},notes=["No power since 6 am."]),
        dict(place="Kullan",people=30,vulnerable=0,shelter="indoors without heating",needs={"blankets":30,"hot meals":30},notes=[])])


def check(**change):
    return brief.usable(json.dumps({**GOOD,**change},ensure_ascii=False),facts())


def test_good_answer_passes():
    assert check() == GOOD
    assert brief.usable("```json\n"+json.dumps(GOOD)+"\n```",facts()) == GOOD


@pytest.mark.parametrize("change",[
    dict(en=GOOD["en"].replace("45 people","60 people")),            # invented number
    dict(en=GOOD["en"]+" About twenty are children."),               # invented number in words
    dict(en=GOOD["en"].replace("38 blankets","45 blankets")),        # our number, wrong thing
    dict(en=GOOD["en"].replace(", 3 of them vulnerable","")),        # leaves out the vulnerable
    dict(en="Power is out in Kullan. People need blankets."),        # leaves out the total
    dict(hi=GOOD["hi"].replace("45 लोग","60 लोग")),
    dict(hi=GOOD["hi"].replace("38 कंबल","45 कंबल")),
    dict(hi=GOOD["en"]), dict(en=GOOD["hi"]), dict(en=""), dict(en=None), dict(en=["x"]),
])
def test_wrong_answers_are_refused(change):
    assert check(**change) is None


@pytest.mark.parametrize("reply",["","sorry","[]","{","{\"en\":\"x\"}"])
def test_odd_replies_are_refused(reply):
    assert brief.usable(reply,facts()) is None


def test_same_facts_are_paid_for_once(model):
    assert brief.write(facts()) == brief.write(facts()) == GOOD
    assert len(model) == 1


def test_off_unless_switched_on(model,monkeypatch):
    monkeypatch.delenv("RAAHAT_LLM")
    assert brief.write(facts()) is None and not model


def test_failure_and_limit_give_none(model,monkeypatch):
    monkeypatch.setattr(brief,"LIMIT",0)
    assert brief.write(facts()) is None and not model
    monkeypatch.setattr(brief,"LIMIT",9)
    def broken(text): raise TimeoutError
    monkeypatch.setattr(brief,"ask",broken)
    assert brief.write(facts()) is None


@pytest.fixture
def fallback(monkeypatch):
    sent = []
    def bedrock(text): raise RuntimeError("no quota")
    monkeypatch.setattr(brief,"bedrock",bedrock)
    monkeypatch.setattr(brief,"openrouter",lambda text,model,key,wait: sent.append((model,key,wait)) or "reply")
    monkeypatch.setattr(brief,"openrouter_key",None)
    monkeypatch.delenv("OPENROUTER_SECRET_ARN",raising=False)
    monkeypatch.setenv("OPENROUTER_FALLBACK_MODEL","z-ai/glm-4.7-flash")
    monkeypatch.setenv("OPENROUTER_API_KEY","test-key")
    return sent


def test_openrouter_answers_when_bedrock_fails(fallback):
    assert real_ask("facts") == "reply"
    assert fallback[0][:2] == ("z-ai/glm-4.7-flash","test-key") and 3 <= fallback[0][2] <= brief.BUDGET


def test_bedrock_answer_skips_openrouter(fallback,monkeypatch):
    monkeypatch.setattr(brief,"bedrock",lambda text: "from bedrock")
    assert real_ask("facts") == "from bedrock" and not fallback


@pytest.mark.parametrize("unset",["OPENROUTER_FALLBACK_MODEL","OPENROUTER_API_KEY"])
def test_no_fallback_without_model_and_key(fallback,monkeypatch,unset):
    monkeypatch.delenv(unset)
    with pytest.raises(RuntimeError):
        real_ask("facts")
    assert not fallback


def test_placeholder_secret_is_no_key_and_is_read_again(fallback,monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY")
    monkeypatch.setenv("OPENROUTER_SECRET_ARN","arn:secret")
    stored = [brief.UNSET]
    class Secrets:
        def get_secret_value(self,SecretId): return {"SecretString":stored[0]}
    import boto3
    monkeypatch.setattr(boto3,"client",lambda name: Secrets())
    with pytest.raises(RuntimeError):
        real_ask("facts")
    stored[0] = "real-key\n"
    assert real_ask("facts") == "reply" and fallback[0][1] == "real-key"


def test_route_merges_repeat_callers_and_sends_no_ids(model):
    r = client.post("/coordinator/summary",json={"reports":["r1","r2","r3"]},headers=auth)
    assert r.status_code == 200 and r.json() == {"summary":GOOD}
    f = json.loads(model[0])
    assert f["total_people"] == 45 and len(f["groups"]) == 2
    assert [len(g["notes"]) for g in f["groups"]] == [2,1]
    assert "subject" not in model[0] and "kullan-mohalla" not in model[0] and '"r1"' not in model[0]


def test_route_refuses_strangers_unknown_and_emergencies(model):
    assert client.post("/coordinator/summary",json={"reports":["r1"]}).status_code in (401,403)
    for ids in (["nope"],["r1","r1"],["r5"]):
        assert client.post("/coordinator/summary",json={"reports":ids},headers=auth).status_code == 404
    assert client.post("/coordinator/summary",json={"reports":[]},headers=auth).status_code == 422
    assert not model
