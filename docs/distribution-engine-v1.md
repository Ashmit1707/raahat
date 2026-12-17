# Raahat Distribution System v1 (spec)

Owner: distribution. Status: **v1 draft, Dec 18 2026**. It supersedes the exploratory notes in `13-distribution-design.md`. Reference numbers [n] point to §15 below.

---

## 0. One-paragraph summary
The distribution system turns a constantly changing pool of **standardised offers** (supplies, capacity, vehicles) and **confirmed needs** (groups with facts) into an **approved, explainable allocation plan**. It **re-plans automatically** when anything changes and keeps a **shortage report** that drives new offers and escalation.
- An **LLM extracts facts only**.
- **Deterministic code** computes priority and allocations.
- A **coordinator approves** every plan.
- It is built to stay correct under churn: decomposed solves, an always-available greedy fallback, an independent validator, frozen in-flight allocations, and an event-sourced ledger.

---

## 1. Scope

| In v1 | Not in v1 (future) |
|---|---|
| Item classes: **meals**, **blankets**, **shelter places**, **ambulance/4×4 missions** (stretch) | Clothing sizes, fuel, substitutions (rations↔meals) |
| Hubs (coordinator-approved handoff points), with drop-off by contributors or pickup by recipients at the hub | Vehicle routing for volunteer drivers |
| Greedy solver + validator + re-planning + shortages | CP-SAT optimiser (v1.1, Saturday if time allows) |
| One incident, up to ~80 groups, ~150 offers | Multi-incident, cross-district |

---

## 2. Pipeline

```
 messy text/voice ──► [A] INTAKE (LLM facts + validation + confirmation)
                                  │ standard objects
                                  ▼
                    [B] LEDGER (DynamoDB, event-sourced)
                                  │ events
                                  ▼
                    [C] RE-PLAN TRIGGER (batch ~10 s per incident)
                                  ▼
   snapshot ──► [D] PRIORITY ──► [E] SOLVER ──► [F] VALIDATOR ──► [G] DIFF + REASONS
                                   (supplies / shelter / dispatch)         │
                                                                           ▼
                    [H] COORDINATOR APPROVAL ──► [I] COMMIT (transactions) ──► dashboards / alerts
                                                                           │
                                                   [J] SHORTAGE REPORT ◄───┘
```

The engine is a **pure function**: `plan = solve(snapshot, policy, now)`. It holds no hidden state, so it is reproducible and replayable.

---

## 3. Data model (standard objects)

```text
Hub         {hub_id, name, lat, lon, open_hours}
Group       {group_id, hub_id, size, infants, children, elderly, pregnant, disabled, sick,
             exposure: outdoors | vehicle_no_heat | unheated_room | heated_indoor,
             reported_at, confidence: unverified | confirmed | verified, duplicate_of?}
NeedLine    {need_id, group_id, subgroup: vulnerable | others, item, qty, qty_source: stated | sphere_default,
             last_received_at?, status: open | cancelled}
OfferLine   {offer_id, contributor_id, item, qty, hub_id | lat/lon, available_from, expires_at,
             attributes{diet,...}, status: open | cancelled | expired}
Unit        {unit_id, type: ambulance | 4x4, capabilities[stretcher,4x4], state, location, free_at}
Mission     {mission_id, group_id, severity: critical | serious | transport, pickup, destination, needs[]}
Allocation  {alloc_id, offer_id, need_id, qty, hub_id, plan_version,
             status: proposed | approved | picked_up | delivered | cancelled | released,
             delivered_qty?, reasons[], locked_by_coordinator?}
Event       {event_id (idempotency key), incident_id, type, payload, ts}
```

**Ledger views** (derived, never stored inconsistently):
- per need: `requested`, `reserved` (approved + picked_up, not delivered), `delivered`, `unmet = requested − reserved − delivered`;
- per offer: `available`, `reserved`, `handed_over`, `remaining`.

