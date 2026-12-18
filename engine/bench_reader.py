"""How well are messages read? Practice messages only.

python bench_reader.py sample FOLDER        writes prompt.txt and two sets of 60 made-up messages (a.txt, b.txt), without answers
python bench_reader.py live a                asks the model chosen in the settings (llm.py). Costs money: needs RAAHAT_LLM=on
python bench_reader.py score a ANSWERS      scores one JSON line per message: {"n": 1, ...}"""
import json
import random
import sys
from collections import Counter
from pathlib import Path

import llm
import rules as R
from bench import incidents, testset
from emergency import emergency
from reader import NEEDS, PEOPLE, PROMPT, check


def samples():
    """60 each: 24 emergencies, 30 others, 6 "we left". Rarer languages are drawn as often as common ones."""
    rng, pools, seen = random.Random(18), {"danger": {}, "plain": {}, "left": {}}, set()
    for row in incidents("practice"):
        x = testset.make(row)
        for e in x.feed:
            if e["type"] != "message" or "\n".join(e["texts"]) in seen:
                continue
            seen.add("\n".join(e["texts"]))
            says = x.key[e["id"]].get("says")
            pool = "left" if not says else "danger" if says["emergency"] else "plain"
            pools[pool].setdefault((says["language"], says["script"]) if says else "left", []).append((e["texts"], says))
    sets = {"a": [], "b": []}
    for pool, count in (("danger", 24), ("plain", 30), ("left", 6)):
        groups = [rng.sample(v, len(v)) for _, v in sorted(pools[pool].items(), key=str)]
        picked = []
        while len(picked) < 2 * count and any(groups):
            picked += [g.pop() for g in groups if g]
        picked = picked[:2 * count]
        for name, part in (("a", picked[::2]), ("b", picked[1::2])):
            sets[name] += part
    for part in sets.values():
        rng.shuffle(part)
    return sets


def score(rows, answers):
    c, wrong = Counter(), []
    for n, (texts, says) in enumerate(rows, 1):
        got = answers.get(n)
        if got is None:
            c["no usable answer"] += 1
            got = {}
        if not says or got.get("withdrawn"):
            c["left: right"] += not says and bool(got.get("withdrawn"))
            c["left: missed"] += not says and not got.get("withdrawn")
            c["left: said wrongly"] += bool(says)
            if not says:
                continue
        got = {"size": None, "place": None, "situation": None, "vulnerable": [], "needs": []} | got
        c["messages"] += 1
        danger = bool(emergency(got))
        c["emergencies"] += says["emergency"]
        c["emergencies caught"] += says["emergency"] and danger
        c["false alarms"] += danger and not says["emergency"]
        c["size right"] += got["size"] == says["size"]
        c["place right"] += got["place"] == says["place"]
        c["situation right"] += got["situation"] == says["situation"]
        c["shelter from cold right"] += R.EXPOSURE.get(got["situation"], R.UNKNOWN_EXPOSURE) == R.EXPOSURE[says["situation"]]
        for what, true, said in (("vulnerable", set(says["vulnerable"]) & set(PEOPLE), set(got["vulnerable"])),
                                 ("needs", set(says["needs"]) & set(NEEDS), set(got["needs"]) - set(says["hinted"]))):
            c[what + " mentioned"] += len(true)
            c[what + " found"] += len(true & said)
            c[what + " made up"] += len(said - true)
        if danger != says["emergency"] or any(got[k] != says[k] for k in ("size", "place", "situation")):
            wrong.append((n, texts, {k: says[k] for k in ("size", "place", "situation", "vulnerable", "needs", "emergency")}, got))
    return c, wrong


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sets = samples()
    if sys.argv[1] == "sample":
        folder = Path(sys.argv[2])
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "prompt.txt").write_text(PROMPT, encoding="utf-8")
        for name, rows in sets.items():
            (folder / f"{name}.txt").write_text("\n\n".join(f"### {n}\n" + "\n".join(t) for n, (t, _) in enumerate(rows, 1)), encoding="utf-8")
        print({k: len(v) for k, v in sets.items()}, "prompt characters:", len(PROMPT))
        sys.exit()
    rows, answers = sets[sys.argv[2]], {}
    if sys.argv[1] == "live":
        from concurrent.futures import ThreadPoolExecutor
        from reader import Reader
        reader = Reader()
        before = dict(reader.spent)
        with ThreadPoolExecutor(4) as pool:
            for n, got in enumerate(pool.map(lambda r: reader.read(r[0]), rows), 1):
                if got.get("offline"):
                    print(n, got["why"])
                else:
                    answers[n] = got
        print(*llm.choose()[:2], f"${reader.spent['usd'] - before['usd']:.4f} for", reader.spent["calls"] - before["calls"], "calls")
    for line in [] if sys.argv[1] == "live" else Path(sys.argv[3]).read_text(encoding="utf-8").splitlines():
        try:
            answers[json.loads(line)["n"]] = check(line)
        except (ValueError, KeyError):
            pass
    total, wrong = score(rows, answers)
    print(json.dumps(total, indent=1))
    if "-v" in sys.argv:
        for w in wrong:
            print(*w, sep="\n   ")
