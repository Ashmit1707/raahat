"""Turn a scene into the messages a person might really send. Seeded rules only, no AI.
Facts are chosen first and returned beside the text, so the right answer is always known.
Run: python messages.py [clean|messy|awful] [language]      for example: python messages.py messy tamil"""
import random
import re
import sys
from pathlib import Path

from check_taxonomy import load
from languages import read

HERE = Path(__file__).parent
MESSY = read(HERE / "messy.toml")
SCRIPTS = {"roman": 60, "native": 40}        # how people type; our assumption
LOCALS = {"local_household", "elderly_couple", "herders", "pony_handlers", "hotel_staff", "clinic_staff"}
# letters plus the vowel signs and accents that Indian and Arabic scripts attach to them
WORD = re.compile(r"(?:[^\W\d_]|[\u0300-\u036f\u064b-\u065f\u0670\u0900-\u0965\u0970-\u0dff\u200c\u200d])+")


class Voice:
    """One language in one script. Looks up its own phrase, then Hinglish or English."""

    def __init__(self, t, code, fallback=None):
        self.t, self.code, self.fallback = t, code, fallback
        self.core = fallback is None
        if self.core:
            self.name, self.script = code, "native" if code == "hi" else "roman"
            self.checked = True
            self.data = t["message"]["words"][code] | {
                "chatter": MESSY["chatter"][code], "correct": MESSY["correct"][code],
                "spelling": MESSY["spelling"][code]}
        else:
            self.name, self.script = code.split(".")
            lang = read(HERE / "lang" / f"{self.name}.toml")
            self.checked = False          # no speaker has read these files yet
            self.data = lang[self.script]
        self.spelling = {k.lower(): v for k, v in self.data.get("spelling", {}).items()}

    def phrase(self, section, name, rng):
        found = self.t[section][name].get(self.code) if self.core else self.data[section].get(name)
        return (rng.choice(found), self) if found else self.fallback.phrase(section, name, rng)

    def words(self, key):
        return self.data[key]

    def place(self, place):
        if self.code == "hi":
            return self.t["place"][place]["hi"]
        return self.data.get("place_names", {}).get(place) or self.t["place"][place]["name"]


class Writer:
    def __init__(self, t):
        self.t = t
        self.voices = {code: Voice(t, code) for code in ("en", "hg", "hi")}
        self.spoken = {}
        for path in sorted((HERE / "lang").glob("*.toml")):
            lang = read(path)
            self.spoken[path.stem] = lang["spoken_by"]
            fallback = self.voices["en" if path.stem == "tamil" else "hg"]
            for script in SCRIPTS:
                if script in lang:
                    self.voices[f"{path.stem}.{script}"] = Voice(t, f"{path.stem}.{script}", fallback)

    def pick_voice(self, people, rng, language=None):
        if people == "foreign_tourists" and not language:
            return self.voices["en"]
        weights = {language: 1} if language else dict(self.t["message"]["language"]) | {
            name: by[people] for name, by in self.spoken.items() if by.get(people)}
        name = rng.choices(list(weights), list(weights.values()))[0]
        if name in self.voices:
            return self.voices[name]
        scripts = [s for s in SCRIPTS if f"{name}.{s}" in self.voices]
        return self.voices[f"{name}.{rng.choices(scripts, [SCRIPTS[s] for s in scripts])[0]}"]

    def write(self, truth, rng, level="messy", language=None):
        """Return (list of messages, what those messages actually say)."""
        t, mess, flaw = self.t, MESSY["level"][level], self.t["message"]["flaw"]
        voice = self.pick_voice(truth["people"], rng, language)

        def hit(kind):
            return rng.random() < mess[kind]

        def say(section, name):      # people slip into Hinglish or English mid-message
            used = voice
            if voice.script == "roman" and truth["people"] != "foreign_tourists" and hit("mix"):
                used = self.voices[rng.choice(("en", "hg"))]
            return used.phrase(section, name, rng)

        def own(key):
            return rng.choice(voice.words(key)), voice

        said = {"size": None, "place": None, "situation": truth["situation"],
                "needs": [], "language": voice.name,
                "script": voice.script, "phrases_checked_by_speaker": voice.checked}
        # needs the situation hints at without naming: right to infer, not wrong to ask about
        hinted = t["situation"][truth["situation"]]["needs"] + truth["needs"]
        opening = [] if hit("drop") else [own("open")]
        body, after = [say("situation", truth["situation"])], []
        # the first is always mentioned; stressed people may forget to mention the others
        said["vulnerable"] = [v for i, v in enumerate(truth["vulnerable"]) if i == 0 or not hit("drop")]
        said["emergency"] = is_emergency(t, truth["situation"], said["vulnerable"])
        body += [say("vulnerability", v) for v in said["vulnerable"]]
        number = truth["size"]
        about_others = truth["situation"] == "asking_for_other" or number == 1 and truth["situation"] == "under_roof"
        if rng.random() > flaw["no_headcount"] and not about_others:
            said["size"] = number
            if number == 1 and "woman_alone" in truth["vulnerable"]:
                pass                                   # she already says she is alone
            elif number == 1:
                body.insert(0, own("alone"))
            else:
                if number > 2 and hit("correct"):
                    wrong = number + rng.choice((-1, 1, 2))
                    after.append((own("correct")[0].replace("{w}", str(wrong)).replace("{n}", str(number)), voice))
                    number = wrong
                bare = {"en": f"{number} ppl", "hg": f"{number} log"}.get(voice.code)
                body.insert(0, (bare, voice) if bare and hit("bare")
                            else (own("count")[0].replace("{n}", str(number)), voice))
        if rng.random() > flaw["no_place"]:
            said["place"] = truth["place"]
            pattern = "{place}" if hit("bare") else own("place")[0]
            body.append((pattern.replace("{place}", voice.place(truth["place"])), voice))
        if rng.random() > flaw["no_item"]:
            said["needs"] = [n for n in truth["needs"] if not hit("drop")]
            body += [say("item", n) for n in said["needs"]]
        said["hinted"] = [n for n in dict.fromkeys(hinted) if n not in said["needs"]]
        if hit("chatter"):
            lines = list(voice.words("chatter"))
            if voice.core and truth["people"] not in LOCALS:
                lines += MESSY["chatter"]["visitor"][voice.code]
            body.append((rng.choice(lines), voice))
        if rng.random() < flaw["shouting"]:
            body.append(own("shout"))
        if hit("shuffle"):
            rng.shuffle(body)

        texts = [_rough(text, v, mess, rng) for text, v in opening + body]
        out = [texts[0]]
        for text in texts[1:]:
            if hit("split"):
                out.append(text)
            else:
                out[-1] += (", " if level == "clean" else rng.choice((" ", " ", ", ", "... "))) + text
        return out + [_rough(text, v, mess, rng) for text, v in after], said


