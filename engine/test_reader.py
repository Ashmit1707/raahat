"""Run: python test_reader.py. Checks on the reader that need no LLM at all."""
import json
import os
import tempfile
import urllib.error

import llm
import rules as R
from reader import PEOPLE, PLACES, SITUATIONS, Reader, check


def reply(**more):
    return json.dumps({"left": False, "size": None, "place": None, "situation": None, "vulnerable": [], "needs": []} | more)


def fails(raw):
    try:
        check(raw)
    except ValueError:
        return True


def test_only_known_words_get_through():
    got = check(reply(size="many", place="Delhi", vulnerable=["child", "king", "child"], needs="gold"))
    assert got == {"size": None, "place": None, "situation": None, "vulnerable": ["child"], "needs": [], "unclear": ["size many", "Delhi", "king", "gold"]}
    assert check(reply(size=True))["size"] is None and check(reply(size=-4))["size"] is None
    got = check(reply(size="5", place="Gund", vulnerable="Unconscious"))
    assert got == {"size": 5, "place": "gund", "situation": None, "vulnerable": ["unconscious"], "needs": []}


def test_broken_reply_is_never_taken_for_no_danger():
    for raw in (None, "", "sorry", '{"error":"overloaded"}', '{"left":true}', reply(situation=["under_avalanche"]), reply(vulnerable=[3]),
                reply(left="maybe"), reply()[:-5], reply().replace('"situation": null', '"situation": on_the_moon')):
        assert fails(raw), raw


def test_forgotten_quotes_are_put_back():
    raw = reply(situation="cold_vehicle", vulnerable=["frostbite", "child"])
    broken = raw.replace('"cold_vehicle"', "cold_vehicle").replace('"frostbite"', "frostbite")
    assert broken != raw and check("```json\n" + broken + "\n```") == check(raw)


def test_left_keeps_the_danger():
    got = check(reply(left=True, vulnerable=["unconscious"]))
    assert got["withdrawn"] and got["vulnerable"] == ["unconscious"]


def reader(answer):
    """A reader whose LLM call is replaced, so these tests cost nothing."""
    os.environ["AWS_BEARER_TOKEN_BEDROCK"] = "not a key"    # only inside this test
    r = Reader(tempfile.mkdtemp())
    r.on, r.sent = True, []

    def ask(provider, model, price, prompt, text):
        r.sent.append(text)
        if isinstance(answer, Exception):
            raise answer
        return answer, 900, 60
    llm.ask = ask
    return r


def test_reader_never_raises_and_never_hides():
    for texts in (None, [], [None], [""], ["  "]):
        assert reader(reply()).read(texts).get("offline")
    r = reader('{"error":"overloaded"}')
    assert r.read(["x"]).get("offline") and not r.saved     # a bad answer is not kept
    r = reader(reply(size=3))
    save = r._save

    def full(name, data):
        if name == "read.json":
            raise OSError("disk full")
        save(name, data)
    r._save = full
    assert r.read(["x"])["size"] == 3
    r = reader(reply())
    assert "very long" in r.read(["a" * 9000, "HE WILL NOT WAKE UP"])["unclear"][0] and "WAKE" in r.sent[0]


def test_no_network_costs_nothing_but_a_timeout_might():
    r = reader(urllib.error.URLError("no route"))
    r.read(["x"])
    assert r.spent["usd"] == 0 and r.sent
    r = reader(TimeoutError())
    r.read(["x"])
    assert r.spent["usd"] > 0
    (r.folder / "spent.json").write_text("{", encoding="utf-8")
    again = Reader(r.folder)
    again.on = True
    assert "spent" in again.read(["y"])["why"]              # unknown spending: stop rather than overspend


def settings(**env):
    for name in ("RAAHAT_PROVIDER", "RAAHAT_MODEL", "RAAHAT_PRICE", *llm.KEY.values()):
        os.environ.pop(name, None)
    os.environ.update(env)
    try:
        return llm.choose()
    except RuntimeError as e:
        return str(e)


def test_provider_and_key_must_fit():
    kept = dict(os.environ)
    try:
        assert settings(AWS_BEARER_TOKEN_BEDROCK="k")[:2] == ("bedrock", "zai.glm-4.7-flash")
        for provider, key in llm.KEY.items():
            assert key in settings(RAAHAT_PROVIDER=provider)            # says which key is missing
            assert settings(RAAHAT_PROVIDER=provider, **{key: "k"})[0] == provider
        assert settings(RAAHAT_PROVIDER="anthropic")[1] == "claude-haiku-5-5"
        assert "use one of" in settings(RAAHAT_PROVIDER="someone")
        new = dict(RAAHAT_PROVIDER="gemini", GEMINI_API_KEY="k", RAAHAT_MODEL="gemini-next")
        assert "no price" in settings(**new) and "two numbers" in settings(**new, RAAHAT_PRICE="0") \
            and settings(**new, RAAHAT_PRICE="1,2")[2] == (1, 2)
    finally:
        os.environ.clear()
        os.environ.update(kept)
    assert llm.body("openrouter", "m", (1, 2), "p", "t")["provider"] == {"max_price": {"prompt": 1, "completion": 2}, "data_collection": "deny"}
    assert "temperature" not in llm.body("openrouter", "anthropic/claude-haiku-5.5", (1, 2), "p", "t")


def test_words_match_the_rules():
    assert set(SITUATIONS) == set(R.EXPOSURE) and R.WHOLE_GROUP <= set(SITUATIONS)
    assert R.ONE_PERSON | R.VULNERABLE <= set(PEOPLE) and len(PLACES) == 16


if __name__ == "__main__":
    tests = [f for name, f in list(globals().items()) if name.startswith("test_")]
    for f in tests:
        f()
    print(len(tests), "tests passed")
