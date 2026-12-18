# Raahat distribution engine, v2

Decides who gets which help when a snowstorm strands many groups between Kangan and Zojila. It reads messy messages, sends life threats to 112, ranks everyone else, matches partial offers to groups, and plans again whenever something changes.

**An LLM only reads text. Plain Python rules decide. A person approves.** The same input always gives the same plan. A plan takes about 20 ms.

The first design is in `docs/distribution-engine-v1.md`. Where the two differ, this file is right.

## What it can do

| | |
|---|---|
| Read a message | Any Indian language or script, mixed or misspelt → people, place, situation, vulnerable people, needs. If the LLM fails, the message goes to a person at once |
| Life threats | Sent to 112 immediately, never ranked against blankets |
| Rank | Outdoors → unheated vehicle → unheated room → warm, then vulnerable people and hours waited. Every rank has a written reason |
| Items | Blankets, meals, water, places in a heated shelter. One more item is one more line in `rules.py` (shelter has its own rules) |
| Partial offers | Several givers can serve one group, and one giver several groups |
| Roads | Open, slow, chains only, one way, blocked, closed, for each stretch. Times are ranges, narrowed by drivers' own reports |
| Changes | Cancelled or reduced offers, closed roads, failed trips, full shelters, groups that grow, move or leave: the plan is repaired and other promises stay |
| Shortages | Says what is missing, for whom, and since when |
| Safety check | `check.py` judges every plan again with its own rules and takes out whatever breaks one |

## Files

| Step | File |
|---|---|
| Read the message | `reader.py`, `llm.py` (providers and keys) |
| 1 Keep the records | `records.py` |
| 2 Life threats | `emergency.py` |
| 3 Priority | `priority.py` |
| 4 Can it get there? | `reach.py`, `location.py` (Amazon Location) |
| 5 Matching | `solve.py` |
| 6 Safety check | `check.py` |
| 7 Trips and promises | `ledger.py` |
| Every number and list | `rules.py`: planning assumptions, not medical facts |
| Optional optimisers | `improve.py` (ours), `optimise.py` (Google OR-Tools) |
| Simulated drivers | `drivers.py` |

## Run it

Python 3.11 or newer. The engine itself needs no packages.

```
python test_engine.py      and test_plan, test_reach, test_reader, test_drivers
python test_optimise.py    needs requirements-optimiser.txt
python bench_plan.py practice                          scores of the whole engine
python bench_plan.py checks                            how often the safety check had to step in
python bench_plan.py story three_buses_one_minute 3    one night, as the coordinator sees it
```

Never run the `final` set while changing anything. It is for one run at the end.

## How to call it

```python
records, ledger = Records(), Ledger()
facts = Reader().read(event["texts"])           # only for messages
records.apply(event, facts)                     # messages, offers, road news
ledger.tidy(records, hour)
roads = Roads(records.roads)
plan = checked(solve(records, ledger, roads, hour, coldest), records, ledger, roads, hour)
describe(plan, records, ledger)                 # the same in words
ledger.ask(Trip(...)); ledger.apply(event)      # once a person has approved, and as the trip goes on
```

`coldest(place)` gives the lowest temperature expected in the next hours. `solve` changes nothing. Applying the same event twice changes nothing, so the app may safely send again.

## LLM providers

| `RAAHAT_PROVIDER` | Key | Default model | $ per million tokens, in / out |
|---|---|---|---|
| `bedrock` (default) | `AWS_BEARER_TOKEN_BEDROCK` | `zai.glm-4.7-flash` | 0.07 / 0.41 |
| `openrouter` | `OPENROUTER_API_KEY` | `z-ai/glm-4.7-flash` | at most 0.07 / 0.41 |
| `gemini` | `GEMINI_API_KEY` | `gemini-2.5-flash-lite` | 0.10 / 0.40 |
| `anthropic` | `ANTHROPIC_API_KEY`, or `ant auth login` | `claude-haiku-5-5` | 0.10 / 0.50 |

- Nothing is paid for unless `RAAHAT_LLM=on`. `RAAHAT_MAX_USD` is the limit (default 2).
- `RAAHAT_MODEL` picks another model. If it is not in `llm.py`, also set `RAAHAT_PRICE="in,out"`.
- Keys live only in the environment. Never put one in a file here.
- Bedrock is the default because messages then stay inside AWS. On OpenRouter we ask only for companies that do not keep data. On Gemini's free tier Google may use the messages.
- Only Bedrock has been called for real. The others were tested against a local stand-in server, not with a real key.

Emergencies caught out of 24 (57 made-up messages): GLM 4.7 Flash 24, Gemma 3 12B 22, gpt-oss-20b 22, Gemma 3 27B 20. GLM costs about $0.08 per 1,000 messages. It also raised 9 false alarms and made up some vulnerable people. The instructions were tightened after that and have **not been tested again**.

