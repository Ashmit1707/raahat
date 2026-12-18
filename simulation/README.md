# Raahat test-data simulator

Creates winter emergencies on the Kangan–Zojila road to test the allocation engine. Seeded rules only, no AI. The same scene and seed always give the same incident.

**What we can claim:** a stress test shaped by real events and published research. **Not** a prediction of how often things happen or how well Raahat would do in a real disaster.

## Run it

```
python timeline.py three_buses_one_minute 3          one incident, at its story's size
python timeline.py pass_blizzard_families 5 typical  the same kind of scene as a 300-person stranding
python sample.py 30 7                                30 varied incidents to read
python consequences.py hotels_full 0                 what happens when a simple engine makes the decisions
python testset.py practice                           score the simple engine on the fixed test set
```

Checks: `check_taxonomy.py`, `languages.py`, `test_messages.py`, `test_timeline.py 4`, `test_timeline.py 2 sizes`, `test_consequences.py`, `testset.py check`.

## How it works

| Part | File | What it does |
|---|---|---|
| Building blocks | `taxonomy*.toml`, `places.toml` | 203 kinds of incident, group, situation, need, giver and trouble |
| Stories | `scenes*.toml` | 134 scenes, 47 linked to real events |
| Messages | `messages.py`, `lang/`, `messy.toml` | Writes messy messages in 12 languages |
| The night | `timeline.py` | 16 hours of groups, needs, offers, roads and replayed real weather. Never reacts to the engine |
| The decisions | `consequences.py` | Plays out what the engine decides, and scores it. See `../research/consequences.md` |
| The fixed test set | `testset.py`, `testset.json` | 161 frozen incidents, so every engine version faces the same ones |

The engine sees only the `feed`. The true situation and the answer key are for scoring.

## The fixed test set

| Set | Incidents | Use |
|---|---|---|
| demo | 5 | Show people |
| practice | 100 | Build and tune. Covers all 20 kinds of incident |
| final | 50 | Run once, at the end. Its 40 story-sized incidents use scenes that practice does not have at that size; its 10 larger strandings reuse road scenes with other seeds. **Never tune on it** |
| extreme | 6 | Find where an engine breaks |

Each incident has a fingerprint. If a change to the simulator alters any of them, scoring stops, because old and new scores could no longer be compared. The fingerprint does not cover the rules in `consequences.py`: after changing those, score every engine again.

## Sizes

`size=None` keeps the story's own size. Road strandings can also be run at a realistic size, one group per vehicle:

| Size | People | Groups | Never write | Messages | Offers | Support |
|---|---|---|---|---|---|---|
| small | 76 | 20 | 26% | 30 | 21 | two press reports |
| typical | 314 | 104 | 49% | 103 | 53 | people: median of 17 real events |
| large | 1,014 | 347 | 60% | 270 | 100 | people: largest Zojila event reported |
| extreme | 2,624 | 906 | 65% | 630 | 118 | stress test, never reported on this road |

Medians over 24 road scenes. The share that never writes, and the message and offer counts, are judgement: no study measures them.

## Where the numbers come from

| Topic | Document | Evidence files |
|---|---|---|
| Does each entry really happen? | `../research/sources.md` (generated) | `news_evidence_people.csv`, `news_evidence_events.csv` |
| Amounts and timings | `../research/parameters.md` | `parameters.csv` |
| Size of strandings | `../research/scale.md` | `scale.csv`, `winter_events.csv` |
| Snow correction | `../research/weather_correction.md` | `weather_corrected/` |
| After a decision | `../research/consequences.md` | |
| Published methods | `../research/simulation_literature.md` | |

The "now" values in `scale.md` and `parameters.md` describe the simulator before these changes.

**A source beside an entry shows that it happens, not how often.** 143 of 203 entries have a winter report, a paper or a dataset behind them. 9 more have only a similar event. 51 are our own judgement.

### What the evidence changed

| Change | Why |
|---|---|
| Snow at Kangan 114 → 422 cm and Gund 209 → 472 cm over five winters | The weather model counted snow as rain near freezing. Corrected with a published rule, not fitted to our sites |
| Snow scenes need at least 3 cm in the replayed hours | Some used to replay with none |
| Real stranding sizes, with some groups that never write | Groups were too few and too large |
| A heated vehicle lasts fuel left ÷ fuel burned per hour | The burn rate is measured. Fuel left is a guess |
| Two blankets each when it falls to −10 °C | ICRC/IFRC blanket specification |
| Cooked food counts as safe for 4 hours | Food-safety rules. Changes no result yet |
| Full shared taxi 15, herding groups up to 30 | Vehicle seating; two press reports |
| Volunteers also cook; water is listed beside a giver's main offer | Press. How often water is listed is a guess |
| New: snow cleared but road not opened; money run out | Press, the first on Gagangir–Sonamarg itself |

### Looked at and not changed

- **Closure lengths.** Most press reports give days, but the search looked for long closures, so they cannot show how common those are.
- **Army shelters.** One held 2,500 people, in a 3,000-person stranding. On the pass the army now houses 37% of the crowd instead.
- **Wrong drop-off point.** The only report was denied by an official.

## Still guesses

- How often almost everything happens: all rates and weights in the taxonomy, except offer failures, which borrow from food-rescue data.
- Time to the first message, share that never writes, share that refuses to move.
- Fuel left, gap between meals, share of people without a blanket, when carried water freezes.
- Free rooms, what a dhaba can cook, how many people offer help.
- Late, short and lost deliveries, and lent goods that never come back.
- How many approvals a coordinator can make in an hour.

Run with `scale={"trouble_name": 1.5}` or `0.5` to see whether a conclusion depends on a guess. If it does, do not claim it.

## Known limits

- **Languages are unchecked.** No native speaker has read them. Kashmiri is the weakest. Leave the low-confidence languages out of any accuracy figure, and have the emergency phrases checked first.
- **Snow at Sonamarg and Zojila** is still too low in big storms, often a quarter to a half of what was reported. The fresh test of the snow rule covered three storms and was inconclusive.
- **Heated shelter** is counted as a need only in situations that ask for it. People in cold vehicles count under time in the cold instead.
- **Village positions** between Kangan and Sonamarg are partly estimated.
