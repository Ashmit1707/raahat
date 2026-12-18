"""Language files: lang/<name>.toml. Run: python languages.py lang/punjabi.toml   (or no file for all)

name = "Punjabi"
spoken_by = { truck_crew = 30, tourist_family = 5 }   # weight beside hg 50, en 25, hi 25
confidence = "low | medium | high"                    # the writer's honest guess; not yet checked by a speaker
[roman]                          # how people type it in English letters (needed for every language)
open = [..]  alone = [..]  shout = [..]  chatter = [..]
count = ["... {n} ..."]          # {n} headcount
place = ["... {place} ..."]
correct = ["... {n} ... {w} ..."]  # right number {n}, wrong number {w}; or only {n}
[roman.situation]                # one list per name in taxonomy.toml
[roman.vulnerability]
[roman.item]
[roman.spelling]                 # word = ["other ways people type it"], only words used above
[native]                         # same again in its own script, plus:
[native.place_names]             # gund = "..." for every place in places.toml
"""
import re
import sys
import tomllib
from pathlib import Path

from check_taxonomy import load


def read(path):
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


LATER = read(Path(__file__).parent / "taxonomy_extra.toml")   # may be missing; see messages.py
SECTIONS = ("situation", "vulnerability", "item")
NEEDED = {"open": 4, "alone": 2, "count": 3, "place": 3, "shout": 2, "chatter": 4, "correct": 2}


def check(path, t):
    lang, found = read(path), []
    for key in ("name", "spoken_by", "confidence", "roman"):
        if key not in lang:
            found.append(f"missing {key}")
    found += [f"spoken_by: unknown people '{p}'" for p in lang.get("spoken_by", {}) if p not in t["people"]]
    for script in ("roman", "native"):
        words = lang.get(script)
        if not words:
            continue
        phrases = []
        for key, least in NEEDED.items():
            entries = words.get(key, [])
            phrases += [(key, x) for x in entries]
            if len(entries) < least:
                found.append(f"{script}.{key}: needs at least {least}")
            for x in entries:
                want = {"count": {"n"}, "place": {"place"}, "correct": {"n"}}.get(key, set())
                blanks = set(re.findall(r"\{(\w+)\}", x))
                if not want <= blanks <= want | ({"w"} if key == "correct" else set()):
                    found.append(f"{script}.{key}: wrong blanks in '{x}'")
        for section in SECTIONS:
            have = words.get(section, {})
            found += [f"{script}.{section}: missing {n}" for n in t[section]
                      if not have.get(n) and n not in LATER.get(section, {})]
            found += [f"{script}.{section}: unknown {n}" for n in have if n not in t[section]]
            phrases += [(f"{section}.{n}", x) for n, xs in have.items() for x in xs]
        for where, x in phrases:
            if where not in ("chatter",) and re.search(r"\d", x.replace("4x4", "")):
                found.append(f"{script}.{where}: digits would be read as a headcount: '{x}'")
            if script == "roman" and not x.isascii():
                found.append(f"roman.{where}: not plain English letters: '{x}'")
            if script == "native" and where != "shout" and x.isascii() and "{" not in x:
                found.append(f"native.{where}: looks like roman: '{x}'")
        if script == "roman":
            used = set(re.findall(r"[a-z]+", " ".join(x for _, x in phrases).lower()))
            found += [f"roman.spelling: '{w}' is never used" for w in words.get("spelling", {}) if w not in used]
            if len(words.get("spelling", {})) < 15:
                found.append("roman.spelling: needs at least 15 words")
        else:
            found += [f"native.place_names: missing {p}" for p in t["place"] if p not in words.get("place_names", {})]
    return found


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    t, failed = load(), False
    for path in sys.argv[1:] or sorted(Path(__file__).parent.glob("lang/*.toml")):
        found = check(path, t)
        failed |= bool(found)
        print(f"{path}: {len(found)} problems", *found[:40], sep="\n  ")
    sys.exit(failed)