## Scores

100 practice nights in our simulator. Each number is the share of what was possible for a planner that knew everything.

| | Blankets | Meals | Water | Shelter | Wasted units |
|---|---|---|---|---|---|
| First come, first served | 0.41 | 0.38 | 0.35 | 0.43 | 5,668 |
| This engine | 0.57 | 0.40 | 0.50 | 0.56 | 3,434 |

No emergency the engine was told about was missed (0 of 95). Two groups were split in shelters: one wrote "I am alone" but was two people, the other was a party of 69 that found 65 places.

**What we may claim:** a stress test shaped by real events and published research. It does not predict how well Raahat would do in a real disaster. `bench.py` gives the engine a perfect reading of each message and a perfect forecast, so real use will be worse.

## Decisions

**People**
- **Share when there is not enough.** Vulnerable people in the cold come first. The rest is shared per person 4 : 2 : 1 (outdoors : unheated vehicle : unheated room). Only people who are warm wait.
- **Families go to a shelter together or not at all.** Groups of 13 or more may be asked to split.
- **Size not said:** 12 shelter places are held, because a guess of 4 would leave some outside. This cost 10 of 785 sheltered people on the practice set. If no shelter has 12, someone must ask first.
- **Not said means assume cold**, and the record asks.
- **Asking for an ambulance is enough for 112**, even without a reason. The simulator counts 8 of these as false alarms. We keep them.
- **One patient does not take the whole group out of the queue.** 112 gets the message and the others still get blankets.
- **Only a person closes a request.** The LLM can say "they may have left", never "done".
- **Reports that look alike are never joined automatically.** A "sure match" rule joined 6 rightly and swallowed 4 real groups. A person is asked.

**Roads**
- **A closed stretch counts as closed until news says otherwise.** We do not send volunteers down a road reported closed. Up to 5 km in total may be walked.
- **After a trip turns back, nobody new is sent the same way for 1.5 hours.** Trips already promised stay: calling them off left more people with nothing.
- **A time never decides who comes first**, because times in snow are unreliable.

**Plans**
- **A trip that has left is not touched**, unless the group is gone or its shelter has shut or is full.
- **A promise is moved only for someone in the worst cold who has nothing**, only before it leaves, and never from someone worse off.
- **A giver who has less than promised:** the least urgent promises are called off.
- **Goods of a trip called off on the road count again only when they are back.**
- **Simple matching is the default.** Our optimiser and Google's gave people about the same over a whole night, and left about as many groups with nothing.

## What the app must do

1. **Never close a request because the LLM says they left.** Show the message in `group.says_left` and two buttons, after a call to the group. Send `{"type": "left_confirmed", "id", "hour", "group", "message": <says_left>, "yes": true/false}`.
2. A person approves or rejects every suggestion. If it says call first, nobody sets out before the call.
3. Anything marked for 112 goes to a person at once, without waiting for matching.
4. If the reader returns `offline`, pass that to `Records.apply` and show `group.unread` to a person **at once**: it may be a life threat. Also show `group.unclear`, `records.rejected` and `ledger.rejected`.
5. `plan.ask` lists groups a driver could not find. They get nothing until a person reaches them and sends `{"type": "found", "id", "hour", "group"}`.
6. Drivers: "Left" with "how long will it take?", "Arrived", and location sharing during the trip.
7. Failed trips: send one of the reasons listed in `rules.py`. The engine learns from them.
8. Send the hour something was **written**, not only when it arrived.
9. Handle one incident's events one at a time.

## Changes since v1

Built and tested all seven steps, then had the engine attacked by separate testers: 24 bugs found and fixed, each with a test. The worst were: an unreadable reply passing as "no danger", promises kept after a giver cut the stock, a group back out in the cold still counted as sheltered, and groups vanishing after "nobody was there". 2,500 random nights now end without a broken promise.

v1 expected an OR-Tools optimiser in a container image to improve on simple matching. We built it and one of our own: neither was clearly better, so v2 needs no container and no extra package.

## Not done yet

- Joining the app and AWS (below).
- The one final test.
- `saved/` keeps the spending record on one computer. On Lambda it must move to DynamoDB, or each copy counts alone.

## Joining the app on AWS

The `integration` branch already has API Gateway, Cognito, a Python Lambda, DynamoDB and CloudFront. The engine needs no AWS of its own: it can run inside that Lambda in place of `web/src/relief/engine.ts`. The app does not yet send what the engine needs:

| The app has | The engine also needs |
|---|---|
| Blankets, meals, shelter | Water |
| Three villages | The exact place on the road, or "not said" |
| Outdoors, unheated, heated | Vehicle or room, and who is vulnerable (not only how many) |
| Offers with a quantity | Until when, and any condition |
| Proposed, approved, delivered | Left, failed with a reason, cancelled |
| | Road news |
