# How big should a simulated stranding be?

Compiled 18 Dec 2026. Numbers with sources: `data/scale.csv`. Arithmetic: `data/scripts/scale_analysis.py`. Events called E01, E10 and so on are in `winter_events.md`.

**Labels.** *Evidence* = a page we opened. *Our data* = computed from `winter_events.csv`. *Derived* = arithmetic on those. *Judgement* = our choice; no source measures it.

## Recommended sizes

| Size | People | Groups | Silent groups | Groups that write | Messages | Givers | Offers listed | How often to draw it |
|---|---|---|---|---|---|---|---|---|
| Small | 60 | 20 | 30% | 14 | 28 | 11 | 18 | 50% |
| Typical | 300 | 95 | 50% | 48 | 95 | 29 | 49 | 30% |
| Large | 1,000 | 320 | 60% | 128 | 256 | 54 | 91 | 15% |
| Extreme (stress test) | 2,600 | 960 | 65% | 336 | 672 | 64 | 109 | 5% |

One group = one vehicle and the people in it. "Silent" = never writes to us directly. "Givers" are people or places; each lists about 1.7 offers, as in the present code. Suggested ranges to sweep: silent share 15 to 85%, messages per writing group 1.3 to 3, offers half to double.

**How sure each column is**

| Column | Basis |
|---|---|
| People | Typical and large are well supported. Small rests on two 20-vehicle events. Extreme is derived, not observed |
| Groups | Supported by matched counts of people and vehicles, but the range is wide: 300 people could be 75 to 250 groups |
| Silent groups | **Judgement.** No source measures it. The rise with size is also judgement |
| Messages | **Judgement**, checked against calls per vehicle in two storms |
| Givers and offers | **Judgement**, with the ceiling tied to one real night in Gund |
| How often | **Judgement.** News cannot show how common small events are |

### The arithmetic
- **Groups, 300 people.** Three events give people per vehicle: E23 300/75 = 4.0, E30 250/82 = 3.05, E01 1,000/377 = 2.65. So 300 people make 75, 98 or 113 vehicles; mean 96, used 95. These three were picked because each shows a different kind of queue (tourist cars, trucks, mostly light) with one clean count of each.
- **What that leaves out.** E27, also on Zojila, gives 1.2 people per vehicle, or about 254 groups. Both its counts are ranges, so we use it as the upper end. With it the mean would be 135. The median of all 11 matched events, 4.0, gives 75. Tourist jams in Sikkim reach 7.9, which would be 38.
- **Groups, 1,000 people.** The same ratios give 250, 328 or 377; mean 318, used 320.
- **Small.** 20 vehicles x about 3 = 60 people.
- **Extreme.** 962 light vehicles were let up from Sonamarg when the road reopened after six days, apparently in one day. At 2.7 people each that is about 2,600. This asks "what if all of them were caught?" It has not been reported on this road.
- **Messages** = groups x (1 - silent) x 2. The simulator now produces 1.8 messages per group that writes, including updates and repeats.
- **Givers** = 5 + 60 x (1 - e^(-people/600)). Five is the present base. The curve flattens near 65. Offers = givers x 1.7.

## What is wrong with the simulator now

Measured over every scene, 5 seeds each (middle half, with the median in bold). Taken about 19:45 on 18 Dec 2026, while the simulator was being edited; a re-run minutes later gave a median of 67 people and 15 offers. Re-run the script for current values.

| | Now |
|---|---|
| Groups | 3 to 12, **4** |
| People | 25 to 132, **68** |
| Messages | 5 to 23, **8** |
| Offers | 10 to 17, **13** |
| People per group (pooled) | **11.0** |
| Groups that never write | **0%** |

This counts only groups present from the start of their story. Counting groups that split off later gives the slightly higher figure of about 5 groups quoted elsewhere.

1. **Groups are too few and too large.** Real strandings hold about 3 to 4 people per vehicle. Adding people without changing the mix would give the wrong kind of crowd.
2. **Hard caps block larger sizes.** `_groups` stops at `min(20, ...)` and `_offers` at `min(25, ...)` givers. Some scenes already ask for up to 200 groups and never get them.
3. **Everyone speaks.** `_messages` writes a first report for every group. The silent share needs a new setting; no existing one does this.
4. **Single-household scenes are right as they are.** An oxygen or labour case should stay at one group. Apply the sizes only to road strandings.