**Item rules** (config, `item_rules.json`):

| item | class | unit | integer | perishable | Sphere default per person |
|---|---|---|---|---|---|
| meal | consumable | meal | yes | expires_at (cooked ≈5 h) | 3 meals/day (≈2,100 kcal) |
| blanket | durable | piece | yes | no | ≥1 (+1 in cold) |
| shelter | capacity | person-night | yes, group indivisible | per night | 4.5 m²/person (cold) |
| ambulance / 4x4 | mission | unit | — | — | — |

---

## 4. [A] Intake contract (LLM facts only)
- **Bedrock** (tool-use JSON schema, temperature 0, Guardrails). **Transcribe** for voice, **Translate** if needed.
- The output is facts, each with a **verbatim quote**: group size, composition, exposure, location text, items (+qty if stated), "without X since", medical flag, and a list of missing fields.
- **Validation in code:**
  - each quote must be a substring of the message;
  - enums are checked;
  - size cap: >25 needs coordinator verification;
  - inferred fields are flagged.
- **The person confirms the card.** Missing fields lead to follow-up questions or conservative defaults ("assume no blankets").
- Urgency words ("URGENT!!!") are **ignored**; only facts count.
- `medical_flag` / life-threat terms → **T0**: a 112/108 prompt plus a coordinator alert, and the item is **not ranked**.

---

## 5. [D] Priority (deterministic, explainable)

**5.1 Tier (strict order; solved tier by tier)**

| Tier | Rule |
|---|---|
| T0 | life threat → escalate, not allocated |
| T1 | warmth item (blanket/shelter) AND exposure ∈ {outdoors, vehicle_no_heat} AND temp ≤ 0 °C; OR any item for a vulnerable subgroup in those exposures |
| T2 | meals; warmth for an unheated room; T1 conditions above 0 °C |
| T3 | second units, heated-indoor groups, comfort items |

**5.2 Hours-to-harm (rank within a tier)**
```
hours_to_harm = base_hours[item][exposure][temp_band] / vuln_mult − hours_deprived
vuln_mult     = clamp(1 + 0.5·(vulnerable_share), 1, 2)   # per subgroup line; vulnerable lines = 2
temp_band     = from Open-Meteo hourly forecast at hub (min over next 6 h): >0, 0..−5, <−5
```
Base hours (planning assumptions, editable, **not medical facts**):

| exposure | warmth >0 °C | warmth 0..−5 | warmth <−5 | meals |
|---|---|---|---|---|
| outdoors | 8 | 4 | 2 | 24 |
| vehicle_no_heat | 16 | 8 | 4 | 24 |
| unheated_room | 48 | 24 | 12 | 36 |
| heated_indoor | 96 | 72 | 72 | 48 |

**5.3 Marginal value of the k-th unit per person** (fairness built in):
`value(k) = urgency × {1.0 for k=1, 0.3 for k=2, 0.1 for k≥3} × conf`, where
`urgency = 1 / max(hours_to_harm, 0.5)` and `conf ∈ {unverified 0.6, confirmed 0.85, verified 1.0}`.

**5.4 Stability:**
- hours_deprived advances in 30-minute steps;
- temperature uses bands;
- ties break by `reported_at`, then `group_id`.

**5.5 Large groups:** each need is split into `vulnerable` and `others` sub-lines, so one infant neither lifts 29 adults nor gets averaged away.

---

## 6. [E] Solver

**6.1 Decomposition.** Solve per **(hub × item)**, then a **cross-hub pass** that moves surplus to deficits where travel ≤ the offer's remaining life. Shelter and dispatch are separate solves.

**6.2 Pre-filter** (remove impossible pairs): item match, compatibility attributes, offer not expired, `travel(offer→hub) + handling ≤ expires_at`, road open (closure mask).

