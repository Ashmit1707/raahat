"""Check the three taxonomy files for mistakes and gaps, then print sizes."""
import csv
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).parent
EVENTS = HERE.parent / "research" / "data" / "winter_events.csv"
LANGUAGES = ("en", "hg", "hi")


def load():
    """Merge taxonomy*.toml, places.toml and scenes*.toml. The same name twice is an error."""
    merged = {}
    for path in sorted(HERE.glob("taxonomy*.toml")) + [HERE / "places.toml"] + sorted(HERE.glob("scenes*.toml")):
        for section, entries in tomllib.loads(path.read_text(encoding="utf-8")).items():
            if section not in merged:
                merged[section] = entries
                continue
            clash = set(merged[section]) & set(entries)
            if clash:
                raise ValueError(f"{path.name}: {section} already has {sorted(clash)}")
            merged[section] |= entries
    return merged


def problems(t, event_ids):
    found = []
    terrain = {p["kind"] for p in t["place"].values()}

    def known(where, names, allowed):
        found.extend(f"{where}: unknown '{n}'" for n in names if n not in allowed)

    def ordered(where, values):
        if len(values) != 3 or sorted(values) != values:
            found.append(f"{where}: needs [low, typical, high] in order")

    for section in ("incident", "people", "situation", "giver"):
        for name, entry in t[section].items():
            if entry.get("weight", 0) <= 0:
                found.append(f"{section}.{name}: weight must be above 0")
            known(f"{section}.{name}", entry["on"], terrain)
    for section in ("incident", "vulnerability", "people", "situation", "item", "giver", "trouble"):
        for name, entry in t[section].items():
            known(f"{section}.{name}", [entry["src"]] if "src" in entry else [], ("news", "similar", "paper", "measured"))
    for section in ("vulnerability", "situation", "item"):
        for name, entry in t[section].items():
            found.extend(f"{section}.{name}: no words in {x}" for x in LANGUAGES if not entry.get(x))
            known(f"{section}.{name}", entry.get("needs", []), t["item"])
    for name, kinds in t["who"].items():
        known(f"who.{name}", kinds, t["vulnerability"])
    for name, p in t["people"].items():
        known(f"people.{name}", [p["who"]], t["who"])
        ordered(f"people.{name}.size", p["size"])
    for name, s in t["situation"].items():
        if "becomes" in s:
            known(f"situation.{name}.becomes", [s["becomes"]["to"]], t["situation"])
    for name, g in t["giver"].items():
        known(f"giver.{name}", g["gives"], t["item"])
        ordered(f"giver.{name}.fails", g["fails"])
        for item, amount in g["gives"].items():
            ordered(f"giver.{name}.{item}", amount)
    for name, x in t["trouble"].items():
        if "rate" in x:
            ordered(f"trouble.{name}.rate", x["rate"])
    for road in t["road"]:
        known("road", road["between"], t["place"])
        ordered(f"road {road['between']}", road["slow"])

    given = {item for g in t["giver"].values() for item in g["gives"]}
    found.extend(f"item.{item}: nobody gives it" for item in t["item"] if item not in given)

    for name, s in t["scene"].items():
        where = f"scene.{name}"
        for key, section in (("incident", "incident"), ("people", "people"), ("situation", "situation")):
            known(where, [s[key]], t[section])
        known(where, s["places"], t["place"])
        known(where, s["trouble"], t["trouble"])
        known(where, s.get("givers", []), t["giver"])
        known(where, s.get("extra_needs", []), t["item"])
        known(where, s.get("like", []), event_ids)
        ordered(f"{where}.groups", s["groups"])
        if not 1 <= s.get("size", 1) <= 1000:
            found.append(f"{where}: size must be 1 to 1000")
        for x in s.get("offers", []):
            if x["giver"] not in t["giver"] or x["item"] not in t["item"] or x["quantity"] < x.get("real", 1):
                found.append(f"{where}: bad offer {x}")
        if s["people"] in t["people"]:
            known(where, s.get("vulnerable", []), t["who"][t["people"][s["people"]]["who"]])
        for place in s["places"]:
            for key, section in (("incident", "incident"), ("people", "people"), ("situation", "situation")):
                entry = t[section].get(s[key])
                if entry and place in t["place"] and t["place"][place]["kind"] not in entry["on"]:
                    found.append(f"{where}: {s[key]} cannot be at {place}")
    for key in ("incident", "people", "situation"):      # everything is shown at least once
        used = {s[key] for s in t["scene"].values()}
        found.extend(f"{key}.{n}: in no scene" for n in t[key] if n not in used)
    return found


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    t = load()
    ids = {row["event_id"] for row in csv.DictReader(EVENTS.open(encoding="utf-8"))}
    broken = problems(t, ids)
    for section in ("incident", "people", "vulnerability", "situation", "item", "giver", "trouble", "place", "scene"):
        print(f"{section:14}{len(t[section])}")
    base = sum(len({p["kind"] for p in t["place"].values()} & set(i["on"]) & set(p2["on"]) & set(s["on"]))
               for i in t["incident"].values() for p2 in t["people"].values() for s in t["situation"].values())
    print(f"{'combinations':14}{base}")
    print(f"{'from events':14}{sum('like' in s for s in t['scene'].values())} of {len(t['scene'])} scenes")
    print("problems:", "\n  ".join([""] + broken) if broken else "none")
    sys.exit(bool(broken))