## 1. How big real strandings are

Winter road strandings in our CSV, using the midpoint of a range:

| | n | Lower quarter | Median | Upper quarter | Range |
|---|---|---|---|---|---|
| People | 17 | 137 | 300 | 900 | 9 to 8,000 |
| Vehicles | 17 | 92.5 | 350 | 900 | 1 to 4,500 |

| Count | Under 100 | 100-499 | 500-1,499 | 1,500 or more |
|---|---|---|---|---|
| People (events) | 3 | 8 | 3 | 3 |
| Vehicles (events) | 5 | 7 | 1 | 4 |

- **Fit (log-normal, people):** centre 324, sigma 1.63. Percentiles 10/25/50/75/90 are 40, 108, 324, 971 and 2,608. With 17 events this is a rough description. Cap it on this road.
- **Do not pair 300 people with 350 vehicles.** Those medians come from different sets of events. The vehicle median is pulled up by NH-44 truck queues that nobody counted people in. Eleven events have both counts; their median is 4.0 people per vehicle.
- **Local ceiling.** The largest reported Zojila event is E01: over 1,000 people in 377 vehicles. Bigger ones in the list are near Manali, in Sikkim or on NH-44.

**Smaller events are real but under-reported.** News favours big ones, so the true median is almost certainly lower than 300. Evidence that small ones happen:
- About 20 vehicles were stranded [at Zojila in March 2026](https://kashmirlife.net/police-evacuate-20-vehicles-stranded-at-zojila-amid-snowfall-428582/).
- At least 20 were stuck [on the Bandipora-Gurez road in November 2024](https://www.tribuneindia.com/news/j-k/bro-rescues-20-vehicles-after-seasons-first-snowfall-in-kashmir).
- E13 was one vehicle with 9 people; E16 was two vehicles.

Neither 20-vehicle report counts people. Plausible classes: one vehicle (2 to 10 people), and a short queue (10 to 30 vehicles, 30 to 100 people). How often each happens is unknown.

## 2. Who is in the queue

| Event | Light | Heavy | Buses | People per vehicle |
|---|---|---|---|---|
| E01 Zojila 2026 | 341 (90%) | 36 (10%) | not split out | 2.65 |
| E30 Zojila 2018 | 8 (10%) | 70 trucks (85%) | 4 (5%) | 3.05 |
| E31 Mughal Road 2018 | 10 passenger (9%) | 105 trucks (91%) | not split out | 1.4 |
| [One reopening day](https://www.greaterkashmir.com/kashmir/srinagar-leh-highway-reopens-after-two-days), Sonamarg | about 30 (20%) | about 120 (80%) | not given | not given |
| E23 Atal Tunnel 2021 | not split | not split | some | 4.0 |

- **There are two kinds of queue, not one average.** Either mostly light vehicles or mostly trucks, depending on what traffic police let up that day. [After a six-day closure](https://www.greaterkashmir.com/gk-top-news/srinagar-leh-nh-reopens-after-6-days/) at least 962 light vehicles went up, some carrying goods. Pick one kind per incident.
- **E30 adds up with plain guesses:** 70 trucks x 2 + 4 buses x 20 + 8 cars x 4 = 252, against 250 reported. The occupancies are judgement.
- **E31** gives 0.8 crew per truck and 6 people per passenger vehicle in one count. About 60 drivers stayed with their trucks, so the crew figure may be low.
- **Not found:** any split between private cars and shared taxis, or how many families sit on one bus.

Suggested mixes (**judgement**, fitted to the table):

| Queue | Cars and private taxis | Light goods vehicles | Shared taxis | Buses | Trucks | People per vehicle | To match |
|---|---|---|---|---|---|---|---|
| People in each (assumed) | 3 | 1.5 | 7 | 20 | 2 | | |
| Mostly light | 55% | 28% | 6% | 1% | 10% | 2.9 | E01, 2.65 |
| Mostly trucks | 7% | 0% | 3% | 5% | 85% | 3.1 | E30, 3.05 |

**Watch the group sizes.** The taxonomy's typical sizes are larger (family 5, shared taxi 8, bus 35). With them the same mixes give 4.3 and 4.0 people per vehicle, so 300 people would make only about 70 to 75 groups. That is still inside the range, and fits a tourist jam such as E23. To reach 95 groups, use the smaller sizes above. Light goods vehicles need a new entry; the source for the 962 vehicles says some carried essential goods.

**Two counting choices change the group total.** A bus counts as one group here, though it may hold ten families. A truck convoy counts as one group per truck; if one driver speaks for eight trucks, there are fewer groups to serve.

## 3. Who asks for help

**We found no measurement of what share of stranded vehicles ask.** We looked for after-action reports, surveys and helpline counts. `simulation_literature.md` reaches the same point: it recommends a silent share but gives no rate. These are the nearest figures. None is from Kashmir, and calls are not callers.

| Evidence | Figure | What it tells us |
|---|---|---|
| Chicago, Lake Shore Drive, 2011 | [700 calls](https://abc7chicago.com/archive/8075642/) from stranded motorists, [about 900 cars](https://www.cbsnews.com/chicago/news/looking-back-at-the-blizzard-of-2011-one-year-later) | 0.78 calls per car. Some were from relatives at home, so fewer than 78% of cars called if each call was separate |
| Ontario, Highway 402, Feb 2026 | [about 400 calls, 150 abandoned vehicles](https://www.theweathernetwork.com/en/news/weather/severe/150-vehicles-abandoned-in-weekend-blizzard-that-saw-snowmobilers-and-farmers-helping) | 2.7 per vehicle. An upper bound: calls cover the whole weather event |
| Hurricane Harvey rescue website | [13% of all rescues](https://par.nsf.gov/servlets/purl/10481171) came through it | One new channel sees a small part of the need |
| Harvey, Twitter users who needed rescue | [49% of 402](https://par.nsf.gov/servlets/purl/10146545) asked on Twitter | Half of those who already had the app did not use it |
| The 195 who did ask on Twitter | 83% also called relatives or friends; about 40% called 911 | People try several routes, which creates repeats |
| Buffalo blizzard, Dec 2022 | [6,119 emergency calls, 1,158 about stranded motorists](https://wagner.nyu.edu/files/faculty/publications/NYU%20Buffalo%20Blizzard%20Report%20-%20June2023_0.pdf) | 19% of calls. No vehicle count to divide by |
| Virginia I-95, Jan 2022 | [over 20,000 calls in two days](https://www.fairfaxcounty.gov/boardofsupervisors/sites/boardofsupervisors/files/assets/meeting-materials/2022/oct18-legislative-winter-weather-event-i-95-incident-after-action-report.pdf), five times the week before | Surge size only. It is a statewide road line |

**Silent share.** The evidence allows roughly 22% silent (Chicago, every call a different car) to 87% (the Harvey website). We chose 30 to 65%. It rises with size because in a long queue people assume someone else has reported, and networks jam. That reasoning is ours.

**Check on messages.** The recommendation gives 1.4, 1.0, 0.8 and 0.7 messages per vehicle from small to extreme. The two storms gave 0.78 and 2.7.

**Repeats and reports by others**
- Buffalo removed 68 calls with the same date, time and place: 1.1%. That is a floor, because it misses the same emergency reported in other words. The report says many more were repeats, without a rate.
- A Harvey request covered 5.4 people on average (40,280 people, 7,453 requests after cleaning).
- **Passers-by report blockages, not quiet cars.** On a California freeway, mobile-phone callers caught [38% of lane-blocking incidents but 1% of other events](https://escholarship.org/uc/item/3mw0660h) such as shoulder breakdowns. It is a 1990s study, when few people had mobiles.
- Keep the present 20% duplicate rate and its 5 to 50% sweep. Nothing found here improves on it.

## 4. How the queue grows

| Event | Early | Final | Growth |
|---|---|---|---|
| E01 vehicles | [over 200](https://www.thehansindia.com/news/national/jk-rescue-operations-clear-150-stranded-vehicles-on-snowbound-zojila-pass-1151069) | [377](https://newsonair.gov.in/over-1000-commuters-rescued-from-snowbound-zojila-pass-along-srinagar-leh-highway-in-sub-zero-temperatures/) | 1.9 times |
| E01 people | more than 800 | more than 1,000 | 1.25 times |

- **People growth rests on one event**, and neither count has a clock time. Growth mixes new arrivals with better counting.
- **Queues grow until the entrance is shut.** On I-95 the report says the queue was still building at 03:00, and the road was not formally closed until 08:00 on the second day.
- **Japan, Kan-etsu expressway, 2020:** the jam began about 18:00. Reports give [1,100 vehicles the next day and up to 2,100 at most](https://www.ajc.com/news/snow-has-trapped-thousands-of-drivers-on-japan-expressway-this-week/5EC22OGGLVA5BIIOL3576L7XBA). The order of those two counts is unclear, so we do not use them as growth.
- **E14 vehicles** went from about 1,000 in early reports to 1,500, or 1.5 times. Its early "700" people were already moved, not stranded, so it says nothing about people.
- **City data we already hold gives shapes, not sizes.** Seattle's fire calls peaked at 1.3 to 1.4 times a normal day in storms. Austin's 311 requests fell to 15% of normal on the worst day of Storm Uri and peaked six days later. So a quiet feed can mean trouble. Neither counts stranded people.

**Suggested rule (judgement):** half the groups are stuck at the start. The rest arrive over the next 6 hours, or until the road is shut below them if that is sooner. The first official count should show about 55% of the final vehicles and 80% of the final people, matching E01.

## 5. How far local help stretches

**Best local figure (E10, Gund).** The mosque president said [about 150 people stayed in the mosque and more than 250 in homes](https://www.tribuneindia.com/news/j-k/visitors-offered-shelter-in-residences-mosque).
- 400 guests / 3,688 residents = 11 guests per 100 residents.
- 250 / 505 households = one guest for every two households.
- At 4 or 5 guests a home (assumed), that is 50 to 62 homes, or 10 to 12% of households. This sets the ceiling of about 60 extra givers.
- One person's round figures, and census numbers from 2011. "Homes" may include nearby villages.

**Upper bound (Gander, Canada, 2001).** A town of 10,347 [kept 3,767 stranded air passengers](https://knowledge.aidr.org.au/media/3681/ajem-18-02-12.pdf): 36 per 100 residents, in mild September weather, with hotels and several emergency centres. Within hours, passengers were refusing private homes because they wanted to stay together.

| Place | Residents | Places at the Gund rate | At the Gander rate |
|---|---|---|---|
| Gund | 3,688 | 400 | about 1,300 |
| Sonamarg | 1,051 | about 115 | about 370 |

- **Sonamarg hotels** could add about 180 to 275 places: 305 rooms, 30% empty, 2 to 3 people a room. Room counts for the town conflict (300 to 2,400), so this is weak.
- **Saturation.** Sonamarg can plausibly take 300 to 400 people. It copes with a typical event and fails in a large one, so people must be moved down to Gund or Kangan.

**Locals or agencies?** It depends on the place.
- *Villages:* locals gave the shelter in the Gund count above. Police, SDRF and the army [also gave food and medical help](https://www.greaterkashmir.com/article/assistance-rendered-to-stranded-tourists-by-locals-in-gund-wins-praise/360213).
- *High passes:* nobody lives there, so agencies lead. Army camps housed 40% of the crowd in E19 (360 of 900) and about 36% in E25 (570 of about 1,600).
- *Harvey:* of the 195 who asked on Twitter, 53% were rescued by relatives or friends, 40% by a volunteer and 28% by police or firefighters. People could pick several.
- *Kobe:* a Japanese government presentation says [over 70% of people rescued in Kobe, 1995](https://iisee.kenken.go.jp/symposium/pdf/Reference_5_201202_Hanshin.pdf), were rescued by their community. That was an earthquake in a city.

**For the simulator (judgement)**
- Replace "one more giver per 25 people" with the curve above. Today 300 people bring about 17 givers and 1,000 hit the cap of 25; the curve gives 29 and 54. At 400 people it gives 34, fewer than the 50 to 62 homes in Gund, because not every host posts.
- For events on the pass, halve the local offers and add one agency block of places for about 35 to 40% of the crowd.
- Offers are posts, not capacity. Many homes would take people in without posting anything.

## Limits
- Nothing found gives request rates, message counts or offer counts for any stranding in Kashmir.
- The call evidence is from North America and concerns phone lines, not a messaging service.
- All press figures are rounded, and "over 1,000" is treated as 1,000.
- News pages were read through a tool that returns short quotes. Army-camp and other event counts come from our earlier notes and were not re-checked here.
- Sizes above 1,000 are for testing the engine's limits, not for claims about what happens on this road.