**6.3 Greedy, round-based (v1 primary, always available)**
```
for tier in [T1, T2, T3]:
  for hub, item:
    lines = open need lines in tier, sorted by (hours_to_harm asc, reported_at, id)
    round = 1
    while stock left and any line has unmet:
      for line in lines:                          # one round = up to 1 unit/person for this round
        give = min(per_person_target(round)·people(line) − already(line), unmet(line))
        source from offers ordered by: same hub > soonest expiry > largest remaining (fewer splits)
        record allocation + reasons
      round += 1
  cross-hub pass for leftover stock → remaining deficits (same ordering)
```

**6.4 Optimiser (v1.1): CP-SAT, warm-started from greedy, 2 s limit**
- Maximise `Σ value(k)·units` − `λ_h·handoffs` − `λ_c·changes_vs_approved_plan`.
- Constraints: stock, demand, compatibility/feasibility, integer quantities, frozen and locked allocations fixed, tier dominance (lexicographic: solve T1, fix it, then T2, …).
- It takes the better plan by objective. On timeout it uses the best solution found; on error it falls back to greedy and raises an alert.

**6.5 Shelter.** Groups sorted by priority each go to the nearest shelter with capacity ≥ size, within a **detour ≤ 1.5× the nearest shelter's distance** [20]. Groups are never split, and capacity = floor area ÷ 4.5 m². If nothing fits, the group goes to the shortage list.

**6.6 Dispatch (ambulance / 4×4)**
- Unit states: `available → assigned → en_route → on_scene → transporting → returning → available`.
- Assignment minimises **Σ severity_weight × completion_time** (critical 10, serious 3, transport 1) [25]. It is not nearest-first [22]. At demo scale it enumerates all options.
- Constraints: stretcher/4×4 capability, open roads.
- **Reserve:** if ≥2 units are free and the job isn't critical, one is held [24].
- There is no preemption en route. Critical jobs **always** also alert 112/108.

**6.7 Reasons.** Every allocation stores structured reasons: tier, hours_to_harm, factors, the chosen source and why, and what it replaced. Bedrock turns them into a one-line Hindi/English sentence; **the wording only**.

---

## 7. [F] Validator (independent of the solver; a plan is never shown unless it passes)
1. Σ allocated per offer ≤ remaining.
2. Σ allocated per need ≤ unmet (+ a 10 % buffer for consumables).
3. Frozen (picked_up/delivered) and coordinator-locked allocations are unchanged.
4. Every pair is compatible, unexpired and reachable.
5. Shelter: no group is split; capacity is respected.
6. Tier dominance: no T3 unit of an item at a hub while a T1 need for it there is unmet.
7. Fairness floor: no group at 0 coverage while a reachable group of the same tier has ≥2 units/person.
8. Dispatch: no unit is assigned twice; capabilities match.

If the optimiser's plan fails validation, use greedy. If greedy fails, show the last valid plan, raise an alert, and log the snapshot for replay.

---

## 8. [C]/[H]/[I] Re-planning

| Event | Ledger effect | Action |
|---|---|---|
| OfferCancelled / OfferExpired (EventBridge Scheduler) | unpicked reservations → released | re-plan (hub × item) |
| NeedCancelled | unpicked allocations → back to the offer | re-plan |
| NeedCancelled with goods en route | — | **redirect** suggestion to the next need at the same hub (one-tap confirm) |
| DeliveryConfirmed(qty < planned) | delivered = qty; rest released | re-plan |
| GroupUpdated (size, exposure, composition) | needs recalculated | re-plan |
| NewOffer / NewNeed | added | re-plan |
| TempBandChanged / RoadStatusChanged | priority / feasibility mask changes | re-plan; infeasible approved allocations → re-approve |
| UnitFreed / NewMission | — | dispatch |

