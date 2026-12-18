"""Play one scene out hour by hour. Seeded rules only, no AI.

  hidden  = what really happens: groups, needs, offers, roads, weather, and what would go wrong with each delivery
  feed    = all the engine may see: messages, offers, road news. Contains no link to the hidden groups
  key     = for scoring only: feed id -> which group or offer it is about, and what the text really says

The world never reacts to the engine. What would go wrong with a delivery is fixed in advance on each offer
("fate"), so two engines given the same seed face exactly the same world.
Every number in ASSUMED is our guess. Rates come from taxonomy.toml.

Normally an incident is as big as its story. A road scene can also be given a real stranding's size (see SIZES).

Run: python timeline.py SCENE [seed] [small|typical|large|extreme]     for example: python timeline.py phones_go_dark 3"""
import csv
import math
import random
import sys
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path

from check_taxonomy import load
from messages import Writer, facts, is_emergency, named_needs

WEATHER = Path(__file__).parent.parent / "research" / "data" / "weather_corrected"     # why corrected: weather_correction.md
HOURS = 16

# Kilometres from Kangan. Hubs: OSRM. Villages: interpolated by longitude. Hung, the roads and the meadow: guessed.
KM = {"kangan": 0, "cherwan": 4.9, "mamar": 9.6, "hariganiwan": 12.3, "kangan_gund_road": 15, "gund": 21.4,
      "gund_gagangir_road": 27, "kullan": 27.7, "gagangir": 32.5, "sonamarg_tunnel": 36.7, "hung": 41,
      "sonamarg": 45, "sonamarg_meadow": 46, "nilgrar": 49.5, "baltal": 61, "zojila": 68.5}
LEGS = [("kangan", "gund"), ("gund", "gagangir"), ("gagangir", "sonamarg"), ("sonamarg", "zojila")]

ASSUMED = {
    "first_message_h": (0.1, 0.7, 4),             # stuck -> first message: smallest, typical, largest
    "offer_peak_h": 2.5, "offer_spread_h": 1.0,   # offers rise then fade (shape: Schweitzer & Mach 2008)
    "givers_base": (2, 4, 9), "people_per_giver": 25,
    "givers_most": 60, "givers_level_off": 600,   # local help flattens out: see scale.md
    "agency_share": 0.37,                         # share of a crowd on the pass the army can house: E19, E25
    "story_silent": 0.3,                          # groups that never write to us
    "night": (22, 6), "shop_asleep": 0.95, "others_asleep": 0.6,
    "also_water": 0.4,                            # a giver who has water lists it besides the main offer
    "meal_window_h": (2, 4), "stock_window_h": (8, 24),
    "blankets_missing": (0.5, 1.0),               # share of a group with none
    "meal_gap_h": 7, "litres_per_vehicle": 5, "people_per_vehicle": 4,     # 4: median of real events
    "closure_h": (3, 6, 12), "long_closure": 0.3,  # a long one outlasts the run. Two modes: press reports
    "update_sent": 0.7, "tells_when_cancelling": 0.7, "rescue_h": (1, 2, 5), "walk_h": (1, 4),
    "illness_mentioned": 0.15,                    # most people with a long illness are not in trouble tonight
    # litres left are guesses; litres burned per hour are measured (parameters.md). A heated vehicle lasts left / burned
    "fuel_left": {"car": (3, 10, 25), "truck": (10, 40, 150)},
    "fuel_per_h": {"car": (0.6, 1.1, 1.9), "truck": (0.9, 1.5, 2.1)},
    "blankets_below_minus_10": 2,                 # ICRC/IFRC: one good blanket gives half the warmth needed at -10 C
    "dig_out_h": (2, 5, 14), "rescue_slower_if_shut": 2,
}
# How big a stranding can be: (people, share of groups that never write). Evidence: research/scale.md.
# People: press reports for typical and large; small rests on two reports; extreme is a stress test, never reported here.
# Silent share: our guess. No study measures it.
SIZES = {"small": (60, 0.30), "typical": (300, 0.50), "large": (1000, 0.60), "extreme": (2600, 0.65)}
# Who is in the queue: out of 100 vehicles, and people in each (smallest, typical, largest). Guesses fitted to E01 and E30.
QUEUE = {"cars": {"car": 55, "goods": 28, "shared_taxi": 6, "public_bus": 1, "truck_crew": 10},
         "trucks": {"car": 7, "goods": 0, "shared_taxi": 3, "public_bus": 5, "truck_crew": 85}}
RIDERS = {"car": (1, 3, 5), "goods": (1, 1, 2), "shared_taxi": (4, 7, 10), "public_bus": (10, 20, 30), "truck_crew": (1, 2, 3)}
CARS = ["tourist_family", "tourist_friends", "ladakh_travellers"]
TRUCKS = {"truck_crew", "truck_convoy", "fruit_truck_crew", "livestock_truck_crew", "fuel_tanker_crew"}
VEHICLE = {"cold_vehicle", "warm_vehicle", "out_of_fuel", "stuck_in_tunnel", "outside_vehicle", "out_of_money"}
BLOCKS = {"avalanche_road": "closed", "landslide": "closed", "blizzard": "closed", "tunnel_shut": "closed",
          "tunnel_smoke": "closed", "one_way_hold": "one_way", "traffic_jam": "blocked", "vehicle_crash": "blocked",
          "vehicle_breakdown": "blocked", "village_cut_off": "closed", "avalanche_warning": "closed",
          "heavy_snow": "closed", "black_ice": "chains_only"}
QUICK = {"one_way_hold", "traffic_jam", "vehicle_breakdown", "vehicle_crash", "tunnel_smoke"}
SNOWY = {"heavy_snow", "blizzard", "avalanche_road", "avalanche_camp", "avalanche_warning", "village_cut_off",
         "roof_collapse"}
SHOPS = {"grocery_shop", "clothes_shop", "chemist", "tour_gear_shop", "bedding_hire", "bakery", "fodder_seller",
         "city_collection", "school", "fuel_pump", "mechanic", "roadside_dhaba"}
FOR_ONE = {"medicine", "ambulance", "rescue", "coordinator_visit", "medical_check", "oxygen", "tow_or_mechanic",
           "snow_chains", "baby_food", "nappies", "sanitary_pads"}         # wanted once, not once per person
