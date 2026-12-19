"""Lowest temperature expected at a relief hub, from Open-Meteo. No key. Its free service is for non-commercial use: https://open-meteo.com/en/terms
Planning never depends on it: without an answer in time, coldest() returns None and the planner assumes a cold night and says so."""
import json
import math
import os
import threading
import time
import urllib.request

# Same hubs and positions as INCIDENTS in web/src/relief/data.ts
HUBS = {"sonamarg-avalanche":(34.3036,75.2933),"gund-power":(34.2586,75.0655),"kangan-roof":(34.2627,74.9056)}
HOURS = 12
WAIT = 2.5                  # seconds. A name lookup can hang longer than any socket timeout, so the call runs in a thread
KEEP, RETRY = 1800, 120     # seconds to keep an answer, and to leave the service alone after a failure
found = {}


def fetch(lat, lon):
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&hourly=temperature_2m&forecast_hours={HOURS}&timezone=UTC"
    with urllib.request.urlopen(url, timeout=WAIT) as reply:
        return min(json.loads(reply.read(100_000))["hourly"]["temperature_2m"])


def coldest(hub):
    if hub not in HUBS or os.getenv("RAAHAT_FORECAST") == "off":
        return None
    until, celsius = found.get(hub, (0, None))
    if time.monotonic() < until:
        return celsius
    box = []

    def ask():
        try:
            value = fetch(*HUBS[hub])
            if type(value) in (int, float) and math.isfinite(value) and -70 < value < 60:
                box.append(value)
        except Exception:   # offline, slow, refused or an odd reply: all mean "not known"
            pass
    thread = threading.Thread(target=ask, daemon=True)
    thread.start()
    thread.join(WAIT)
    celsius = box[0] if box else None
    found[hub] = time.monotonic() + (RETRY if celsius is None else KEEP), celsius
    return celsius
