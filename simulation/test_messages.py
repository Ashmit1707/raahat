"""Run: python test_messages.py. Checks that the answer key always matches the text, in every language."""
import random
import re
import sys
from collections import Counter

from check_taxonomy import load
from messages import Writer, facts


def run(per_case=400):
    t = load()
    writer, bad, example, total = Writer(t), Counter(), {}, 0
    for language in ["en", "hg", "hi", *writer.spoken]:
        speakers = writer.spoken.get(language, t["people"])
        scenes = [s for s, x in t["scene"].items() if x["people"] in speakers]
        for level in ("clean", "messy", "awful"):
            for i in range(per_case):
                def make():
                    rng = random.Random(f"{language}{level}{i}")
                    truth = facts(t, scenes[i % len(scenes)], rng)
                    return truth, *writer.write(truth, rng, level, language)
                truth, texts, said = make()
                total += 1
                full = " | ".join(texts)
                wrong_first = re.compile(r"not \d+|\d+ (?:ni|nahi|nhi|nai|nahin)\b")
                plain = wrong_first.sub("", re.sub(r"4x4|\d+%", "", full))
                numbers = [int(n) for n in re.findall(r"\d+", plain)]
                many = said["size"] and said["size"] > 1
                for name, wrong in {
                    "not repeatable": make() != (truth, texts, said),
                    "empty message": any(not x.strip() for x in texts),
                    "unfilled blank": "{" in full,
                    "answer key has a headcount the text lacks": many and said["size"] not in numbers,
                    "text has a headcount the answer key lacks": not many and numbers,
                    "a named vulnerable person is lost": level == "clean"
                        and said["vulnerable"] != t["scene"][truth["scene"]].get("vulnerable", [])[:truth["size"]],
                    "emergency in the text but not in the truth": said["emergency"] and not truth["emergency"],
                    "wrong language": said["language"] != language,
                    "answer key has a need nobody has": not set(said["needs"]) <= set(truth["needs"]),
                }.items():
                    if wrong:
                        bad[name] += 1
                        example.setdefault(name, f"[{language}] {full}")
    return total, bad, example


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    total, bad, example = run()
    print(f"{total:,} messages, problems:", dict(bad) or "none")
    for name, text in example.items():
        print(f"  {name}: {text}")
    sys.exit(bool(bad))
