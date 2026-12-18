# What happens when the engine acts

Code: `simulation/consequences.py`. Checks: `simulation/test_consequences.py`. Written 18 December 2026.

`timeline.py` decides what the world is: who needs what, what is on offer, when roads shut. It never reacts. This second part takes an engine's decisions and works out what arrives, what is wasted and who is still cold. The incident itself is only read, so two engines can be compared on exactly the same night. There is no AI in it. The same decisions always give the same result.

## How to use it

```python
world = World(incident)                          # approvals_per_hour=float("inf") switches the coordinator queue off
feed = world.feed_until(3.5)                     # all that is public at hour 3.5, including results of earlier decisions
world.send(3.5, "offer-1234", "e007", 10)        # ask for 10 of that offer to go to whoever wrote message e007
world.cancel(5, receipt)                         # call it off. Goods already on the road turn round
world.pass_to_112(3.5, "e009")                   # hand an emergency over at once, without the coordinator
world.score()                                    # ends the run and compares with the hidden truth
```

- The clock only moves forward. An engine cannot read hour 10 and then act at hour 3.
- `send` returns a receipt saying only what was asked. The outcome appears in the feed later: `approved`, `late`, `delivered`, `sheltered`, `shelter_full`, `failed` (with a reason) or `returned`.
- If the signal is down where the goods arrive, the news of it waits too.
- A failed trip to a false report and one to a group that has left look the same from outside: "nobody was there".
- Names starting with `_` are hidden truth. Python does not stop an engine from reading them, so check engine code for that.
- `python consequences.py hotels_full 0` plays one scene with the simple engine.

## What happens to one decision

1. It joins the coordinator's queue, first in, first out.
2. When approved, the giver is asked. The offer may be over, withdrawn or never agreed to. If there is less than promised, only what is there is loaded.
3. Goods travel to the group. For a shelter, the group travels to the shelter.
4. On arrival the group may have left, changed or been rescued. Goods count as useful only up to what the group still needs at that moment.

Two listings of the same stock draw on one stock, so it cannot be handed out twice.

## Rules and evidence

"Guess" means we found no source. All our own numbers are in `ASSUMED` at the top of the file. Rates marked "taxonomy" are read from the taxonomy at run time, and most of those are guesses as well.

| Rule | Value | Evidence |
|---|---|---|
| Offer fails, shrinks, is late, short, unsuitable or frozen | Drawn in `timeline.py` | See `simulation_literature.md`, section 4. Food rescue: 8.4% missed, 16.4% unclaimed. Not disaster data |
| Nobody to carry it, late, wrong place, vehicle stuck | Drawn afresh every 3 hours, by the clock and not by attempts, so a later try can work but bad luck cannot be used up on a tiny load | Guess |
| Trouble with the goods themselves (frozen, unfit, less than promised) | Stays with the offer | Follows from `timeline.py` |
| Coordinator is busy | Taxonomy `coordinator_busy`, or the scene says so | Guess |
| Approvals per hour | 30 normally, 6 when busy | Guess. That a coordinator approves every plan is our own design (`14-distribution-v1.md`) |
| Finding a carrier and loading | 0.3 h | Guess |
| Finding a group whose message named no place, or that is off the road | 0.5 h more | Guess |
| Driving time | Minutes in `places.toml` × snow multiplier, drawn once per road | Minutes: OSRM routing estimate. Multiplier: guess |
| Closed by an avalanche, landslide or shut tunnel | Only crossing that one spot is impossible. At the spot itself, each group and giver is on one side or the other | That queues form on both sides: scene `queue_on_both_sides`. Where it is cut and who is on which side: guess |
| Closed by snow | Short walks only: up to 5 km at 2 km/h | Speed: villagers carried a patient about 8 km in 4 h, Sissu, January 2020 (`news_evidence_events.csv`). 5 km: guess |
| Blizzard or avalanche warning | Nobody sets out | Guess |
| Cancelling | Works until arrival. Goods take as long to come back as they had been gone. The coordinator's time is not given back | Guess |
| A helper's vehicle that gets stuck does so halfway, and the goods are lost | 50% of the trip | Guess |
| Goods turned back by a closed road return to the giver | After the same time again | Guess |
| Only 4x4s and chains on a partly cleared road | Army, police, road crew and 4x4 drivers pass | The rule: press on Gagangir–Sonamarg, Feb 2023 (`simulation_literature.md`, section 6). Who has chains: guess |
| Other givers who have chains | 30% | Guess |
| One-way traffic | 1 h wait | One-way reopening: press on Zojila, 2024. The wait: guess |
| Past a jam or crash, helpers go on foot | Up to 5 km, at 3 km/h | Guess |
| A listing marked unconfirmed turns out false | 50% | Guess |
| Shelter places taken by people who come on their own | Usually 0–60%, typically 20% | Guess |
| The same, in scenes about shelters filling up | 60–100%, typically 80% | Hotels on this road did fill up in December 2024 (`winter_events.md`, E10). The share: guess |
| They come in parties of 4 over 6 hours | | 4: median people per vehicle in `winter_events.md`. 6 hours: guess |
| Groups stay together | The whole group must fit | Sphere Handbook 2018: "Wherever possible, keep families together". No allocation paper we checked models it (`distribution_literature.md`, section 6) |
| Groups that accept being split | Families and school groups 10%, adults 50%, mixed strangers 80%, any other kind 50% | Guess |
| Some groups will not move | `stays` in `timeline.py`, or they are warm already | That people refuse an assigned shelter: Bayram et al. 2015 (about distance). Our rates: guess |
| Coal or gas fumes in a shelter | Taxonomy `unsafe_heat`, 1–8 h after it opens. In the scene about this, always in the largest shelter | The danger is real: 19 deaths in 6 incidents in J&K, Dec 2024 to Jan 2025 (`regional_emerging.md`, item 4). Rate and timing: guess |
| Lent blankets that never come back | Taxonomy `items_not_returned`. Its high value in scenes about this | Guess |
| When the rest can be used again | 2 h after the group leaves | Guess |

