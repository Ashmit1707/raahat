# Simulator numbers: what the evidence supports

Compiled 2026-12-18 from papers, standards, manuals and official documents. News evidence is collected separately. One row per source is in `data/parameters.csv`.

**Result.** Of 43 parameters checked, 10 now have a sourced value: 2 transfer directly, 6 come from a similar setting and 2 are weak matches. The other 33 have no usable number and stay guesses. Five of the 10 are new fields that the simulator does not have yet.

**How to read this**
- **Direct**: same kind of place, or a product limit that applies anywhere. **Similar**: same question, different setting. **Weak**: only loosely related.
- "Search summary only" means the source itself was not opened. Check it before quoting it.
- "Our calculation" means the source does not state the figure.
- Sphere figures come from our earlier review in `distribution_literature.md`. The handbook was not reopened.

---

## 1. Vehicle heating

### How long a heated vehicle stays warm (`warm_vehicle.becomes.hours`, now 4 / 10 / 20 h)

Fuel burned while idling:

| Vehicle | Litres per hour | Source |
|---|---|---|
| Maruti car | 0.58 (9.6 cc/min) | [Indian Roads Congress SP:28-1995](https://law.resource.org/pub/in/bis/irc/irc.gov.in.sp.028.1995.pdf), Table 5 |
| Mahindra Jeep | 0.74 (12.3 cc/min) | same |
| Ambassador car | 0.78 (13.0 cc/min) | same |
| US passenger vehicles | 0.76–1.89 (0.2–0.5 gal/h) | [US DOE / Argonne](https://afdc.energy.gov/files/u/publication/which_is_greener.pdf) |
| Tata 10 T truck | 0.92 (15.3 cc/min) | SP:28, Table 5 |
| Ashok Leyland heavy truck | 2.12 (35.4 cc/min) | same |

Arithmetic: cc/min × 60 ÷ 1000 = litres per hour. US gallons × 3.785 = litres.

- **What this settles:** the burn rate, not the hours. Nobody has published how much fuel stranded vehicles have left.
- **What 10 hours implies (our calculation):** 10 × 0.74 to 10 × 1.89 = 7.4 to 18.9 litres left in a car.
- **Upper bounds with a full tank (our calculation):** a 65 L Tata Sumo Gold lasts 34 to 88 hours. A 225 L Tata LPT 1613 truck lasts 106 to 245 hours. Tank sizes are from sales listings.
- **Real test:** a 2022 Hyundai Sonata at about −9 °C used 0.3 gal/h (1.1 L/h), or 51.8 hours from a full tank ([Car and Driver](https://www.yahoo.com/news/long-ev-keep-cabin-warm-213000298.html), a magazine).
- **Recommendation:** keep 4 / 10 / 20 h for cars, labelled as a guess. Better still, draw the fuel left and divide by the burn rate. Trucks carry far more fuel, so one range for every vehicle is doubtful.
- **Transfer:** similar for the rates. The Indian figures are for 1990s vehicles. Neither table states the effect of heater load or deep cold.
- **Buses:** no usable figure. A [Kathmandu study](https://nepjol.info/index.php/JIE/article/view/27662/22854) reports 145–187 ml/h, but its formula says "per cylinder" and the result is about ten times below everything else. The Argonne bus figure (0.97 gal/h) was seen in a search summary only.

### Diesel needed per vehicle (`litres_per_vehicle`, now 5)
- **Evidence (our calculation):** 5 litres buys a car 5 ÷ 1.89 = 2.6 hours to 5 ÷ 0.58 = 8.6 hours of idling. A truck gets 5 ÷ 2.12 = 2.4 hours to 5 ÷ 0.92 = 5.4 hours.
- **Recommendation:** no new number. Choose how many hours a delivery should cover, then multiply by the burn rate. Keep 5 as a guess until then.
- **Transfer:** similar for the rates.

### How fast the cabin cools (new field)
- **Evidence:** one [student experiment](https://pages.uoregon.edu/hof/f00car/pages/result.html). A parked car lost 1.4 to 2.5 °C per hour with outside air at about −4 to −7 °C. It started at only 6 to 12 °C, so a heated cabin would lose heat faster at first.
- **Recommendation:** no number. It does suggest a cabin loses its remaining warmth within one night.
- **Transfer:** weak.

## 2. Carbon monoxide

### Engine running in deep snow (`snowed_in_vehicle`, now an emergency)
- **Evidence:** about 22 people died in snowbound cars at [Murree, Pakistan](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9676622/), in January 2022, at 2,300 m. The authors name severe cold and carbon monoxide and give no split.
- **Speed:** in a [test on one car](https://bmcemergmed.biomedcentral.com/articles/10.1186/1471-227X-4-4) carbon monoxide reached what the authors call lethal levels within about 2.5 minutes with windows shut, 5 minutes with windows open one inch and 7.5 minutes with them open six inches. The detector read zero only when the tailpipe was cleared down to the ground.
- **Cases:** [CDC 1996](https://www.cdc.gov/mmwr/preview/mmwrhtml/00039929.htm) lists 25 poisonings in idling cars with snow-blocked exhausts.
- **Recommendation:** keep it an emergency. The danger is minutes, not hours. Opening a window is not enough; the advice must be to clear the tailpipe to the ground or switch off.
- **Transfer:** direct for the emergency flag, similar for the minutes (one 1992 sedan, shovelled snow).

### Kangri, coal and bukhari in closed rooms (`unsafe_heat`, now 1 / 3 / 10%)
- **Evidence:** a January 2025 hospital advisory from SKIMS Soura said cases had risen "drastically" but gave no count ([Rising Kashmir](https://risingkashmir.com/winter-woes-docs-advise-precautions-as-carbon-monoxide-poisoning-cases-rise-in-valley/)). No Kashmir study with measured levels was found.
- **Recommendation:** keep the event, keep the rate as a guess.

### Blocked tunnels
- No measured data found.

## 3. Water, food, blankets and space

| Parameter | Now | Evidence | Recommended | Transfer |
|---|---|---|---|---|
| Drinking water per person per day | 3 L | 3 L in [Ladakh's adoption of the NDMA standards](https://ldma.ladakh.gov.in/docs/guidelines.pdf) and in NDMA's 2019 temporary shelter guideline | **Keep 3 L** | Similar |
| Blankets per person | 1 | Needs 0.8 units of insulation at −10 °C; a high-thermal blanket gives 0.4 ([ICRC/IFRC](https://www.icrc.org/en/download/file/33940/annex_1bis_-_specifications_blankets.pdf)) | **1 as the floor, 2 in unheated places** | Similar |
| Covered space per person | none | 3.5 m² (Ladakh, may be relaxed in mountains); 4.5–5.5 m² in cold climates (Sphere) | **3.5 m², may go lower for one night** | Similar |
| Cooked food, safe hours | 5 | Throw away after 4 hours between 5 and 60 °C ([FSANZ](https://www.foodstandards.gov.au/sites/default/files/publications/SiteAssets/Pages/safefoodaustralia3rd16/Appendix%202%20-%20%20Time%20as%20a%20control%20for%20potentially%20hazardous%20food.pdf), [Hong Kong](https://www.cfs.gov.hk/english/trade_zone/safe_kitchen/hot_or_cold_holding_and_display.html)) | **4** | Weak |
| Meal offer window | 2–4 h | Same limit, but it counts from cooking | **Keep 2–4, less time since cooking** | Weak |

- **First night:** the only statement found is in Ladakh's guidelines, which say that for the first three days the norms apply "to the possible extent".
- **Food per person (now 1 meal):** Ladakh's guidelines set 2,400 kcal a day for adults and 1,700 for children; Sphere plans for 2,100. Turning that into meals needs an assumed meal size, so no value is proposed.
- **Water:** these are relief-camp figures. No WHO document was opened. No source gives an amount for one night, so the simulator's half share (1.5 L) is our choice. A [UK review](https://assets.publishing.service.gov.uk/media/6932d5145b5198836f304124/Minimum-water-requirement-rapid-evidence-summary.pdf) found no conclusive evidence behind any minimum.
- **Blankets (our calculation):** 0.8 ÷ 0.4 = 2, giving no credit for clothing. Warm clothes supply part of it, and ordinary blankets may be thinner than the relief type. The manual's figure is for a person at rest outdoors without wind.
- **Space:** the National Building Code figure of 0.65 m² per person is for sizing fire exits for a dense crowd. Do not use it for sleeping.
- **Food:** below 5 °C the safety clock stops, so the limit matters in a warm kitchen, not on a frozen road. Today the code uses this field only to tell cooked food from other goods, so changing 5 to 4 changes no result. An FSSAI booklet appears to give the same 4 hours, seen in a search summary only.
- **NDMA's own 2016 relief standards were not opened**, only Ladakh's version.

### Carried water freezing
- **Evidence:** one [hobby test](https://www.summitpost.org/article/346816/cold-weather-test-for-water-bottles.html). 850 ml in a jacketed bottle at −14 to −16 °C was about 40% frozen after 11 hours. Nothing was found for bare bottles or for −5 °C.
- **Recommendation:** no number. `goods_freeze` stays a guess.

## 4. Meals and medicine

- **Gap between meals (now 7 h):** no source gives hours for children, elderly people or diabetics. [Australia's diabetes service](https://www.ndss.com.au/about-diabetes/caring-for-an-older-person-with-diabetes/managing-blood-glucose/) says older people on treatment should not miss or delay meals, with no number. Keep 7 as a guess and consider giving diabetics priority for food.
- **Insulin (new field):** never let it freeze. Unopened vials belong at 2 to 8 °C; in use, usually not above 25 or 30 °C ([Cochrane review 2023](https://es.cochrane.org/sites/es.cochrane.org/files/uploads/Embargos/2023/embargoed_cd015385_thermal-stability-and-storage-of-human-insulin.pdf)). A [2018 conference press release](https://medicalxpress.com/news/2018-10-domestic-refrigerators-pose-insulin-quality.pdf) gives 2 to 30 °C when carried. This is a product limit, so it transfers directly. How much strength is lost after freezing was not found.

## 5. Phones

- **`phone_dies`, now 5 / 15 / 40%:** bare lithium cells lost 22 to 52% of capacity on average across −10 to −30 °C ([Machines 2025](https://www.mdpi.com/2075-1702/13/12/1114)). Phones in pockets are warmer. A [2022 phone study](https://doi.org/10.1016/j.pmcj.2021.101509) found cold affects battery use and causes crashes; its full text was not opened.
- **Recommendation:** keep the rate as a guess, and raise it in colder hours.

## 6. Rooms, kitchens and halls

- **Homestays (now 2 / 5 / 12 people):** official figures reported by [Kashmir Life](https://kashmirlife.net/homestays-to-drive-sustainable-tourism-in-jammu-kashmir-says-chief-secretary-447961/) give 20,514 beds in 2,802 homestays, or 7.3 each (our calculation), with one to six rooms allowed. That is total capacity, not free beds, so the current range is plausible.
- **Hotels:** no official table was opened. A total of about 1,270 rooms in Sonamarg was seen in a search summary only. Nothing shows how many are free or open in winter.
- **Dhabas:** no measured cooking rate or sleeping space.
- **Halls (now 20 / 60 / 200 people):** at 3.5 m² each these need 70, 210 and 700 m² (our calculation). Check them against real halls on the route.

## 7. People per vehicle

- No passenger survey for Kashmir or similar hill roads was found. Keep 4, the median of past events in `winter_events.md`.
- **Shared taxis (now 4 / 8 / 12):** a Sumo Gold seats 7 or 9. A Force Traveller seats 9 to 14 plus the driver, so a full one holds 15. Consider raising the largest from 12 to 15. Seats are a ceiling, not an average.
- **Buses and truck crews:** no survey found.

## 8. Behaviour

- **First message (now 0.1 / 0.7 / 4 h):** no study measures it. Virginia's [report on the 2022 I-95 stranding](https://www.fairfaxcounty.gov/boardofsupervisors/sites/boardofsupervisors/files/assets/meeting-materials/2022/oct18-legislative-winter-weather-event-i-95-incident-after-action-report.pdf) counts over 20,000 calls in two days but not how soon people called.
- **Refusing to leave (now 5% to 80% by group):** no refusal rate fits.
  - In a [Bangladesh survey](https://pmc.ncbi.nlm.nih.gov/articles/PMC6500363) 81% did not evacuate, but 44% of them said it was not needed. 13% stayed for livestock.
  - "As many as twenty percent" refuse because of pets is a US figure, quoted second-hand.
  - A Hurricane Irene pet survey gives both 51% and 23% for the same question, so it is not usable.
- These support the idea that animals and property hold people back. They do not support any share in the taxonomy.

## 9. Deliveries and returns

- No measured rate was found for late deliveries, short deliveries or lent goods not returned. The food-rescue figures in `simulation_literature.md` remain the closest proxy.

---

## Numbers that must stay labelled as guesses

1. Hours a vehicle stays warm, and fuel left in stranded vehicles
2. Bus idling fuel use
3. Cabin cooling rate
4. Carbon monoxide risk in tunnels, and the `unsafe_heat` rate
5. Freezing time of carried water, and the `goods_freeze` rate
6. Share of a group without blankets
7. Hours between meals
8. How long hot drinks and shop stock stay on offer
9. Phone failure rate
10. Free places in hotels, homestays, dhabas and halls
11. Meals a dhaba can cook
12. People per vehicle, shared taxi, bus and truck crew
13. Time to first message
14. Share who refuse to leave, for every group
15. Late delivery, short delivery and unreturned goods rates
16. The half-day water share for one night, and meals per person
17. Litres of fuel to bring per vehicle

## Sources that could not be read

These refused automated access or failed to load, so nothing is claimed from them beyond what a search summary showed: the Argonne per-vehicle worksheet, the full Helsinki phone paper, the FSSAI booklet and the J&K tourism evaluation report. The per-vehicle table in Sharma et al. 2019 (341 vehicles tested in Delhi) is the best lead for modern Indian idling rates; only its abstract was read.
