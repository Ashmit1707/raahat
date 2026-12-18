"""Print a varied sample of incidents to read by eye. Run: python sample.py [how many] [seed]"""
import random
import sys

from check_taxonomy import load
from messages import Writer, is_emergency
from timeline import Incident


def pick(t, n, seed):
    """One scene of each incident type first, then emergencies, supply scenes and chains, then anything."""
    rng, scenes, chosen = random.Random(seed), t["scene"], []
    names = rng.sample(list(scenes), len(scenes))
    tests = [lambda x, i=i: x["incident"] == i for i in t["incident"]] + [
        lambda x: is_emergency(t, x["situation"], x.get("vulnerable", [])), lambda x: len(x.get("givers", [])) > 1,
        lambda x: "chain" in x, lambda x: x["groups"][2] > 10, lambda x: "like" in x]
    for test in tests + [lambda x: True] * n:
        chosen += [s for s in names if s not in chosen and test(scenes[s])][:1]
    return chosen[:n]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    t = load()
    n, seed = (int(x) for x in (sys.argv[1:] + ["30", "7"][len(sys.argv) - 1:])[:2])
    writer = Writer(t)
    for scene in pick(t, n, seed):
        Incident(t, writer, scene, seed).show()