The simple engine has two numbers of its own: 4 people if the message gives no number (guess), and per person 1 meal, 1 blanket, 1 heated place and 1.5 litres of water (as in `timeline.py`).

## The four troubles `timeline.py` could not show

- **Shelter fills up.** People arrive on their own at hours fixed by the seed. A group that finds too little room stays in the cold, and the feed shows how many places were free.
- **Coordinator busy.** Thirty decisions at once, at 6 an hour, take 5 hours to take effect. By then food has spoiled and groups have left.
- **Items not returned.** Each lent blanket is either taken along or comes back for reuse.
- **Unsafe heat.** The shelter and the hour are fixed by the seed. If anyone is inside, a new message arrives that belongs with 112, and the shelter closes. The engine only affects who was in it.

## The score

Needs are split so that an engine is not blamed for what nobody could do: `need = met + missed + impossible + for_112 + never_asked`.

- **met**: arrived while it was needed.
- **missed**: some offer could have met it in time.
- **impossible**: no offer could, even with perfect knowledge. This is a low estimate, because the calculation ignores that one giver may reach only some of the groups, and that shelters take whole groups.
- **for_112**: the group's only messages were emergencies, which the engine must not allocate to.
- **never_asked**: the group never wrote to us, so no engine could know.

Emergencies are scored apart: how many there were, how many were never passed to 112, how long they waited, and false alarms. One group is one case, however many messages it sends. False reports of an emergency count as cases, because nobody can tell them apart at the time.

The other measures are person-hours in the cold (with the same figure if nothing had been sent), emergencies put through normal allocation, goods wasted, groups left out, groups nobody could reach, families split, and people sheltered in a room with fumes. They are kept apart on purpose. Huang et al. 2012 is our source for showing efficiency and fairness separately.

"In the cold" means outdoors, in an unheated vehicle or in an unheated room, without a heated place or enough blankets or sleeping bags. Enough means what `timeline.py` says they lack: one each, or two on the coldest nights. Then one blanket each counts as half the help.

## The simple engine

`first_come` serves the oldest message first, from the first listed offer. It ignores roads, warmth, conditions and duplicates. It exists to exercise the code and as a floor to beat. `understood()` stands in for our message reader and passes on only what the text says.

On the 100 practice incidents (`python testset.py practice`), where every incident counts the same:

| Item | Met, of what some offer could have met | Met, of all need |
|---|---|---|
| Blankets | 41% | 15% |
| Meals | 38% | 5% |
| Water | 35% | 12% |
| Heated places | 43% | 17% |

It avoids 12% of the time in the cold. It passes on all 95 emergencies only because `understood()` reads every message perfectly. A real message reader will miss some.

## Checks

The test plays three engines in every incident: the simple one, one that grabs every listing in full every hour, and the same one behind a slow coordinator. The second one also gets fumes in every shelter, because they are otherwise too rare to test. It works out stock and road rules again from the incident itself. It checks:

- nothing is taken beyond the real stock, through copies either;
- nothing travels over a closed road or faster than possible;
- no hidden id appears in a receipt or a public result;
- the same decisions give the same result;
- one extra decision leaves other stock and other groups unchanged;
- the incident is unchanged afterwards.

The extra-decision check runs without the coordinator queue. With the queue on, an extra decision rightly delays everything behind it.

We also broke 23 rules on purpose, one at a time, in a copy of the code. The first round showed two checks were too weak (decisions made in the past, and the hour of the fumes). Both were strengthened, and all 23 are now caught.

After the rules on closed roads, cancelling and 112 were added, we broke 7 more on purpose. All were caught.

## Limits

- **Needs do not react.** A group in a heated shelter still counts as needing blankets, and a group left without food is not worse off later.
- **Goods sent to nobody are lost**, blankets included.
- **Delays apply to goods**, not to people moving to a shelter. Finding a vehicle for them is part of the 0.3 h.
- **Only three conditions on offers matter so far**: families only, only in daylight, and (through the roads) only if the road is open. Payment, "women and children first", "you must collect it" and the rest are shown but have no effect.
- **Passing a message to 112 changes nothing that happens.** When rescuers come is fixed in the incident. It only counts in the score, together with the hours waited and any false alarms.
- **Distance does not put groups off** a shelter, though Bayram et al. 2015 say it does.
- None of this has been compared with a real relief operation. Use it to compare engines, not to predict results.
