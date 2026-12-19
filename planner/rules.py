"""Every number and list the engine uses. Planning assumptions, not medical facts. Change them here only.
Where they come from: ../14-distribution-v1.md section 5, unless a comment says otherwise."""

# exposure of each situation the message reader can report
EXPOSURE = {
    "walking_in_snow": "outdoors", "outside_vehicle": "outdoors", "in_tent": "outdoors", "turned_away": "outdoors",
    "sliding_vehicle": "outdoors", "under_avalanche": "outdoors", "under_roof": "outdoors", "home_destroyed": "outdoors",
    "cold_vehicle": "vehicle_no_heat", "out_of_fuel": "vehicle_no_heat", "snowed_in_vehicle": "vehicle_no_heat",
    "smoke_in_tunnel": "vehicle_no_heat", "asking_for_other": "vehicle_no_heat", "out_of_money": "vehicle_no_heat",
    "warm_vehicle": "vehicle_heated", "stuck_in_tunnel": "vehicle_heated",
    "cold_room": "unheated_room", "crowded_hall": "unheated_room", "power_cut_home": "unheated_room", "tin_shed": "unheated_room",
    "frozen_pipes": "heated_indoor", "home_cut_off": "heated_indoor", "warm_room": "heated_indoor", "warm_home": "heated_indoor",
    "fumes_in_room": "heated_indoor",
}
UNKNOWN_EXPOSURE = "vehicle_no_heat"            # not said: assume cold, so silence never lowers a group

# ---- emergencies: straight to 112, never ranked
WHOLE_GROUP = {"under_avalanche", "under_roof", "sliding_vehicle", "snowed_in_vehicle", "smoke_in_tunnel", "fumes_in_room"}
ONE_PERSON = {"needs_oxygen", "in_labour", "severe_cold", "injured", "unconscious", "breathless", "frostbite", "member_missing"}
ASKS_FOR = {"rescue", "ambulance", "oxygen"}
ALSO_TELL_112 = {"stuck_in_tunnel"}             # smoke is mentioned: the coordinator should look, but it is not a clear emergency

# ---- needs. The engine hands out these four
ITEMS = {"blankets": {"each": 1, "warmth": True}, "heated_shelter": {"each": 1, "warmth": True},
         "water": {"each": 1.5, "warmth": False},       # 3 litres a day (NDMA standard used in Ladakh), half for a night
         "meals": {"each": 1, "warmth": False}}
ASSUMED_NEEDS = {"outdoors": ["heated_shelter", "blankets"], "vehicle_no_heat": ["blankets"], "unheated_room": ["blankets"]}
VULNERABLE = {"newborn", "infant", "child", "elderly", "pregnant", "wheelchair", "cannot_walk_far", "diabetic", "heart_patient",
              "fever", "altitude_sick", "dialysis", "child_alone", "wet_clothes"}
PEOPLE_PER_KIND = 2                     # "children are with us": count 2. Guess
SIZE_IF_NOT_SAID = 4                    # median people per vehicle in real strandings (winter_events.md)
CHECK_COUNT_ABOVE = 25                  # a coordinator confirms bigger claims

# ---- hours until harm is likely: (above 0 C, 0 to -5, below -5)
WARMTH_HOURS = {"outdoors": (8, 4, 2), "vehicle_no_heat": (16, 8, 4), "unheated_room": (48, 24, 12), "heated_indoor": (96, 72, 72),
                "vehicle_heated": (24, 16, 12)}     # guess: about 9 h of fuel (parameters.md), then an unheated vehicle
FOOD_HOURS = {"outdoors": 24, "vehicle_no_heat": 24, "vehicle_heated": 24, "unheated_room": 36, "heated_indoor": 48}   # water too
VULNERABLE_DIVISOR = 2

# ---- is this the same group, or the same stock?
SAME_WITHIN_H = 3                       # reports of one group come close together. Guess
MAYBE_AT_MOST = 3                       # more look-alikes than this: say nothing, nobody could check them all
COMMON_GIVER_WORDS = {"hotel", "guest", "house", "the", "new", "shri", "village", "local"}   # never enough to say two givers are one
ROAD_WORDS = {"open", "slow", "one_way", "chains_only", "blocked", "closed"}
FORWARD_MIN_LETTERS = 30                # identical texts shorter than this happen by chance

# ---- the road: one line, Kangan to Zojila. Kilometres from Kangan. Coordinates: OpenStreetMap contributors (ODbL)
KM = {"kangan": 0, "cherwan": 4.9, "mamar": 9.6, "hariganiwan": 12.3, "kangan_gund_road": 15, "gund": 21.4, "gund_gagangir_road": 27,
      "kullan": 27.7, "gagangir": 32.5, "sonamarg_tunnel": 36.7, "hung": 41, "sonamarg": 45, "sonamarg_meadow": 46, "nilgrar": 49.5,
      "baltal": 61, "zojila": 68.5}