FOOD, GOODS = {"meals", "water", "hot_drinks"}, {"blankets", "winter_clothing", "dry_rations", "meals", "diesel", "petrol"}
CARRIED = {"late_delivery", "short_delivery", "no_one_to_carry", "wrong_drop_point", "helper_gets_stuck"}
LONG_ILLNESS = {"diabetic", "heart_patient", "fever", "altitude_sick", "cannot_walk_far", "deaf", "blind", "wheelchair"}
CAN_STAY = {"cold_vehicle", "warm_vehicle", "out_of_fuel", "stuck_in_tunnel", "in_tent", "cold_room", "tin_shed",
            "power_cut_home", "frozen_pipes", "home_cut_off", "warm_home", "warm_room", "asking_for_other", "out_of_money"}
SELLS = SHOPS - {"city_collection", "school"} | {"budget_hotel", "large_hotel", "homestay", "driver_4x4", "generator_owner"}
OFFICIAL = {"army_camp": "Army camp", "police_sdrf": "Police and rescue post", "health_centre": "Health centre",
            "road_agency": "Road crew", "city_collection": "City collection drive", "fellow_traveller": "Fellow traveller",
            "driver_4x4": "4x4 driver", "volunteer_group": "Volunteers", "government_lodge": "Government lodge"}
CONDITIONS = {"place": ["families only", "women and children first", "you must come here"],
              "kept": ["you must collect it", "our village first", "please return it"],
              "trip": ["only in daylight", "only if the road is open"],
              "used_up": ["you must collect it", "take the whole lot"]}
# consequences.py plays these four out, once an engine decides
NOT_SIMULATED = {"coordinator_busy": "depends on our own app", "items_not_returned": "depends on what the engine gives",
                 "shelter_fills_up": "depends on who the engine sends", "unsafe_heat": "the emergency is the situation itself"}
CLEARED = "cleared, not open yet"
CLOSING = {"en": ["we have left now, no need to send anything", "we got help, please give it to someone else"],
           "hg": ["hum nikal gaye, ab kuch mat bhejo", "help mil gayi, kisi aur ko de do"],
           "hi": ["हम निकल गए, अब कुछ मत भेजिए", "मदद मिल गई, किसी और को दे दीजिए"]}


def can_be_sized(t, scene):
    s = t["scene"][scene]
    return s["situation"] in VEHICLE and t["place"][s["places"][0]]["kind"] in ("road", "pass", "tunnel") \
        and s["people"] not in ("bikers", "rescue_team") and s["groups"][2] >= 5


def leg_of(place):
    if place == "sonamarg_meadow":
        return 2
    return next((i for i, end in enumerate((21.4, 32.5, 45)) if KM[place] <= end), 3)


def site_of(place):
    km = KM[place]
    return "kangan" if km < 12 else "gund" if km < 30 else "sonamarg" if km < 55 else "zojila"


@lru_cache
def weather():
    """{site: [(time, celsius, snow cm)]}, all winters, hour by hour."""
    out = {}
    for site in ("kangan", "gund", "sonamarg", "zojila"):
        out[site] = []
        for path in sorted(WEATHER.glob(f"{site}_20??-??_hourly.csv")):
            lines = path.read_text(encoding="utf-8").splitlines()
            start = next(i for i, x in enumerate(lines) if x.startswith("time,"))
            out[site] += [(r[0], float(r[1]), float(r[2])) for r in csv.reader(lines[start + 1:])]
    return out


def skewed(low, typical, high, rng):
    """Many small, a few very large."""
    u, top = rng.random(), min(high, 2 * typical)
    a, b = (low, typical) if u < 0.5 else (typical, top) if u < 0.92 else (top, high)
    return max(1, round(rng.uniform(a, b)))