**Mechanics:**
- Events (with idempotency keys) go to an **SQS FIFO queue** (group = incident), batched for 10 s. The re-plan **Lambda** snapshots the ledger at version v and re-solves only the **affected (hub × item)** problems.
- **Frozen:** picked_up/delivered. **Sticky:** approved allocations move only if the gain > the change penalty.
- **Promise protection:** a group that lost a promised allocation gets a 2-hour urgency boost (×1.5).
- Output: a **diff** (+ added / − removed / ~ changed) with reasons, and the plan version.
- **Step Functions** waits for coordinator approval (`waitForTaskToken`). Optional auto-approve for like-for-like swaps within the same hub.
- **Commit:** DynamoDB `TransactWriteItems` with the conditions `remaining ≥ qty` and `ledger_version = v`. On conflict, re-plan.
- **AppSync** pushes the update to the dashboard; **SNS** notifies affected contributors.
- **Coordinator overrides** become `locked` allocations or exclusions that the solver must respect. The reason is mandatory and logged.

---

## 9. [J] Shortages
- After each plan, per hub × item: `short_qty`, groups uncovered, the worst group (lowest hours_to_harm), and how long the shortage has lasted.
- **Coordinator panel** sorted by tier, then hours_to_harm.
- A **public "Needed now" list** per hub (item + qty only, no personal data) steers new offers [3][18].
- **Unneeded offers** are accepted but *parked*, with a suggestion: "blankets needed instead".
- **Escalation:** a T1 shortage > 60 min, or a group past its hours_to_harm while uncovered, triggers an **SNS** alert to configured NGO/official contacts, plus a **Bedrock**-drafted request that the coordinator sends.

---

## 10. AWS architecture (each service has a job)

| Concern | Service |
|---|---|
| Ledger, events, idempotency, transactions | **DynamoDB** (+ Streams, TTL) |
| Event bus / expiry timers | **EventBridge** / **EventBridge Scheduler** |
| Batching re-plans per incident | **SQS FIFO** |
| Priority + solver + validator + dispatch | **Lambda** (container image in **ECR**, Python + OR-Tools) |
| Approval workflow | **Step Functions** |
| Travel times, hubs, unit tracking | **Location Service** (route matrix, geofences, trackers) |
| Live dashboard | **AppSync** subscriptions |
| Alerts / escalation | **SNS**, **SES** |
| Intake + explanations | **Bedrock** (+ Guardrails), **Transcribe**, **Translate**, **Polly** |
| Temperature | Open-Meteo (external) via Lambda, cached in DynamoDB |
| Auth roles | **Cognito** |
| Proof of delivery, exports, analytics | **S3**, **Athena** |
| Observability | **CloudWatch** metrics/alarms, **X-Ray** |
| Load-testing the engine | **Step Functions Distributed Map** running the simulator |

---

## 11. Testing and evidence
- **Unit tests:** priority function, item rules, each validator rule.
- **Golden scenario:** the Sonamarg demo (§12) with its expected plan, checked into the repo.
- **Simulator** (`sim.py`):
  - generates random incidents (5–80 groups, sizes 1–40, mixed vulnerability, 20–150 offers, 3–5 hubs, temperatures);
  - fires random event streams (cancel, expire, partial delivery, new group, road close);
  - re-plans after each event and checks **all validator invariants**.
- **Metrics reported:** invariant violations, T1 coverage, people with ≥1 unit, churn per re-plan, solve time (p50/p99), greedy vs optimiser gap, fallback rate.
- **Priority sanity check:** 30 realistic messages ranked by 3 humans vs the engine (top-5 agreement / Kendall τ). Extraction run 5× per message to check consistency.

## 12. Demo scenario (golden test)
Dec 13 advisory: Sonamarg–Gumri closed, −6 °C.
- **G1:** 12 drivers, vehicle_no_heat, Sonamarg, 5 h.
- **G2:** family of 6 with an infant, unheated_room, Gund, 2 h.
- **G3:** 8 tourists, heated_indoor, Kangan, 1 h.
- **Offers:**
  - Dhaba-1 (Sonamarg): 20 meals, expiring 21:00.
  - Hotel-2 (Gund): 15 meals.
  - Hall (Gund): 12 blankets.
  - Shop-3 (Kangan): 10 blankets.
  - Hall (Gund): heated room for 8.
