"""Normal drive times from Amazon Location Service. They know the road, not tonight's snow: reach.py adds that.

Four lookups, then nothing for a day. Off unless RAAHAT_LOCATION=on. Until then the coarse times in rules.py are used.
Only fixed town coordinates are sent, never where a person is."""
import json
import os
import time
from pathlib import Path

import rules as R

FILE = Path(__file__).resolve().parent / "saved" / "normal_minutes.json"
KEEP_S = 24 * 3600


def normal_minutes():
    """(minutes per stretch, where they come from)"""
    try:
        saved = json.loads(FILE.read_text(encoding="utf-8"))
        if time.time() - saved["when"] < KEEP_S and len(saved["minutes"]) == len(R.STRETCHES):
            return saved["minutes"], "Amazon Location"
    except (OSError, ValueError, KeyError, TypeError):
        pass                                # never asked, or the file is broken: ask again
    if os.environ.get("RAAHAT_LOCATION") != "on":
        return R.NORMAL_MINUTES, "coarse table"
    try:
        minutes = _ask()
    except Exception as e:                  # a map that does not answer must not stop the engine
        return R.NORMAL_MINUTES, f"coarse table ({type(e).__name__})"
    try:
        FILE.parent.mkdir(exist_ok=True)
        FILE.write_text(json.dumps({"when": time.time(), "minutes": minutes}), encoding="utf-8")
    except OSError:
        pass
    return minutes, "Amazon Location"


def _ask():
    import boto3
    from botocore.config import Config
    client = boto3.client("geo-routes", region_name="ap-southeast-2",
                          config=Config(connect_timeout=5, read_timeout=10, retries={"total_max_attempts": 2, "mode": "standard"}))
    out = []
    for (a, b), coarse in zip(R.STRETCHES, R.NORMAL_MINUTES):
        (lat1, lon1), (lat2, lon2) = R.AT[a], R.AT[b]
        route = client.calculate_routes(Origin=[lon1, lat1], Destination=[lon2, lat2], TravelMode="Car")["Routes"][0]
        minutes = route["Summary"]["Duration"] / 60
        if not coarse / 2 < minutes < coarse * 3:       # a detour over another valley, or nonsense
            raise ValueError(f"{a} to {b}: {minutes:.0f} minutes cannot be right")
        out.append(round(minutes, 1))
    return out


if __name__ == "__main__":
    print(*normal_minutes())