def facts(t, scene, rng):
    s = t["scene"][scene]
    low, typical, high = t["people"][s["people"]]["size"]
    size = s.get("size") or round(rng.triangular(low, high, typical))
    weak = s.get("vulnerable", [])
    size = max(size, 1 if "size" in s else len(weak))       # room for everyone the scene names
    weak = weak[:size]
    return {"scene": scene, "people": s["people"], "size": size,
            "place": rng.choice(s["places"]), "situation": s["situation"], "vulnerable": weak,
            "needs": named_needs(t, s["situation"], weak, s.get("extra_needs", [])),
            "emergency": is_emergency(t, s["situation"], weak)}


def named_needs(t, situation, vulnerable, extra=()):
    """What people are likely to ask for out loud: the two main needs, plus special ones."""
    return list(dict.fromkeys(t["situation"][situation]["needs"][:2] + list(extra)
                              + [n for v in vulnerable for n in t["vulnerability"][v]["needs"]]))


def is_emergency(t, situation, vulnerable):
    return any(e.get("emergency") for e in
               [t["situation"][situation]] + [t["vulnerability"][v] for v in vulnerable])


def _rough(text, voice, mess, rng):
    places = {k.lower(): v for k, v in MESSY["spelling"]["place"].items()}

    def change(match):
        word = match[0]
        if word.lower() in places:
            return rng.choice(places[word.lower()]) if rng.random() < mess["spelling"] else word
        if word.lower() in voice.spelling and rng.random() < mess["spelling"]:
            return rng.choice(voice.spelling[word.lower()])
        if len(word) > 4 and word.isascii() and rng.random() < mess["typo"]:
            i = rng.randrange(1, len(word) - 2)
            return word[:i] + word[i + 1] + word[i] + word[i + 2:]
        return word

    return re.sub(r"\s+", " ", WORD.sub(change, text)).strip()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    level, language = (sys.argv[1:] + [None, None])[:2]
    t, rng = load(), random.Random(11)
    writer = Writer(t)
    for name in [language] if language else ["en", "hg", "hi", *writer.spoken]:
        speakers = writer.spoken.get(name, t["people"])
        scenes = [s for s, x in t["scene"].items() if x["people"] in speakers]
        print(f"\n===== {name}")
        for scene in rng.sample(scenes, 5 if language else 2):
            truth = facts(t, scene, rng)
            texts, said = writer.write(truth, rng, level or "messy", name)
            print(*[f"  > {x}" for x in texts], sep="\n")
            print(f"    really: {truth['size']} {truth['people']} at {truth['place']}, {truth['situation']}, "
                  f"needs {truth['needs']}" + (" EMERGENCY" if truth["emergency"] else ""))