AT = {"kangan": (34.2636, 74.9034), "cherwan": (34.2433, 74.9455), "mamar": (34.2334, 74.9865), "hariganiwan": (34.2232, 75.0099),
      "gund": (34.2581, 75.0888), "kullan": (34.2691, 75.1492), "gagangir": (34.2883, 75.1945), "sonamarg_tunnel": (34.3004, 75.229),
      "sonamarg": (34.3024, 75.2966), "nilgrar": (34.2909, 75.3296), "baltal": (34.2566, 75.4171), "zojila": (34.2791, 75.4706)}
STRETCHES = [("kangan", "gund"), ("gund", "gagangir"), ("gagangir", "sonamarg"), ("sonamarg", "zojila")]
NORMAL_MINUTES = [28, 14, 15, 29]       # clear road, coarse (OSRM). location.py replaces them with Amazon Location's
SNOW = [(1.5, 4), (1.5, 5), (1.5, 5), (2, 8)]   # how many times longer when slow: (low, high). Guess
OPEN = (0.9, 1.5)                       # and when reported open. Guess
HANDLING_H = (0.2, 1)                   # find a carrier and load, or get a group ready. Guess
ONE_WAY_WAIT_H = (0, 1.5)               # guess
ON_FOOT = {"blocked": 3, "closed": 2}   # km/h past a jam, through snow. 2: press, Sissu 2020
ON_FOOT_MAX_KM = 5                      # guess
HAS_CHAINS = {"driver_4x4", "army_camp", "police_sdrf", "road_agency"}
NEWS_IS_OLD_H = 3
DAYLIGHT = (7, 17.5)                    # o'clock

# ---- learning from tonight's trips
GUESS_COUNTS_AS = 2                     # our guess weighs as much as two real trips
TRIPS_COUNT_FOR_H = 3
SLOWEST = 12                            # a longer stop says something about that driver, not about the road
PING_STEP_KM, PING_OFF_ROAD_KM = 1, 3
DRIVER_RANGE = (0.8, 1.5)               # "one hour" means 48 to 90 minutes. Guess
TRIPS_DIFFER = (0.6, 1.6)               # the next driver may take this much less or more than the middle trip. Guess
TOO_FAST = 0.6                          # faster than this share of the normal time: a late tap or a wrong position, not a trip

# ---- sharing when there is not enough (agreed with the team, 19 December 2026)
SHARE = {"outdoors": 4, "vehicle_no_heat": 2, "unheated_room": 1, "vehicle_heated": 1, "heated_indoor": 1}     # per person
OVERDUE_SHARE = 4                       # whoever has waited past the likely time of harm counts as most urgent
SHELTER_COMING = 0.5                    # they still get blankets, as shelter can fall through, but a smaller share
COLD_PLACES = {"outdoors", "vehicle_no_heat", "unheated_room"}
SECOND_BLANKET_BELOW = -10              # two blankets each (ICRC/IFRC), only from what is left over
MEAL_LASTS_H = 6                        # guess
MEAL_HOURS = (6, 22)                    # nobody is woken for a second meal
TINY, TINY_KM = 0.25, 10                # a load for under a quarter of the people is not worth more than 10 km on its own
MAY_SPLIT_FROM = 13                     # more than one family: they may be asked to use two shelters. Guess
ON_DESK = 5                             # suggestions in front of the coordinator at once

# ---- re-planning
LET_DOWN_H, LET_DOWN_FOR_H = 2, 3       # a group that lost a promise counts as 2 h more urgent, for 3 h
TRY_AGAIN_H = 1.5                       # wait this long before using the same giver or road again
ROAD_AGAIN_H = 1.5                      # nobody else is sent through the same piece of road for this long after a trip turned back
# what can come back from a trip. The app should offer these same words
OFFER_IS_BAD = {"the owner never agreed to this", "the giver no longer has it", "nothing left", "not fit to use", "arrived frozen",
                "spoiled on the way", "the shelter had closed"}
PAIR_IS_BAD = {"the host takes families only", "only 4x4s and chains are let through"}
STAY_PUT = {"they do not want to leave", "already under cover"}
ROAD_IS_BAD = {"the road is closed", "the road closed on the way"}
GOODS_ARE_LOST = {"nobody was there", "left at the wrong place", "arrived frozen", "spoiled on the way", "not fit to use",
                  "the vehicle got stuck"}