- **Expected plan:**
  - G1: 12 meals (Dhaba-1) and 10 blankets (Shop-3).
  - G2: 6 meals (Hotel-2), the heated room for the whole family, and 2 blankets (Hall).
  - G3: 8 meals.
  - Blankets for G3 are deferred (T3).
- **Twist:** Shop-3 cancels. G1 goes to unmet 10, the re-plan moves Hall's remaining 10 blankets to G1, G2 is untouched, and the diff shows the changes with reasons.

## 13. Build plan
| When | Deliverable |
|---|---|
| Fri night | `models.py`, `item_rules.json`, `priority.py`, `greedy.py`, `validator.py`, golden scenario passing locally |
| Sat AM | `replan.py` (freeze/sticky/diff), shortage report, `sim.py` + invariants passing |
| Sat PM | Lambda container + DynamoDB ledger + SQS/EventBridge + Step Functions approval wired; AppSync to the dashboard |
| Sat late | CP-SAT optimiser (v1.1) + greedy-vs-optimiser numbers; Location Service matrix |
| Sun | dispatch (if time), metrics slide, video shots of the cancel → re-plan moment |

## 14. Open questions
1. Whole-plan approval with per-line override? (Proposed: yes.)
2. Hub pickup by recipients allowed? (Proposed: yes; it changes only the feasibility edges.)
3. Are the base-hours table and weights acceptable as editable defaults? Can anyone (doctor/NGO) sanity-check them?
4. Who builds intake and the dashboard, and what is the API boundary? (Proposed: intake writes `Group`/`NeedLine`/`OfferLine`; the dashboard reads the ledger views and plan diffs through AppSync.)

---

## 15. Literature review: references (verified Dec 18 via OpenAlex / Crossref / Semantic Scholar; full per-paper summaries kept in the distribution owner's research notes)
**Problem nature and overview**
1. Holguín-Veras, Jaller, Van Wassenhove, Pérez, Wachtendorf (2012). On the unique features of post-disaster humanitarian logistics. *J. Operations Management* 30(7–8). doi:10.1016/j.jom.2012.08.003
4. Altay & Green (2006). OR/MS research in disaster operations management. *EJOR* 175(1). doi:10.1016/j.ejor.2005.05.016

**Objective: deprivation cost, equity**
2. Holguín-Veras, Pérez, Jaller, Van Wassenhove, Aros-Vera (2013). On the appropriate objective function for post-disaster humanitarian logistics models. *JOM* 31(5). doi:10.1016/j.jom.2013.06.002
13. Pérez & Holguín-Veras (2015 online; 2016 issue). Inventory-allocation distribution models for postdisaster humanitarian logistics with explicit consideration of deprivation costs. *Transportation Science* 50(4). doi:10.1287/trsc.2014.0565
10. Tzeng, Cheng, Huang (2007). Multi-objective optimal planning for designing relief delivery systems. *TR-E* 43(6). doi:10.1016/j.tre.2006.10.012
11. Huang, Smilowitz, Balcik (2012). Models for relief routing: Equity, efficiency and efficacy. *TR-E* 48(1). doi:10.1016/j.tre.2011.05.004
14. Gutjahr & Fischer (2018). Equity and deprivation costs in humanitarian logistics. *EJOR* 270(1). doi:10.1016/j.ejor.2018.03.019

**Multi-commodity allocation**
12. Haghani & Oh (1996). Formulation and solution of a multi-commodity, multi-modal network flow model for disaster relief operations. *TR-A* 30(3). doi:10.1016/0965-8564(95)00020-8
8. Özdamar, Ekinci, Küçükyazıcı (2004). Emergency logistics planning in natural disasters. *Annals of OR* 129. doi:10.1023/B:ANOR.0000030690.27939.39
9. Yi & Özdamar (2007). A dynamic logistics coordination model for evacuation and support in disaster response activities. *EJOR* 179(3). doi:10.1016/j.ejor.2005.03.077