class Incident:
    def __init__(self, t, writer, scene, seed=0, level="messy", scale=None, size=None):
        self.t, self.writer, self.scene, self.seed, self.level = t, writer, scene, seed, level
        self.scale = scale or {}                    # e.g. {"duplicate_report": 1.5} to test an assumption
        self.s, self.size, self.used = t["scene"][scene], size, set()
        if size and not can_be_sized(t, scene):
            raise ValueError(f"{scene} is not a road stranding, so it keeps its story's size")
        self.forced = set(self.s.get("trouble", []))    # the scene's own troubles must happen
        self.todo = set(self.forced)                    # ... and have not happened yet
        self.happened, self.groups, self.offers, self.feed, self.key = set(), [], [], [], {}
        self._weather()
        self._roads()
        self._signal()
        self._groups()
        self._messages()
        self._offers()
        self._finish()

    # ------------------------------------------------------------ helpers
    def rng(self, *name):
        """Each question gets its own random stream, so changing one rate changes nothing else."""
        return random.Random(":".join(map(str, (self.scene, self.seed, *name))))

    def hit(self, trouble, who, ours=False):
        """Does this trouble strike? Asked once per group or offer, only where it could.
        A trouble the scene is about always strikes the first of its own groups or offers that it can."""
        rate = self.t["trouble"][trouble].get("rate", [0, 0, 0])[1] * self.scale.get(trouble, 1)
        if ours and trouble in self.todo or self.rng("trouble", trouble, who).random() < rate:
            self.happened.add(trouble)
            if ours:
                self.todo.discard(trouble)
            return True
        return False

    def public(self, kind, rng):
        """An id the engine may see. Never used twice."""
        n = rng.randrange(1000, 9999)
        while (kind, n) in self.used:
            n += 1
        self.used.add((kind, n))
        return f"{kind}-{n}"

    def hour(self, h):
        return (self.start + h) % 24

    def clock(self, h):
        minutes = round((self.start + h) * 60)
        return f"{minutes // 60 % 24:02d}:{minutes % 60:02d}"

    def asleep(self, h):
        a, b = ASSUMED["night"]
        return self.hour(h) >= a or self.hour(h) < b

    def celsius(self, place, h):
        return self.temps[site_of(place)][min(int(h), HOURS)][0]

    def road(self, leg, h):
        return [s for at, s, _ in self.legs[leg] if at <= h][-1]

    def kind(self, place):
        return self.t["place"][place]["kind"]

    # ------------------------------------------------------------ the world
    def _weather(self):
        """Replay a real stretch of winter that looks like the scene."""
        s, rng, data = self.s, self.rng("weather"), weather()
        self.place = self.rng("place").choice(s["places"])
        self.start = s.get("hour", rng.choice([14, 16, 17, 18, 19, 20, 21, 23, 2, 6]))
        rows, local = data[site_of(self.place)], data[site_of(self.place)]
        for need_local, warmest in ((5, -1), (3, 1.5), (1, 2.5), (0, 99)):      # insist on real snow first, then relax
            fits = []
            for i in range(6, len(rows) - HOURS - 1):
                if int(rows[i][0][11:13]) != self.start or datetime.fromisoformat(rows[i + HOURS][0]) \
                        - datetime.fromisoformat(rows[i][0]) != timedelta(hours=HOURS):
                    continue                                        # the window jumps to the next winter
                temps = [x[1] for x in rows[i:i + HOURS]]
                if s["incident"] in SNOWY and (sum(x[2] for x in data["sonamarg"][i - 6:i + HOURS]) < 5
                                               or sum(x[2] for x in local[i:i + HOURS]) < need_local
                                               or sum(temps) / HOURS > warmest) \
                        or s["incident"] in ("cold_wave", "water_frozen", "black_ice") and min(temps) > -7 \
                        or "temperature_drops" in self.forced and min(temps) > temps[0] - 4:
                    continue
                fits.append((abs(temps[0] - s.get("celsius", temps[0])), i))
            if len(fits) >= 5:
                break
        fits.sort()
        i = rng.choice(fits[:15] if "celsius" in s else fits)[1]
        self.date = rows[i][0][:10]
        self.temps = {site: [x[1:] for x in data[site][i:i + HOURS + 1]] for site in data}

    def _roads(self):
        rng, incident, main = self.rng("roads"), self.s["incident"], leg_of(self.place)
        self.legs = []
        for i, (_, end) in enumerate(LEGS):
            snow = incident in SNOWY or sum(x[1] for x in self.temps[site_of(end)]) > 2
            states = [(0, "slow" if snow else "open", "snow" if snow else "normal")]
            if i == main and (incident in BLOCKS or self.s["situation"] in VEHICLE or "road_partly_open" in self.forced):
                states = [(0, BLOCKS.get(incident, "blocked"), incident.replace("_", " "))]
                if states[0][1] in ("one_way", "chains_only") and "road_closes" in self.forced:
                    states.append((rng.uniform(1, 4), "closed", "worse weather"))
                self._reopen(states, rng, states[-1][0])
            elif (snow or i == main and "road_closes" in self.todo) and self.hit("road_closes", f"leg{i}", i == main):
                at = rng.uniform(1, 6)
                states.append((at, "closed", "new snow" if snow else "ice"))
                self._reopen(states, rng, at)
            if i == main and states[-1][1] in ("open", "slow", "chains_only"):
                again = [x for x in ("second_avalanche", "road_reopens_shuts") if self.hit(x, "main", True)]
                if again:
                    states.append((states[-1][0] + rng.uniform(1, 2.5), "closed", again[0].replace("_", " ")))
            self.legs.append(states)
        if any(x[1] in ("closed", "blocked") for x in self.legs[main]):
            self.happened.add("road_closes")
        for i, states in enumerate(self.legs):
            name = f"{LEGS[i][0]} to {LEGS[i][1]}"
            for n, (at, state, _) in enumerate(states):
                if n == 0 and state in ("open", "slow"):
                    continue
                note = {"note": CLEARED} if states[n][2] == CLEARED else {}
                self._see(at + rng.uniform(0.2, 1.5), "road", {"road": name, "says": state} | note, {"true": state})
            if self.hit("road_status_disputed", f"leg{i}", i == main):
                at = states[-1][0] + rng.uniform(0.3, 2.5)
                at = at if at < HOURS else rng.uniform(1, 6)
                state = [s for a, s, _ in states if a <= at][-1]
                self._see(at, "road", {"road": name, "says": "open" if state not in ("open", "slow") else "closed"}, {"true": state})

    def _reopen(self, states, rng, at):
        must = self.forced & {"road_partly_open", "road_reopens_shuts", "second_avalanche", "road_cleared_not_opened"}
        quick = self.s["incident"] in QUICK
        if not must and not quick and rng.random() < ASSUMED["long_closure"]:
            return
        low, typical, high = ASSUMED["closure_h"]
        if quick:
            low, typical, high = low / 2, typical / 2, high / 1.5
        end = at + (rng.uniform(2, 5) if must else rng.triangular(low, high, typical))
        if not quick and self.asleep(end):                          # snow clearing waits for daylight
            day = end + (7 - self.hour(end)) % 24 + rng.uniform(0, 1.5)
            end = day if not must or day < HOURS - 2.5 else end
        if end >= HOURS:
            return
        if not quick and self.hit("road_cleared_not_opened", f"{at}", "road_cleared_not_opened" in must):
            states.append((end, states[-1][1], CLEARED))
            end += rng.uniform(1, 4)
            if end >= HOURS:
                return
        if "road_partly_open" in must or not quick and self.hit("road_partly_open", f"{at}"):
            self.happened.add("road_partly_open")
            states.append((end, "chains_only", "partly cleared"))
            if not must & {"road_reopens_shuts", "second_avalanche"} and end + 3 < HOURS:
                states.append((end + rng.uniform(1.5, 3), "slow", "cleared"))
        else:
            states.append((end, "slow", "cleared"))

    def _signal(self):
        rng, self.outages = self.rng("signal"), []
        for site in self.temps:
            main = site == site_of(self.place)
            if self.hit("signal_lost", site, main):
                at = rng.uniform(0, 5)
                self.outages.append((site, at, at + rng.uniform(1, 5)))

    def arrives(self, place, h):
        """A message written during an outage arrives when the signal returns."""
        for site, a, b in self.outages:
            if site == site_of(place) and a <= h < b:
                return b + self.rng("queue", place, h).uniform(0.02, 0.3)
        return h

    # ------------------------------------------------------------ people
    def _add_group(self, truth, at, why, first=False, extra=(), parent=None):
        g = {"id": f"G{len(self.groups) + 1}", "scene": truth["scene"], "people": truth["people"],
             "place": truth["place"], "from": at, "to": HOURS, "left": None, "parent": parent, "silent": False,
             "ours": truth["scene"] == self.scene and not parent,
             "extra": list(extra), "steps": [(at, truth["size"], truth["situation"], list(truth["vulnerable"]), why)]}
        g["stays"] = truth["situation"] in CAN_STAY \
            and self.rng("stays", g["id"]).random() < self.t["people"][g["people"]]["stays"]
        low, typical, high = ASSUMED["first_message_h"]
        g["speaks"] = at + min(high, max(low, self.rng("speaks", g["id"]).lognormvariate(math.log(typical), 0.8)))
        if first and "refuses_help" in self.forced:
            g["stays"] = True
        if parent and next(x for x in self.groups if x["id"] == parent)["silent"]:
            g["silent"], g["speaks"] = True, HOURS + 1
        if g["stays"]:
            self.happened.add("refuses_help")
        self.groups.append(g)
        return g

    def _from_scene(self, scene, rng, place=None, own=True):
        truth = facts(self.t, scene, rng)
        truth["place"] = place or truth["place"]
        if not own:                     # only the scene's first group has the people its story names
            truth["vulnerable"] = self._who_is_weak(truth, rng)
        return truth

    def _who_is_weak(self, truth, rng):
        """Draw who needs extra care, leaving out what makes no sense for this group in this place."""
        situation, size = self.t["situation"][truth["situation"]], truth["size"]
        if situation.get("emergency"):
            return []
        never = {"child_alone", "dialysis"} | (set() if size == 1 else {"woman_alone"}) \
            | ({"newborn", "infant", "child", "member_missing"} if size == 1 else set()) \
            | (set() if situation["exposure"] == "outdoors" else {"wet_clothes"}) \
            | ({"newborn", "infant", "child", "pregnant"} if truth["people"] == "elderly_couple" else set()) \
            | ({"severe_cold", "frostbite"} if "heated" in situation["exposure"].replace("unheated", "") else set()) \
            | (set() if KM[truth["place"]] >= 45 else {"altitude_sick"})
        weak = []
        for v in self.t["who"][self.t["people"][truth["people"]]["who"]]:
            share = self.t["vulnerability"][v]["share"] * (ASSUMED["illness_mentioned"] if v in LONG_ILLNESS else 1)
            if rng.random() < 1 - (1 - share) ** size and v not in never:
                weak.append(v)
        return weak[:min(3, size)]

    def _join(self, truth, at, why, **more):
        """Add a group, but only strand a vehicle while its road is blocked."""
        if truth["situation"] in VEHICLE and self.kind(truth["place"]) in ("road", "pass", "tunnel"):
            for place in (truth["place"], self.place):
                if self.kind(place) not in self.t["situation"][truth["situation"]]["on"] \
                        or self.kind(place) not in self.t["people"][truth["people"]]["on"]:
                    continue
                states = self.legs[leg_of(place)] + [(HOURS, "", "")]
                shut = [(a, b) for (a, x, _), (b, *_) in zip(states, states[1:]) if x not in ("open", "slow") and a < HOURS - 4]
                if any(a <= at < b - 1 for a, b in shut):
                    break
                if shut:
                    a, b = shut[0]
                    at = a + (min(b, HOURS) - a) * self.rng("join", at).uniform(0.05, 0.5)
                    break
            else:
                return
            truth["place"] = place
        self._add_group(truth, at, why, **more)

    def _groups(self):
        rng, s = self.rng("groups"), self.s
        low, typical, high = s["groups"]
        for i in range(1 if self.size else min(20, round(rng.triangular(low, high, typical)))):
            place = self.place if i == 0 or rng.random() < 0.6 else rng.choice(s["places"])
            truth = self._from_scene(self.scene, rng, place, own=i == 0)
            if i == 0:
                self._add_group(truth, 0, s["incident"].replace("_", " "), True, s.get("extra_needs", []))
            else:
                self._join(truth, rng.uniform(0, 4), s["incident"].replace("_", " "))

        if self.size:
            self._queue()

        def close(name):
            return [p for p in self.t["scene"][name]["places"] if abs(KM[p] - KM[self.place]) < 20]
        near = [n for n, x in self.t["scene"].items() if n != self.scene and x["incident"] == s["incident"] and close(n)
                and not is_emergency(self.t, x["situation"], x.get("vulnerable", []))]
        for name in rng.sample(near, min(len(near), rng.choice([0, 1, 2, 2, 3]))):
            self._join(self._from_scene(name, rng, rng.choice(close(name)), own=False), rng.uniform(0, 5), "caught nearby")
        if "chain" in s:
            self._join(self._from_scene(s["chain"], rng), rng.uniform(3, 7), f"led on from {self.scene}",
                       extra=self.t["scene"][s["chain"]].get("extra_needs", []))
        silent = SIZES[self.size][1] if self.size else ASSUMED["story_silent"]
        for g in self.groups[1:]:
            if g["scene"] != s.get("chain") and self.rng("silent", g["id"]).random() < silent:
                g["silent"], g["speaks"] = True, HOURS + 1
        for g in self.groups:           # splitting adds groups while we loop; they get a life too
            self._life(g)

    def _queue(self):
        """Fill the road with vehicles, one group each, until the stranding is as big as asked."""
        rng, s, people = self.rng("queue of vehicles"), self.s, self.groups[0]["steps"][0][1]
        mix = QUEUE["trucks" if s["people"] in TRUCKS else "cars"]
        for _ in range(5000):
            if people >= SIZES[self.size][0]:
                break
            vehicle = rng.choices(list(mix), list(mix.values()))[0]
            low, typical, high = RIDERS[vehicle]
            size = round(rng.triangular(low, high, typical))
            who = {"car": "taxi_driver" if size == 1 else s["people"] if s["people"] == "commuters" else rng.choice(CARS),
                   "goods": "truck_crew"}.get(vehicle, vehicle)
            place = self.place if rng.random() < 0.6 else rng.choice(s["places"])
            if self.kind(place) not in self.t["people"][who]["on"]:
                continue
            truth = {"scene": self.scene, "people": who, "place": place, "size": size, "situation": s["situation"], "vulnerable": []}
            truth["vulnerable"] = self._who_is_weak(truth, rng)
            before = len(self.groups)                        # half are there at the start, the rest arrive over 6 hours
            self._join(truth, rng.uniform(0, 0.3 if rng.random() < 0.5 else 6), s["incident"].replace("_", " "))
            people += size * (len(self.groups) - before)

    def _life(self, g):
        """Everything that will happen to one group, in time order."""
        rng, ours, t = self.rng("life", g["id"]), g["ours"], self.t
        at, size, situation, weak, _ = g["steps"][0]
        kind, changes = self.kind(g["place"]), []
        becomes = t["situation"][situation].get("becomes")
        if becomes:
            low, typical, high = becomes["hours"]
            lasts = rng.triangular(low, high, typical)
            if situation == "warm_vehicle":
                engine = "truck" if g["people"] in TRUCKS | {"public_bus", "tour_bus"} else "car"
                (a, b, c), (d, e, f) = ASSUMED["fuel_left"][engine], ASSUMED["fuel_per_h"][engine]
                lasts = rng.triangular(a, c, b) / rng.triangular(d, f, e)
            changes.append((at + lasts, "fuel ran out",
                            "cold_vehicle" if kind == "tunnel" else becomes["to"]))
        if situation == "stuck_in_tunnel" and rng.random() < 0.3:
            changes.append((at + rng.uniform(4, 10), "engine switched off", "cold_vehicle"))
        if situation == "turned_away":
            to = "crowded_hall" if kind == "village" or kind == "town" and rng.random() < 0.6 else "cold_vehicle"
            changes.append((at + rng.uniform(1, 4), "stopped looking for a room", to))
        if not g["parent"]:
            if self.hit("group_grows", g["id"], ours):
                changes.append((at + rng.uniform(1, 4), "more people joined", "grow"))
            if size > max(1, len(weak)) and (size > 3 or ours) and self.hit("group_splits", g["id"], ours):
                changes.append((at + rng.uniform(1, 4), "some left the group", "split"))
            calm = not t["situation"][situation].get("emergency")
            if (calm or ours) and self.hit("need_changes", g["id"], ours):
                changes.append((at + rng.uniform(1, 4), *(("someone got hurt", "minor_injury") if "fever" in weak
                                                         else ("someone fell ill", "fever"))))
        for h, why, to in sorted(changes):
            if h >= HOURS:
                continue
            _, size, situation, weak, _ = g["steps"][-1]
            if to == "grow":
                size += rng.randint(1, max(1, size // 2))
            elif to == "split":
                away = rng.randint(1, max(1, min(size // 2, size - len(weak))))
                size -= away
                weak = weak[:size]
                walk = situation in VEHICLE and kind in ("road", "pass")
                self._add_group({"scene": g["scene"], "people": "walkers" if walk else g["people"], "place": g["place"],
                                 "size": away, "vulnerable": [], "situation": "walking_in_snow" if walk else situation},
                                h, f"split from {g['id']}", parent=g["id"])
            elif to in ("fever", "minor_injury"):
                weak = [*weak, to] if len(weak) < size else [*weak[:-1], to]
            else:
                situation = to
            g["steps"].append((h, size, situation, weak, why))
        self._end(g, rng)

    def _end(self, g, rng):
        at, size, situation, weak, _ = g["steps"][0]
        ends = []
        urgent = [v for v in weak if self.t["vulnerability"][v].get("emergency")]
        danger = self.t["situation"][situation].get("emergency")
        heard = self.arrives(g["place"], g["speaks"])               # nobody is rescued before anyone knows
        shut = self.road(leg_of(g["place"]), min(heard, HOURS)) == "closed"
        low, typical, high = ASSUMED["dig_out_h" if situation == "under_avalanche" else "rescue_h"]
        h = heard + rng.triangular(low, high, typical) * (ASSUMED["rescue_slower_if_shut"] if shut else 1)
        if danger:
            ends.append((h, "taken out by rescuers"))
        elif urgent and h < HOURS:
            now = self.state(g, h)
            if now[1] > len(urgent):
                g["steps"].append((h, now[1], now[2], now[3], "ambulance took the sick"))
                g["steps"] = [(a, max(1, n - len(urgent), len(set(w) - set(urgent))), x, [v for v in w if v not in urgent], why) if a >= h
                              else (a, n, x, w, why) for a, n, x, w, why in sorted(g["steps"], key=lambda x: x[0])]
            else:
                ends.append((h, "taken by ambulance"))
        if situation == "walking_in_snow":
            ends.append((at + rng.uniform(*ASSUMED["walk_h"]), "reached a village"))
        for h, state, _ in self.legs[leg_of(g["place"])]:
            if h > at and state in ("slow", "open"):
                now = self.state(g, h)[2]
                if now in VEHICLE and now != "out_of_fuel":          # no fuel, no driving off
                    ends.append((h + rng.uniform(0.3, 2.5), "road reopened, drove on"))
                break
        ours, stuck = g["ours"], situation in VEHICLE and self.kind(g["place"]) in ("road", "pass", "tunnel")
        if (ours or not (danger or urgent or stuck)) and (self.hit("need_cancelled", g["id"], ours)
                                                          or self.hit("group_already_left", g["id"], ours)):
            ends.append((at + rng.uniform(3, 8), "found help on their own"))
        if ends and min(ends)[0] < HOURS:
            g["to"], g["left"] = min(ends)
            g["steps"] = [x for x in g["steps"] if x[0] < g["to"]]

    def state(self, g, h):
        return [x for x in g["steps"] if x[0] <= h][-1]

    def needs(self, g):
        """True needs over time: [(hour, item, quantity)]. The engine never sees this."""
        items, out, had = self.t["item"], [], {}
        share = self.rng("needs", g["id"]).uniform(*ASSUMED["blankets_missing"])
        for at, size, situation, weak, _ in g["steps"]:
            wants = self.t["situation"][situation]["needs"] + (g["extra"] if at == g["from"] else []) \
                + [n for v in weak for n in self.t["vulnerability"][v]["needs"]]
            for item in dict.fromkeys(wants):
                if g["stays"] and item in ("heated_shelter", "transport_4x4"):
                    continue
                per = items[item]["per_person"]
                if item in FOR_ONE:
                    want = per
                elif item in ("diesel", "petrol"):
                    want = ASSUMED["litres_per_vehicle"] * math.ceil(size / ASSUMED["people_per_vehicle"])
                elif item == "blankets":
                    heated = "heated" in self.t["situation"][situation]["exposure"].replace("unheated", "")
                    coldest = min(self.celsius(g["place"], x) for x in range(int(at), HOURS))
                    want = math.ceil(size * share * (1 if heated or coldest > -10 else ASSUMED["blankets_below_minus_10"]))
                elif item == "water":
                    want = math.ceil(size * per / 2)                # per_person is a day's worth; this is a night
                else:
                    want = size * per
                if want > had.get(item, 0):
                    out.append((at, item, want - had.get(item, 0)))
                    had[item] = want
        h = g["from"] + ASSUMED["meal_gap_h"]
        while "meals" in had and h < g["to"]:                       # hungry again later, but not in the night
            if self.asleep(h):
                h += 0.5
            else:
                out.append((h, "meals", self.state(g, h)[1]))
                h += ASSUMED["meal_gap_h"]
        return sorted(out)

    # ------------------------------------------------------------ what the engine sees
    def _see(self, h, kind, shown, key):
        if 0 <= h < HOURS:
            self.feed.append((h, kind, shown, key))

    def _say(self, g, h, why, voice, phone, size=None):
        _, real, situation, weak, _ = self.state(g, h)
        truth = {"scene": g["scene"], "people": g["people"], "place": g["place"], "size": size or real,
                 "situation": situation, "vulnerable": weak, "emergency": is_emergency(self.t, situation, weak),
                 "needs": [n for n in named_needs(self.t, situation, weak, g["extra"] if h - g["from"] < 5 else [])
                           if not (g["stays"] and n == "heated_shelter")]}
        vague = g["ours"] and "place_is_vague" in self.todo
        for n in range(50 if vague else 1):            # reword until the place is really missing
            texts, said = self.writer.write(truth, self.rng("text", g["id"], why, h, n), self.level, voice)
            if said["place"] is None:
                self.todo.discard("place_is_vague")
                break
        seen = self.arrives(g["place"], h)
        key = {"group": g["id"], "why": why, "written": round(h, 2), "true_size": real, "says": said,
               "go_to_112": said["emergency"]}
        if situation == "stuck_in_tunnel":
            key["112_also_fine"] = True                 # they mention smoke, so sending it to 112 is not a mistake
        self._see(seen, "message", {"from": phone, "texts": texts}, key)
        return seen, texts, key

    def _messages(self):
        for g in (g for g in self.groups if not g["silent"]):
            rng, ours = self.rng("talk", g["id"]), g["ours"]
            voice, phone = self.writer.pick_voice(g["people"], rng).name, self.public("phone", rng)
            h = g["speaks"] if g["speaks"] < g["to"] else (g["from"] + g["to"]) / 2
            if h >= HOURS:
                continue
            dies = h + rng.uniform(0.2, 4) if self.hit("phone_dies", g["id"], ours) else HOURS
            real, size = self.state(g, h)[1], None
            if (real > 2 or ours) and not (ours and "count_too_low" in self.todo) and self.hit("count_inflated", g["id"], ours):
                size = math.ceil(real * rng.uniform(1.2, 1.8))
            elif real > 1 and self.hit("count_too_low", g["id"], ours):
                size = max(1, int(real * rng.uniform(0.5, 0.85)))
            seen, texts, key = self._say(g, h, "first report", voice, phone, size)
            if self.hit("event_arrives_twice", g["id"], ours):
                self._see(seen + 0.02, "message", {"from": phone, "texts": texts}, key | {"why": "same message again"})
            if self.hit("duplicate_report", g["id"], ours):
                again = min(h + rng.uniform(0.2, 2), (h + g["to"]) / 2)
                near = self.state(g, again)[1]
                self._say(g, again, "someone else reports the same group", self.writer.pick_voice(g["people"], rng).name,
                          self.public("phone", rng), max(1, near + (rng.choice((-1, 0, 0, 1, 2)) if near > 2 else 0)))
            for at, *_, why in g["steps"][1:]:
                later = at + rng.uniform(0.1, 1)
                if at > h and later < min(dies, g["to"]) and rng.random() < ASSUMED["update_sent"]:
                    self._say(g, later, why, voice, phone)
            if not g["left"]:
                continue
            rescued = "taken" in g["left"]
            silent = ours and "group_already_left" in self.forced or rng.random() < 0.4 or g["to"] >= dies
            if silent and not rescued:
                self.happened.add("group_already_left")
            elif not rescued:
                self._see(self.arrives(g["place"], g["to"]), "message",
                          {"from": phone, "texts": [rng.choice(CLOSING.get(voice, CLOSING["hg"]))]},
                          {"group": g["id"], "why": "no longer needs help", "go_to_112": False})
            if self.hit("old_message_returns", g["id"], ours):
                self._see(min(g["to"] + rng.uniform(0.5, 4), HOURS - 0.05), "message", {"from": self.public("phone", rng), "texts": texts},
                          key | {"why": "old message forwarded after they left"})
        if self.hit("old_message_returns", "earlier storm", True):
            self._old_news()
        if self.hit("false_report", "incident", True):
            rng = self.rng("false")
            texts, said = self.writer.write(facts(self.t, self.scene, rng), rng, self.level)
            self._see(rng.uniform(1, 8), "message", {"from": self.public("phone", rng), "texts": texts},
                      {"group": None, "why": "false report", "says": said, "go_to_112": said["emergency"]})

    def _old_news(self):
        rng = self.rng("old")
        texts, said = self.writer.write(facts(self.t, self.scene, rng), rng, self.level)
        self._see(rng.uniform(1, 6), "message", {"from": self.public("phone", rng), "texts": texts},
                  {"group": None, "why": "message from an earlier storm", "says": said, "go_to_112": said["emergency"]})

    # ------------------------------------------------------------ offers
    def _offers(self):
        rng, t, wanted = self.rng("offers"), self.t, set()
        for g in self.groups:
            wanted |= {item for _, item, _ in self.needs(g)}
        people = sum(g["steps"][0][1] for g in self.groups if not g["parent"])
        low, typical, high = ASSUMED["givers_base"]
        local = min(16, people / ASSUMED["people_per_giver"]) if not self.size else \
            ASSUMED["givers_most"] * (1 - math.exp(-people / ASSUMED["givers_level_off"]))
        high_up = self.size and self.kind(self.place) == "pass"         # nobody lives there: less local help, more army
        count = round(rng.triangular(low, high, typical) + local * (0.5 if high_up else 1))
        named = list(self.s.get("givers", []))
        heard = min((h for h, kind, *_ in self.feed if kind == "message"), default=1)
        near = [p for p in KM if abs(KM[p] - KM[self.place]) < 30 and self.kind(p) != "wild"]
        kinds = [k for k in t["giver"] if k != "fodder_seller" or "fodder" in wanted]
        if high_up:
            self._giver("army_camp", near, heard, wanted, False, None,
                        {"item": "heated_shelter", "quantity": round(people * ASSUMED["agency_share"])})
        for x in self.s.get("offers", []):             # what the story itself says is on offer
            self._giver(x["giver"], near, heard, wanted, True, {x["item"]}, x)
            if x["giver"] in named:
                named.remove(x["giver"])
        for i in range(max(count - len(self.offers), len(named))):
            kind = named[i] if i < len(named) else rng.choices(kinds, [t["giver"][k]["weight"] for k in kinds])[0]
            self._giver(kind, near, heard, wanted, i < len(named))
        for trouble in sorted(self.todo):              # nobody yet whom this trouble could strike: add someone
            can = {"goods_freeze": FOOD, "shelter_loses_heat": {"heated_shelter"}, "offer_unsuitable": GOODS}.get(
                trouble, GOODS if trouble in CARRIED or self.t["trouble"][trouble]["hits"] == "offer" else set())
            for kind in [*self.s.get("givers", []), "household", "local_ngo", "driver_4x4"] if can else []:
                able = set(t["giver"][kind]["gives"]) & can if trouble != "asks_for_money" else \
                    set(t["giver"][kind]["gives"]) if kind in SELLS else set()
                if trouble in self.todo and able:
                    self._giver(kind, near, heard, wanted, True, able)

    def _giver(self, kind, near, heard, wanted, named, only=None, exact=None):
        rng, t = self.rng("giver", len(self.offers), kind), self.t
        fits = [p for p in near if self.kind(p) in t["giver"][kind]["on"]]
        if not fits:
            return
        place = rng.choices(fits, [1 / (3 + abs(KM[p] - KM[self.place])) for p in fits])[0]
        name = f"{rng.choice(t['invented']['first'])} {t['invented']['last'].get(kind, kind.replace('_', ' ').title())}"
        name = OFFICIAL.get(kind, name)
        if exact:
            self._offer(kind, name, place, exact["item"], heard, True, exact)
            return
        items = [x for x in t["giver"][kind]["gives"] if (x in only if only else x != "water")]
        for _ in range(1 if only else 1 + (rng.random() < 0.5) + (rng.random() < 0.2)):
            if items:
                item = rng.choices(items, [(8 if x in wanted else 1) * (2 if t["item"][x]["engine"] else 1) for x in items])[0]
                items.remove(item)
                self._offer(kind, name, place, item, heard, named)
        if not only and "water" in t["giver"][kind]["gives"] and rng.random() < ASSUMED["also_water"]:
            self._offer(kind, name, place, "water", heard, named)

    def _offer(self, kind, name, place, item, heard, ours, exact=None):
        t, id = self.t, f"S{len(self.offers) + 1}"
        rng, giver = self.rng("offer", id), t["giver"][kind]
        u = rng.uniform(0.02, 0.98)
        h = max(heard + 0.2, heard + ASSUMED["offer_peak_h"] + ASSUMED["offer_spread_h"] * math.log(u / (1 - u)))
        if not ours and self.asleep(h) and rng.random() < ASSUMED["shop_asleep" if kind in SHOPS else "others_asleep"]:
            h += (6 - self.hour(h)) % 24 + rng.uniform(0.3, 3)
        if h >= HOURS:
            return
        says = exact["quantity"] if exact else skewed(*giver["gives"][item], rng)
        if item == "heated_shelter":                                # until 10 in the morning
            until = h + (10 - self.hour(h)) % 24
            until += 24 if until - h < 3 else 0
        else:
            cooked = t["item"][item]["hours"]
            until = h + rng.uniform(*ASSUMED["meal_window_h" if cooked else "stock_window_h"])
        if ours and "offer_expires" in self.todo:
            until = h + rng.uniform(0.7, 1.5)
            self.todo.discard("offer_expires")
        if until < HOURS:
            self.happened.add("offer_expires")
        real = says
        if says > 1 and self.hit("offer_smaller", id, ours):
            real = max(1, int(says * rng.uniform(0.5, 0.9)))
        real = exact.get("real", real) if exact else real
        shown = {"offer": self.public("offer", self.rng("public id", id)), "by": name, "kind": kind,
                 "item": item, "quantity": says, "unit": t["item"][item]["unit"], "place": place,
                 "until": self.clock(until), "until_hour": round(until, 2), "confirmed": not self.hit("offer_not_confirmed", id, ours)}
        if self.hit("offer_has_condition", id, ours):
            shown["condition"] = rng.choice(CONDITIONS[t["item"][item]["kind"]])
        if kind in SELLS and self.hit("asks_for_money", id, ours):
            shown["condition"] = "asks to be paid"
        offer = {"id": id, "kind": kind, "place": place, "item": item, "says": says, "real": real, "from": h,
                 "until": until, "cancelled": None, "copies": [shown["offer"]], "fate": {}}
        self.offers.append(offer)
        self._see(h, "offer", shown, {"offer": id, "why": "new offer"})
        for n in range((exact or {}).get("listed", 1 + self.hit("offered_twice", id, ours)) - 1):
            copy = shown | {"offer": self.public("offer", self.rng("copy", id, n)),
                            "by": rng.choice([f"{name.rsplit(' ', 1)[0]} wale", "posted by a neighbour", "posted by the hall"])}
            if not exact:
                copy["quantity"] = max(1, says + rng.choice((-2, 0, 0, 3)))
            offer["copies"].append(copy["offer"])
            self.happened.add("offered_twice")
            self._see(h + rng.uniform(0.2, 2), "offer", copy, {"offer": id, "why": "same stock listed again"})

        # the giver backs out. The rate is the giver's own, so giver_changes_mind's rate is not applied as well
        fails = giver["fails"][1] * self.scale.get("giver_changes_mind", 1)
        cold = item == "heated_shelter" and self.hit("shelter_loses_heat", id, ours)
        changes = ours and "giver_changes_mind" in self.todo
        if cold or changes or self.rng("fails", id).random() < fails:
            if changes and not cold:
                self.todo.discard("giver_changes_mind")
            offer["cancelled"] = at = rng.uniform(h + 0.2, max(h + 0.4, min(until, h + 8, HOURS)))
            self.happened.add("shelter_loses_heat" if cold else "giver_changes_mind")
            if changes or cold or rng.random() < ASSUMED["tells_when_cancelling"]:
                self._see(at, "offer_cancelled", {"offer": shown["offer"], "reason": "heating failed" if cold else "not given"},
                          {"offer": id, "why": "giver backed out"})
            else:
                offer["fate"]["backed_out_silently_at"] = self.clock(at)
        elif says > 2 and self.hit("gave_it_elsewhere", id, ours):
            at, left = rng.uniform(h + 0.2, min(until, h + 2.2, HOURS)), int(real * rng.uniform(0.2, 0.7))
            offer["cut"] = (at, left)
            self._see(at, "offer_changed", {"offer": shown["offer"], "quantity": left}, {"offer": id, "why": "gave some elsewhere"})

        # what would go wrong if the engine used it
        goods = t["item"][item]["kind"] != "place"
        for trouble, value in (("late_delivery", round(rng.uniform(0.5, 3), 1)), ("short_delivery", round(rng.uniform(0.5, 0.9), 2)),
                               ("no_one_to_carry", True), ("wrong_drop_point", True), ("helper_gets_stuck", True)):
            if goods and self.hit(trouble, id, ours):
                offer["fate"][trouble] = value
        if item in FOOD and (self.celsius(place, h) < -3 or ours and "goods_freeze" in self.todo) and self.hit("goods_freeze", id, ours):
            offer["fate"]["goods_freeze"] = True
        if item in GOODS and self.hit("offer_unsuitable", id, ours):
            offer["fate"]["offer_unsuitable"] = True

    # ------------------------------------------------------------ finish
    def _finish(self):
        feed, self.feed = sorted(self.feed, key=lambda x: (x[0], x[1])), []
        for n, (h, kind, shown, key) in enumerate(feed, 1):
            self.feed.append({"id": f"e{n:03d}", "hour": round(h, 2), "at": self.clock(h), "type": kind, **shown})
            self.key[f"e{n:03d}"] = key
        temps = [x[0] for x in self.temps[site_of(self.place)]]
        if min(temps) <= temps[0] - 4:
            self.happened.add("temperature_drops")
        if any(k["says"]["place"] is None for k in self.key.values() if k.get("says")):
            self.happened.add("place_is_vague")
        self.missed = self.forced - self.happened

    def supply(self):
        """{item: (usable supply, true need)} for the four items the engine matches."""
        out = {}
        for item in (k for k, v in self.t["item"].items() if v["engine"]):
            need = sum(n for g in self.groups for _, i, n in self.needs(g) if i == item)
            if need:
                out[item] = (sum(o.get("cut", (0, o["real"]))[1] for o in self.offers
                                 if o["item"] == item and not o["cancelled"]), need)
        return out

    def show(self):
        s, site = self.s, self.temps[site_of(self.place)]
        print(f"\n{'=' * 100}\n{self.scene} (seed {self.seed}): {s['story']}\n  tests: {s['tests']}")
        print(f"  {self.place}, {s['incident']}, starts {self.clock(0)}. Weather of {self.date}, every 2 h: "
              f"{' '.join(f'{x[0]:.0f}' for x in site[::2])} C, snow {sum(x[1] for x in site):.0f} cm")
        if self.outages:
            print("  signal lost:", "; ".join(f"{a} {self.clock(b)}-{self.clock(c)}" for a, b, c in self.outages))
        lines = [(h, "REAL", f"road {LEGS[i][0]}-{LEGS[i][1]}: {x} ({why})")
                 for i, states in enumerate(self.legs) for h, x, why in states if x != "open" or h]
        for g in self.groups:
            for n, (h, size, situation, weak, why) in enumerate(g["steps"]):
                lines.append((h, "REAL", f"{g['id']} {size} {g['people']} at {g['place']}: {situation}"
                              + (f" + {', '.join(weak)}" if weak else "") + f" ({why})"
                              + (" WON'T MOVE" if g["stays"] and not n else "") + (" NEVER WRITES" if g["silent"] and not n else "")))
            if g["left"]:
                lines.append((g["to"], "REAL", f"{g['id']} gone: {g['left']}"))
        for e in self.feed:
            key, kind = self.key[e["id"]], e["type"]
            if kind == "message":
                text = f"\"{' / '.join(e['texts'])}\"  [{key['group'] or 'NOBODY'}: {key['why']}{', 112' if key['go_to_112'] else ''}]"
            elif kind == "offer":
                o = next(o for o in self.offers if o["id"] == key["offer"])
                text = f"{o['id']} {e['by']} ({e['place']}): {e['quantity']} {e['item']} until {e['until']}" \
                    + (f", {e['condition']}" if "condition" in e else "") + ("" if e["confirmed"] else ", unconfirmed") \
                    + (f"  [really {o['real']}]" if o["real"] != o["says"] else "") + (f"  [if used: {o['fate']}]" if o["fate"] else "") \
                    + (f"  [{key['why']}]" if key["why"] != "new offer" else "")
            elif kind == "road":
                text = f"road {e['road']} is {e['says']}" + ("" if key["true"] == e["says"] else "  [WRONG]")
            else:
                text = f"{kind} {key['offer']}: {e.get('reason', e.get('quantity'))}"
            lines.append((e["hour"], "seen", text))
        for h, side, text in sorted(lines, key=lambda x: x[0]):
            print(f"  {self.clock(h)} {side} {text}")
        print("  supply/need:", ", ".join(f"{k} {a}/{b}" for k, (a, b) in self.supply().items()) or "nothing the engine matches",
              "| scene troubles NOT shown:", ", ".join(f"{x} (not simulated)" if x in NOT_SIMULATED else x
                                                     for x in sorted(self.missed)) or "none")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    taxonomy = load()
    Incident(taxonomy, Writer(taxonomy), sys.argv[1], int((sys.argv[2:] or [0])[0]), size=(sys.argv[3:] or [None])[0]).show()