**Last mile and distribution points**
5. Balcik & Beamon (2008). Facility location in humanitarian relief. *IJLRA* 11(2). doi:10.1080/13675560701561789
6. Balcik, Beamon, Smilowitz (2008). Last mile distribution in humanitarian relief. *J. Intelligent Transportation Systems* 12(2). doi:10.1080/15472450802023329

**Dynamic / rolling-horizon reallocation**
15. Lu, Ying, Chen (2016). Real-time relief distribution in the aftermath of disasters: A rolling horizon approach. *TR-E* 93. doi:10.1016/j.tre.2016.05.002
16. Sheu (2010). Dynamic relief-demand management for emergency logistics operations under large-scale disasters. *TR-E* 46(1). doi:10.1016/j.tre.2009.07.005
7. Sheu (2007). An emergency logistics distribution approach for quick response to urgent relief demand in disasters. *TR-E* 43(6). doi:10.1016/j.tre.2006.04.004

**Donations and material convergence**
3. Holguín-Veras et al. (2014). Material convergence: important and understudied disaster phenomenon. *Natural Hazards Review* 15(1). doi:10.1061/(ASCE)NH.1527-6996.0000113
17. Destro & Holguín-Veras (2011). Material convergence and its determinants: case of Hurricane Katrina. *TRR* 2234.
18. Islam et al. (2013). On-line donation registry with retailers. *IEEE GHTC*. doi:10.1109/GHTC.2013.6713679

**Shelter assignment**
19. Sherali, Carter, Hobeika (1991). A location-allocation model and algorithm for evacuation planning under hurricane/flood conditions. *TR-B* 25(6).
20. Bayram, Tansel, Yaman (2015). Compromising system and user interests in shelter location and evacuation planning. *TR-B* 72. doi:10.1016/j.trb.2014.11.010

**Ambulances and reusable units**
21. Brotcorne, Laporte, Semet (2003). Ambulance location and relocation models. *EJOR* 147(3). doi:10.1016/S0377-2217(02)00364-8
22. Bandara, Mayorga, Albert (McLay) (2012). Optimal dispatching strategies for emergency vehicles to increase patient survivability. *IJOR* 15(2). doi:10.1504/IJOR.2012.048867
23. Schmid (2012). Solving the dynamic ambulance relocation and dispatching problem using approximate dynamic programming. *EJOR* 219(3).
24. Andersson & Värbrand (2007). Decision support tools for ambulance dispatch and relocation. *JORS* 58(2).
25. Wex, Schryen, Feuerriegel, Neumann (2014). Emergency response in natural disaster management: Allocation and scheduling of rescue units. *EJOR* 235(3). doi:10.1016/j.ejor.2013.10.029
26. Dickerson, Sankararaman, Srinivasan, Xu (2018). Allocation problems in ride-sharing platforms: Online matching with offline reusable resources. *AAAI*.

**Standards**
[S] Sphere Association (2018). *The Sphere Handbook: Humanitarian Charter and Minimum Standards in Humanitarian Response*, 4th ed.

**Gap we can claim:** the verification found **no well-cited OR paper on peer-to-peer pooling of many small partial in-kind offers** against requests, and none modelling "keep families together" as a hard shelter constraint (only Sphere states it). Raahat sits in that gap: classical relief-allocation models (objective, equity, rolling horizon) applied to a crowd-sourced, partial-offer supply side.

*Caveat:* a few summaries rely on Semantic Scholar machine summaries or titles only (Özdamar 2004, Yi & Özdamar, Sherali, Brotcorne, Dickerson). Double-check any citation against its DOI before putting it on a slide.
