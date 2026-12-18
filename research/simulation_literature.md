# Simulating demand, supply and disruption: literature grounding for the Raahat data generator

Compiled 2026-12-18. Allocation papers are in `distribution_literature.md` and are not repeated here. Local event, weather and timing data are in `winter_events.md` and `data/`.

**How to read this**
- **[full text]**: the full text was opened and the cited passages were read (not necessarily every page). **[abstract]**: abstract only. **[title only]**: no abstract found, so nothing is claimed beyond the title.
- **[non-paper]**: slides, agency page or press report. Weaker than a paper.
- **Our calculation**: arithmetic or a fit we did on published numbers. The authors do not report it.
- "For Raahat" lines are our reading, not the authors' claims.
- Bibliographic details were checked against OpenAlex or Crossref, or against the document itself.

**Main finding.** The literature gives usable functional forms for arrivals. It gives real numbers for donor and volunteer failure, false requests and managed-road closures. It gives almost nothing measured on winter strandings, in-kind offers from individuals, or expiry and partial delivery. Those must be labelled assumptions and swept in sensitivity runs.

---

## 1. Simulation testbeds and instance generators

### Turkeš & Sörensen (2019). Instances for the problem of pre-positioning emergency supplies
- *Journal of Humanitarian Logistics and Supply Chain Management* 9(2): 172–195. [10.1108/jhlscm-02-2018-0016](https://doi.org/10.1108/jhlscm-02-2018-0016). [full text of the [working paper](https://repository.uantwerpen.be/docman/irua/daf554/149165.pdf); journal version abstract only]
- A public library of 30 case studies derived from 4 source instances, plus a random instance generator. The authors say the field lacks benchmark instances.
- Generator recipe (working paper, section 4): vertex coordinates U(0, 500); disaster magnitude uniform on 1 to 5; demand follows a **power law in magnitude** and **decays exponentially with normalised distance from the epicentre**, times a random factor; a random share of road edges, **U(0, 0.5), is destroyed** in each disaster scenario.
- They chose a uniform magnitude on purpose: the priority was "diverse instances", not real frequencies.
- **For Raahat:** copy the structure (seeded generator, named instances, documented coefficients). Keep two suites: a *realistic* one and a *diverse/stress* one. Their coefficients are design choices, not measurements.

### Sperling & Schryen (2021 online). Decision support for disaster relief: Coordinating spontaneous volunteers
- *European Journal of Operational Research* 299(2): 690–705. [10.1016/j.ejor.2021.08.022](https://doi.org/10.1016/j.ejor.2021.08.022). [title only; its simulation procedure is described in the next paper]
- **For Raahat:** cite alongside the next paper as the source of the scenario procedure.

### Sperling (2026). A priority-driven constructive heuristic for assigning and scheduling spontaneous volunteers in disaster response
- arXiv preprint. [10.48550/arXiv.2604.09218](https://doi.org/10.48550/arXiv.2604.09218). [full text]
- Test design (section 6.2, Table 4): 2^4 = 16 scenarios × 10 random seeds × 20 successive planning instances = 3,200 instances. Volunteers arrive by a Poisson process with parameter 7 or 11; 1 or 2 new tasks per instance; each capability held with probability 0.3 or 0.5. The paper says the procedure reproduces the surge and decline seen in the 2013 Halle flood.
- **For Raahat:** this is the best template for our benchmark: a small factorial of scenarios, several seeds each, and a *sequence* of re-planning instances per run. The Poisson values are their design settings.

### Özel, Sezen & Balcıoğlu (2026). Spontaneous volunteer task assignment in the acute phase of disaster response
- *Sustainability* 18(10): 4915. [10.3390/su18104915](https://doi.org/10.3390/su18104915). [full text]
- Task arrivals: non-homogeneous Poisson with rate λ(t) = λ0·exp(−μt), λ0 ∈ {15, 30, 50} tasks/h and μ ∈ {0.12, 0.15} per hour. Volunteers: v(t) = v_max·(1 − exp(−kt)), with v_max 6, 12 or 18 per 30-minute epoch (section 7.1).
- **Caution:** these are the authors' scenario settings. They say the parameters still need field validation. They attribute "e-folding times of 4–7 days" to their reference 12 (Jaller and Holguín-Veras), which we take to be related to the Katrina paper in section 2. That paper's abstract mentions only ARIMA models, so we could not confirm the figure.
- **For Raahat:** a convenient shape for both curves (requests decay, offers ramp up). Cite it as a modelling precedent, not as evidence.

### Fikar, Hirsch & Nolz (2017 online). Agent-based simulation optimization for dynamic disaster relief distribution
- *Central European Journal of Operations Research* 26(2): 423–442. [10.1007/s10100-017-0518-3](https://doi.org/10.1007/s10100-017-0518-3). [title only]
- **For Raahat:** a precedent for pairing an agent-based simulator with an optimiser. Read before relying on it.

### Byrne & Liston (2026). Simulation-supported humanitarian logistics across the relief–development continuum: a scoping review
- *Logistics* 10(7): 150. [10.3390/logistics10070150](https://doi.org/10.3390/logistics10070150). [abstract]
- A systematic scoping review. It describes the evidence as fragmented across domains and modelling approaches.
- **For Raahat:** one citation for "simulation is an accepted method here".

---

## 2. Request arrival over time

### Holguín-Veras & Jaller (2011 online, 2012 issue). Immediate resource requirements after Hurricane Katrina
- *Natural Hazards Review* 13(2): 117–131. [10.1061/(ASCE)NH.1527-6996.0000068](https://doi.org/10.1061/(ASCE)NH.1527-6996.0000068). [abstract]
- About 150 distinct items were requested. **20 commodities made up about 30% of requests, 40 made up 47%, and 50 made up 56%.** ARIMA models were fitted to the time pattern of key commodity groups.
- **For Raahat:** request streams are autocorrelated, not independent draws. A short item list covers only part of demand, so generate some "other" requests the engine cannot serve.

### Chiang & Mohler (2020). Hawkes process multi-armed bandits for disaster search and rescue
- arXiv preprint. [10.48550/arXiv.2004.01580](https://doi.org/10.48550/arXiv.2004.01580). [full text]
- Uses a Hawkes process (background rate, expected direct offspring per event, exponential decay) on **4,315 geolocated Houston 311 flooding requests**, 23 Aug to 2 Oct 2017. The authors describe the events as mostly clustered in space and time.
- We found no branching ratio for the Harvey data in the passages read.
- **For Raahat:** this supports bursty, self-exciting arrivals by road segment. The parameter values remain ours.

### Kieu, Comber, Bui Quang & Malleson (2025). Modelling social mobility disruptions and recovery during disasters
- *International Journal of Disaster Risk Reduction* 130: 105812. [10.1016/j.ijdrr.2025.105812](https://doi.org/10.1016/j.ijdrr.2025.105812). [abstract]
- A Hawkes model with a **regime-switching baseline** (before, during, after) on 5.85 million mobility records from Cyclone Gabrielle. Reported 25.68% overall improvement.
- **For Raahat:** switch the baseline rate when the road closes and reopens. It models movement, not requests.

### De Santis, Giovannelli, Lucidi, Messedaglia & Roma (2021 online). Determining the optimal piecewise constant approximation for the nonhomogeneous Poisson process rate of Emergency Department patient arrivals
- *Flexible Services and Manufacturing Journal* 34(4): 979–1012. [10.1007/s10696-021-09408-9](https://doi.org/10.1007/s10696-021-09408-9). [full text]
- Standard practice: a non-homogeneous Poisson process with a piecewise-constant rate, checked with a Kolmogorov–Smirnov test and a dispersion test.
- **For Raahat:** implement λ(t) as hourly steps and run these same two tests on the generator's output.

### McCarthy, Zeger, Ding, Aronsky, Hoot & Kelen (2008). The challenge of predicting demand for emergency department services
- *Academic Emergency Medicine* 15(4): 337–346. [10.1111/j.1553-2712.2008.00083.x](https://doi.org/10.1111/j.1553-2712.2008.00083.x). [abstract]
- Over 8,760 hours, variance was about equal to the mean and no autocorrelation remained after controlling for time, climate and patient factors.
- **For Raahat:** plain Poisson suits *routine* demand. Disasters are different: our own Austin 311 winter-storm data already shows a variance-to-mean ratio of 3.5 on baseline days (`data/timing_stats.json`).

### Mihunov, Lam, Zou, Wang & Wang (2020). Use of Twitter in disaster rescue: lessons learned from Hurricane Harvey
- *International Journal of Digital Earth* 13(12): 1454–1466. [10.1080/17538947.2020.1729879](https://doi.org/10.1080/17538947.2020.1729879). [full text]
- Survey of 195 people who asked for rescue on Twitter. They were better educated and better off than the area average. Calling relatives and friends got more help than Twitter.
- **For Raahat:** people who post are not everyone in need. Add a "silent groups" share that surfaces late or through a third party.

**Companion data, not literature.** `data/summary_stats.json` fits the labelled FIRE 2015 Nepal earthquake tweets: need messages decay with a half-life of about 2.4 days (days 1–14) and availability messages about 2.8 days. These are tweets, not verified requests.

---

## 3. Offer arrival and material convergence

### Crane, Schweitzer & Sornette (2010). Power law signature of media exposure in human response waiting time distributions
- *Physical Review E* 81(5): 056101. [10.1103/PhysRevE.81.056101](https://doi.org/10.1103/PhysRevE.81.056101). [full text, [arXiv](https://arxiv.org/pdf/0903.1406)]
- Donations after the 2004 tsunami **decay as 1/t^α with α = 2.5 ± 0.1** (abstract). They peaked around 4 January, 9 days after the event, a delay the authors link to the holidays (section III).

### Schweitzer & Mach (2008). The epidemics of donations: logistic growth and power-laws
- *PLoS ONE* 3(1): e1458. [10.1371/journal.pone.0001458](https://doi.org/10.1371/journal.pone.0001458). [full text]
- Cumulative donations follow a **logistic curve** 1/(1 + exp(−(t−μ)/τ)). For the largest charity (1.56 million donations), **μ = 8.06 days and τ = 1.99 days** by number (Table 1). A small charity peaked at 36 days.
- **Donation size is heavy-tailed:** P(X ≥ x) ~ x^−α with α between 1.2 and 1.5 across charities (Table 1).
- **For Raahat (both papers):** offers rise, peak, then fall with a long tail. Many small offers plus a few large ones is the right shape. These are cash gifts to national charities over weeks, so shorten the timescale for local in-kind offers. That rescaling is our assumption.

### Lodree & Davis (2016). Empirical analysis of volunteer convergence following the 2011 tornado disaster in Tuscaloosa, Alabama
- *Natural Hazards* 84(2): 1109–1135. [10.1007/s11069-016-2477-8](https://doi.org/10.1007/s11069-016-2477-8). [abstract]
- The authors call it the first rigorous study of volunteer convergence data. Arrivals were non-stationary and varied by time of day, day of week and weeks since the event.
- **For Raahat:** multiply the offer rate by an hour-of-day factor. Night arrivals should be low.

### Zayas-Cabán, Lodree & Kaufman (2020). Optimal control of parallel queues for managing volunteer convergence
- *Production and Operations Management* 29(10): 2268–2288. [10.1111/poms.13224](https://doi.org/10.1111/poms.13224). [abstract]
- Models random helper arrivals **and abandonments**, including batch arrivals.
- **For Raahat:** offers can arrive in batches (a mosque or hotel association posts several at once) and can leave before use.

### Holguín-Veras (2014). Slides on material convergence, HHL 2014 workshop [non-paper]
- [PDF](https://hhl2014.chhs.gatech.edu/downloads/HHL2014-W1_HolguinVeras_Rensselaer.pdf), PDF page 7, labelled "estimates": **60% of arriving cargo is non-priority, 30–35% low priority and 5–10% high priority.** The Tohoku slide quotes interviewees ("50% no good", "70% was no priority") and reports that 40–50% of goods seen at one centre were clothing of little use.
- **For Raahat:** the upper bound for an uncontrolled channel. A needs-first form should do better, but nobody has measured by how much.

---

## 4. Cancellation, no-show and shortfall

There is no disaster-specific rate. These are the closest measured proxies. They measure different things and must not be merged.

### Yuan, Lo, Shi, Lizarondo & Fang (2019). Efficiency and fairness of food rescue platforms: an initial study
- IJCAI-19 AI for Social Good workshop, [PDF](https://aiforgood2019.github.io/papers/IJCAI19-AI4SG_paper_34.pdf). No DOI. [full text]
- 412 Food Rescue, Pittsburgh, Jan–Aug 2018. The modelling set has **1,107 missed rescues and 12,077 not missed: 8.4% missed** (our calculation).
- **The most common reason is "no donation from donor"**, meaning the scheduled donor had nothing to give. "Volunteer didn't show up" is a smaller category in Figure 1.
- Hotter and colder months had higher missed rates. From the Figure 1 labels, monthly rates run from 5% to 13% (our calculation).
- Of 387 *ad-hoc* rescues only 4 were missed. Most of the 8.4% comes from standing, pre-scheduled commitments.
- **For Raahat:** the best evidence that **supply itself fails**, not only the driver. Model donor failure and transport failure separately.

### Shi, Yuan, Lo, Lizarondo & Fang (2020). Improving efficiency of volunteer-based food rescue operations
- *Proceedings of AAAI* 34(8): 13369–13375. [10.1609/aaai.v34i08.7051](https://doi.org/10.1609/aaai.v34i08.7051). [full text]
- Of 4,574 rescues, 749 were labelled unclaimed: 672 never claimed and 77 claimed in the last hour by a selected group. That is **16.4%** (our calculation).

### Manshadi & Rodilitz (2020 online, 2022 issue). Online policies for efficient volunteer crowdsourcing
- *Management Science* 68(9): 6572–6590. [10.1287/mnsc.2021.4220](https://doi.org/10.1287/mnsc.2021.4220). [full text, [arXiv](https://arxiv.org/pdf/2002.08474)]
- Food Rescue U.S.: about 78% of rescues are claimed before the day; **about 22% are still unclaimed on the last day**. A missed rescue raises donor dropout by a factor of more than 2.5.
- **For Raahat (both):** a proxy for hand-overs that nobody completes without a nudge. v1 has no volunteer drivers, so apply it to drop-offs and pick-ups at the hub. Failures also make donors leave.

### Bosnes, Aldrin & Heier (2005). Predicting blood donor arrival
- *Transfusion* 45(2): 162–170. [10.1111/j.1537-2995.2004.04167.x](https://doi.org/10.1111/j.1537-2995.2004.04167.x). [abstract]
- 179,121 appointments in Oslo. **On average 59% of scheduled donors arrive**, with large day-to-day variation. Time from booking to appointment and past no-shows were among the strongest predictors.
- **For Raahat:** a pessimistic bound (41% non-arrival). Make failure probability **grow with lead time** and depend on the donor's record. Blood appointments are routine and booked ahead, so same-day offers should fail less.

---

## 5. Group size, inflated or false requests, duplicates

### James (1953) and Coleman & James (1961): sizes of freely forming groups
- James, *American Sociological Review* 18(5): 569. [10.2307/2087444](https://doi.org/10.2307/2087444). [title only]
- Coleman & James, *Sociometry* 24(1): 36. [10.2307/2785927](https://doi.org/10.2307/2785927). [title only]
- Data read from a later paper, Sium & Shanker (2018), *Biometrics & Biostatistics International Journal* 7(2): 131–136. [10.15406/bbij.2018.07.00200](https://doi.org/10.15406/bbij.2018.07.00200). [full text]
- Pedestrian groups (n = 2,423) of size 1 to 6: 1,486 / 694 / 195 / 37 / 10 / 1. A **zero-truncated Poisson with λ ≈ 0.89** gives 1,501 / 670 / 199 / 44 / 8 / 1 (our calculation). Three other samples give λ of 0.89 to 0.93.
- **For Raahat:** supports the zero-truncated Poisson *form* for small parties. The mean of 1.5 is for people walking in a US town and is far too small for us. `winter_events.md` gives a median of 4.0 people per vehicle (quartiles 2.2 and 5.8) in Himalayan strandings. Add a separate large-group component for buses.

### Lee, Padmanabhan & Whang (1997). Information distortion in a supply chain: the bullwhip effect
- *Management Science* 43(4): 546–558. [10.1287/mnsc.43.4.546](https://doi.org/10.1287/mnsc.43.4.546). [abstract]
- Names the "rationing game" as one of four sources of distorted orders.
- **For Raahat:** the standard citation for over-asking under shortage. Make inflation more likely after a shortfall is announced. The size of the inflation is not given.

### NICT analysis of Noto and Kumamoto earthquake posts [non-paper]
- Reported by [Nippon.com, 18 Sep 2024](https://www.nippon.com/en/japan-data/h02108/).
- Noto 2024, first 24 hours: **104 of 1,091 rescue-request posts (about 10%) were judged false**. Kumamoto 2016: **1 of 573**.
- The posts were picked by AI and checked against damage reports, so the figures are estimates.
- **For Raahat:** sweep false requests from 0% to 10%. These are public posts on X. A form that asks for a phone number and location should sit at the low end, which is our assumption.

### Alam, Sajjad, Imran & Ofli (2021). CrisisBench: benchmarking crisis-related social media datasets
- *Proceedings of ICWSM* 15: 923–932. [10.1609/icwsm.v15i1.18115](https://doi.org/10.1609/icwsm.v15i1.18115). [full text, [arXiv](https://arxiv.org/pdf/2004.06774v4)]
- Removing exact and near duplicates cut the data by **25% (informativeness) and 20% (humanitarian)**.
- The consolidated humanitarian set holds 6,917 "requests or needs" and 7,400 "donation and volunteering" messages.
- **For Raahat:** the only duplicate figure we found. It mixes retweets, copied text and overlap between datasets, so it is **not** a rate of two people reporting one group. It also shows train/test leakage: keep all copies of a message in the same split.

---

## 6. Road closures and weather

### Dalziell & Nicholson (2001). Risk and impact of natural hazards on a road network
- *Journal of Transportation Engineering* 127(2): 159–166. [10.1061/(ASCE)0733-947X(2001)127:2(159)](https://doi.org/10.1061/(ASCE)0733-947X(2001)127:2(159)). [abstract]
- Desert Road, New Zealand. Each hazard, including snow and ice, is described by **expected frequency and closure duration**, then run through a traffic model.
- **For Raahat:** the right structure: draw closure *occurrence* and closure *duration* separately. The fitted distributions are in the full text, which we could not open.

### Jones, Steinkogler & Visotzky (2018). Multi-level avalanche risk reduction on the Trans-Canada Highway: Three Valley Gap remote avalanche control system
- International Snow Science Workshop 2018, [PDF](https://arc.lib.montana.edu/snow-science/objects/ISSW2018_O03.1.pdf). [full text]
- 2007–2016 average: **12 closures and 46.5 closure-hours per winter, mean 3.9 h each**. After remote control systems were installed: 13 closures at a mean of 1.7 h, then 19 at 1.5 h (Table 1). The paper also cites an 89-hour closure of I-90 in 2008.

### Parks Canada, Rogers Pass [non-paper]
- [Fact page](https://parks.canada.ca/pn-np/bc/glacier/nature/controle-avalanche-control/fact): about 100 closure-hours a year; most closures last 4 to 8 hours; one over 12 hours every 4 years; 13 over 24 hours in 50 years.
- **For Raahat (both):** these roads have professional avalanche control. Treat them as the *short* mode only.

### Local closure lengths [non-paper: press]
- Gagangir–Sonamarg: [over 10 days, Feb 2023](https://risingkashmir.com/sonamarg-gagangeer-road-reopens-after-10-days). Afterwards only 4x4s and vehicles with chains were allowed.
- Zojila: [6 days, Apr 2024](https://www.greaterkashmir.com/gk-top-news/srinagar-leh-nh-reopens-after-6-days/), reopened one-way; and [6 days, Mar 2026](https://www.newsonair.gov.in/traffic-resumes-on-zoji-la-pass-in-ladakh-after-6-day-snow-closure).
- The Z-Morh tunnel opened in January 2025, so the 2023 closure may no longer be typical. More history is in `winter_events.md`.
- **For Raahat:** durations need **two modes**, hours and days. Reopening is **partial** (one-way, 4x4 or chains only), so a road needs more states than open and closed.

### Lee, Lee, Yun & Lee (2025). Preventing snow-induced traffic isolation through data-driven control
- *Sustainability* 17(17): 7656. [10.3390/su17177656](https://doi.org/10.3390/su17177656). [full text]
- Korean expressways: above **2 cm of snow per hour**, congestion generally appears over 1,500 vehicles/h and isolation becomes likely over 2,200 vehicles/h. One 2021 event trapped over 2,000 vehicles for seven hours.
- **For Raahat:** a snowfall trigger for new strandings. The 2 cm/h figure is a plausible start, but the traffic volumes do not transfer to a two-lane mountain road.

### Acharya et al. (2023). Review article: Snow and ice avalanches in high mountain Asia
- *Natural Hazards and Earth System Sciences* 23(7): 2569–2592. [10.5194/nhess-23-2569-2023](https://doi.org/10.5194/nhess-23-2569-2023). [abstract; text searched]
- Says avalanches in the region remain inadequately studied for lack of long-term observations. A search of the text found no road-closure duration data.
- **For Raahat:** a citable reason why we use proxies and press reports.

### Richardson (1981). Stochastic simulation of daily precipitation, temperature, and solar radiation
- *Water Resources Research* 17(1): 182–190. [10.1029/WR017i001p00182](https://doi.org/10.1029/WR017i001p00182). [abstract]
- The classic weather generator: a Markov chain for wet/dry days, exponential amounts, and temperature conditioned on wet or dry.
- **For Raahat:** daily, so too coarse for hours-to-harm. Simpler and more realistic: **replay real hourly winters** from `data/weather/`. That is our design choice.

---

## 7. Synthetic population

### Deming & Stephan (1940) and Beckman, Baggerly & McKay (1996)
- Deming & Stephan, *Annals of Mathematical Statistics* 11(4): 427–444. [10.1214/aoms/1177731829](https://doi.org/10.1214/aoms/1177731829). [title only]. Background knowledge, not checked: usually cited as the origin of iterative proportional fitting (IPF).
- Beckman et al., *Transportation Research Part A* 30(6): 415–429. [10.1016/0965-8564(96)00004-3](https://doi.org/10.1016/0965-8564(96)00004-3). [title only]. Background knowledge, not checked: the usual synthetic-population reference.
- **For Raahat:** IPF is the fallback if we ever need to match several census margins at once. v1 does not.

### Ye, Konduri, Pendyala, Sana & Waddell (2009). Matching both household and person attributes
- Transportation Research Board 88th Annual Meeting. No DOI. [abstract]
- Addresses the problem that plain IPF controls household attributes but not person attributes. The next paper calls the method iterative proportional updating (IPU).
- **For Raahat:** relevant only if we need household sizes and ages to match census totals together.

### Neekhra, Kapoor & Gupta (2023). Synthpop++: a hybrid framework for generating a country-scale synthetic population
- arXiv preprint. [10.48550/arXiv.2304.12284](https://doi.org/10.48550/arXiv.2304.12284). [full text]
- An Indian pipeline: IPU on Census 2011 margins and the IHDS survey (42,152 households), then a CTGAN for extra attributes.
- **For Raahat:** proof that it works for India, but too heavy for us. A lookup table of party types with age mixes is enough.

### NFHS-4 State Report, Jammu & Kashmir, 2015–16 [survey report]
- IIPS and ICF, [FR338](https://www.dhsprogram.com/pubs/pdf/FR338/FR338.JK.pdf). [full text]
- **Mean household size 5.1** (urban 4.7, rural 5.3), Table 4. From Table 3, under 5 is 8.4%, under 15 is 27.5% and 60 or over is 10.1% (sums are our calculation).
- `winter_events.md` has closer, older figures: Census 2011 gives 6.6 people per household in Ganderbal and Kangan. Prefer those for household size.
- **For Raahat:** use for *local* families cut off by snow. Tourists and truckers are a different population: truck crews are small and nearly all adults.

---

## 8. Synthetic messages, Hinglish and pitfalls

### Delos Reyes, Douglas & Kitamoto (2026). Design and evaluation of an agentic workflow for crisis-related synthetic tweet datasets
- arXiv preprint. [10.48550/arXiv.2603.13625](https://doi.org/10.48550/arXiv.2603.13625). [full text]
- Loop: generate from target labels, check, send failures back. Checks cover label correctness and diversity: a tweet is rejected if its **self-BLEU against accepted tweets is over 40**, a threshold set from real tweets.
- **For Raahat:** adopt this loop. Draw the *facts* from our generator first and have the LLM only word them, so the correct answer is always known.

### Zguir, Ofli & Imran (2025). Detecting actionable requests and offers on social media during crises using LLMs
- arXiv preprint. [10.48550/arXiv.2504.16144](https://doi.org/10.48550/arXiv.2504.16144). [full text]
- Generated 1,346 synthetic posts. Reviewing 40% (538), they found **fewer than 10% mislabelled**. They still tested on real Hurricane Sandy posts, which they call noisier, less structured and often incomplete.
- **For Raahat:** hand-check a sample of every batch, and expect up to about 1 label in 10 to be wrong.

### Zhou & Zhan (2026). CrisisFake: benchmark validity of AI-generated text detection for disaster social sensing
- arXiv preprint. [10.48550/arXiv.2609.35821](https://doi.org/10.48550/arXiv.2609.35821). [abstract]
- Off-the-shelf detectors scored near chance (AUROC 0.402–0.517), yet a classifier using **seven surface features** reached 0.784.
- **For Raahat:** LLM text differs from real text in length, punctuation and similar cues. Match those distributions on purpose, and use a simple real-versus-synthetic classifier as our realism test.

### Kuwanto, Agarwal, Winata & Wijaya (2026). Linguistics theory meets LLM: code-switched text generation
- ACL Anthology, paper 2026.cdl-1.1 (venue name not confirmed): 1–14. [10.18653/v1/2026.cdl-1.1](https://doi.org/10.18653/v1/2026.cdl-1.1). [full text]
- Covers English–Hindi and four other pairs. In direct generation, starting from the Hindi sentence beat starting from English by **0.59 (accuracy) and 0.53 (fluency)** on a 1–3 human scale (Table 3).
- **For Raahat:** write the message in Hindi first, then ask for the mixed version. Do not "Hindi-fy" English.

### Kodali et al. (2025). From human judgements to predictive models: unravelling acceptability in code-mixed sentences
- *ACM Transactions on Asian and Low-Resource Language Information Processing* 24(9): 1–31. [10.1145/3748312](https://doi.org/10.1145/3748312). [abstract, [arXiv](https://arxiv.org/pdf/2405.05572)]
- Common metrics (code-mixing index, number of switch points, burstiness) correlate weakly with human judgement.
- **For Raahat:** do not accept Hinglish on a metric. Have two native speakers read a sample.

### Srivastava & Singh (2021). HinGE: a dataset for generation and evaluation of code-mixed Hinglish text
- Eval4NLP workshop: 200–208. [10.18653/v1/2021.eval4nlp-1.20](https://doi.org/10.18653/v1/2021.eval4nlp-1.20). [abstract]
- **For Raahat:** human-written Hinglish to use as style examples.

### Zhang et al. (2026). Verbalized sampling: how to mitigate mode collapse and unlock LLM diversity
- ICML. [10.48550/arXiv.2510.01171](https://doi.org/10.48550/arXiv.2510.01171). [abstract]
- Alignment training often reduces output diversity (mode collapse).
- **For Raahat:** vary persona, length, channel, language mix and missing fields **in code**. Do not ask the model to "be diverse".

---

## 9. Validating the simulator

### Sargent (2013). Verification and validation of simulation models
- *Journal of Simulation* 7(1): 12–24. [10.1057/jos.2012.20](https://doi.org/10.1057/jos.2012.20). [abstract; techniques read in the [2011 WSC version](https://www.informs-sim.org/wsc11papers/016.pdf)]
- Separates conceptual-model validity, verification, operational validity and data validity. Techniques include **face validity, event validity, extreme-condition tests** and parameter variability (sensitivity analysis).
- **For Raahat:** the checklist behind steps 1, 2, 4 and 6 below.

### Grimm et al. (2005). Pattern-oriented modeling of agent-based complex systems: lessons from ecology
- *Science* 310(5750): 987–991. [10.1126/science.1116681](https://doi.org/10.1126/science.1116681). [abstract]
- Use patterns observed in real systems to design, test and analyse bottom-up models.
- **For Raahat:** match several weak patterns together instead of fitting one curve (step 3 below).

### Grimm et al. (2006). A standard protocol for describing individual-based and agent-based models
- *Ecological Modelling* 198(1–2): 115–126. [10.1016/j.ecolmodel.2006.04.023](https://doi.org/10.1016/j.ecolmodel.2006.04.023). [title only]
- Background knowledge, not checked: this is known as the "ODD" protocol. **For Raahat:** a one-page ODD description makes the generator credible to judges.

**Validation plan for Raahat (our design, built from the above)**
1. **Verification:** same seed gives the same stream; arrivals pass the Kolmogorov–Smirnov and dispersion tests from De Santis et al.
2. **Face validity:** show a shuffled mix of real and generated incidents to 2–3 people who know the road. Ask which are fake and why.
3. **Patterns to match together:** rise then decay of requests; offers peaking after requests; heavy-tailed offer sizes; people per vehicle; snowfall before closure.
4. **Extreme conditions:** no offers, 50% cancellations, every road closed, 10% false requests. The engine must fail safely.
5. **Replay:** rebuild one documented event from `winter_events.csv` and compare the outputs.
6. **Sensitivity:** vary each assumption ±50%. Report only conclusions that survive, such as "our engine beats first-come-first-served in X of Y settings".

---

## 10. Generator parameters

Confidence: **High** = measured, close setting. **Medium** = measured, different setting. **Low** = modelling precedent or expert estimate. **Assumption** = no source; our starting value.

| Generator parameter | Recommended form / value | Source | Confidence |
|---|---|---|---|
| Initial incident size | Draw people and vehicles from past events: median 300 people (quartiles 137–900), median 350 vehicles (92–900) | `winter_events.md`, 17 road strandings each, from press and police | Low (large events over-reported) |
| Request arrivals, shape | Non-homogeneous Poisson, hourly steps, fast rise then exponential decay | Özel 2026 (form); De Santis 2021 (method) | Medium (form) |
| Request arrivals, decay | Half-life 12 h; sweep 6 h to 2.4 days | Upper end from Nepal tweets in `data/summary_stats.json` | Assumption |
| Burstiness | Hawkes add-on per road segment, branching ratio 0.3; sweep 0–0.6 | Form: Chiang & Mohler 2020 | Form Medium; value Assumption |
| Baseline rate by road state | Switch the rate on closure and on reopening | Kieu 2025 | Medium (form) |
| Item mix | Short core list plus an unservable "other" share | Holguín-Veras & Jaller 2012 | Medium |
| Small-group size | Zero-truncated Poisson with mean about 4 | Form: James data. Mean: `winter_events.md` | Form Medium; mean Low |
| Bus or large group | Separate component of 15–40 people, 5–10% of groups | None | Assumption |
| Local household size | Mean 6.6 for the corridor (villages 6.4–8.6); sweep down to 5.1 | Census 2011 for Ganderbal and Kangan, in `winter_events.md`; NFHS-4 state mean 5.1 | Medium, residents only. The sources disagree |
| Age mix, local families | Under 5: 8%; under 15: 25–27%; 60+: 10% | NFHS-4 J&K (27.5% under 15); NFHS-5 Ganderbal (25.1%), in `winter_events.md` | Medium, residents only |
| False requests | 2%; sweep 0–10% | NICT: 104/1,091 and 1/573 | Medium (range) |
| Duplicate reports | 20% of reports; sweep 10–40% | CrisisBench 20–25% is a loose proxy | Low |
| Exaggerated quantity | 15% of requests, ×1.5–3, more often after a shortage | Mechanism only: Lee 1997 | Value Assumption |
| Offer arrivals | Logistic cumulative curve; midpoint 8–12 h after the appeal | Form: Schweitzer & Mach 2008 (8 days for cash) | Form Medium; timing Assumption |
| Late-offer tail | Power law, exponent 2.5 | Crane 2010 | Medium (cash gifts) |
| Offer size | Heavy-tailed (Pareto, tail exponent 1.2–1.5), capped by item | Schweitzer & Mach 2008 | Medium (cash gifts) |
| Time-of-day factor | Lower at night for offers | Lodree & Davis 2016 (effect only) | Form Medium; value Assumption |
| Unneeded offers | Open channel 60%; needs-first form 15% | Holguín-Veras slides; second value ours | Low; Assumption |
| Offer fails or is cancelled by donor | 5%; sweep 1–20%, rising with lead time | Yuan 2019: 4 of 387 one-off rescues missed (1%), 8.4% mostly standing commitments. The 5% is ours | Range Medium; value Assumption |
| Drop-off or pick-up not completed | 15%; sweep 5–22% without a reminder | Shi 2020 (16.4% unclaimed); Manshadi & Rodilitz (22% unclaimed on the last day) | Low (measures unclaimed transport tasks) |
| Worst-case no-show | 41% | Bosnes 2005 | Medium (stress test) |
| Offer expiry | Cooked food 4–6 h; other items by stated window | None | Assumption |
| Partial delivery | 10% of deliveries; delivered share Beta(5, 2) | None | Assumption |
| Closure, short mode | Lognormal with mean 4 h, mostly under 12 h | Jones 2018 (mean 3.9 h); Parks Canada (4–8 h) | Medium; lognormal is ours |
| Closure, long mode | 2–10 days | Press: 6, 6 and over 10 days | Low (3 events) |
| Mix of the two modes | 70% short, 30% long | None | Assumption |
| Road states | Open, one-way, 4x4/chains only, closed | Press reports on Sonamarg and Zojila | Medium |
| Stranding trigger | Snowfall over 2 cm/h | Lee 2025 (Korean expressways) | Low |
| Temperature | Replay real hourly winters | `data/weather/`; Richardson 1981 if synthetic | Medium (Open-Meteo archive, not station data) |
| Mislabelled synthetic messages | Budget up to 10%; check a sample by hand | Zguir 2025 | Medium |
| Message diversity gate | Reject self-BLEU over 40, recalibrated on our own samples | Delos Reyes 2026 | Medium |

---

## 11. No evidence found

These are the gaps. State them as assumptions in the demo.

1. **Request arrival curve for snow strandings**, at any time resolution. No fitted hourly curve was found for other disasters either.
2. **Hawkes branching ratio** for disaster help requests.
3. **In-kind offers from individuals over time.** The donation timing papers cover cash.
4. **Cancellation or no-show rates for disaster pledges or spontaneous volunteers.** Only food-rescue and blood-donor proxies exist.
5. **Offer expiry times** and **partial-delivery fractions.**
6. **How much people inflate group size or quantity.** The mechanism is documented, not the amount.
7. **Reports per real incident** (true duplicates from different people).
8. **False requests on a form or phone channel.** The only figures are from X.
9. **A fitted distribution for snow or avalanche closure duration**, in Kashmir or elsewhere. Dalziell & Nicholson (2001) may contain one.
10. **Share of unneeded goods on a needs-first platform.**
11. **Age and party mix of stranded winter travellers in Kashmir.**
12. **LLM-written Hinglish, Urdu or Kashmiri disaster messages.** No study was found, so the pitfalls above are carried over from other settings.

**Leads not read:**
- Olteanu, Vieweg & Castillo (2015), [10.1145/2675133.2675242](https://doi.org/10.1145/2675133.2675242): information types across crises.
- Zou et al. (2022), [10.1016/j.ijdrr.2022.103513](https://doi.org/10.1016/j.ijdrr.2022.103513): Harvey rescue tweets.
- Young et al. (2022), [10.1016/j.ijdrr.2022.102908](https://doi.org/10.1016/j.ijdrr.2022.102908): Kerala 2018, including the Kerala Rescue portal.
- Abualkhair, Lodree & Davis (2019), [10.1016/j.ijpe.2019.05.018](https://doi.org/10.1016/j.ijpe.2019.05.018): volunteer convergence at relief centres.
- Morrow et al. (2011), *Independent Evaluation of the Ushahidi Haiti Project* ([ALNAP](https://library.alnap.org/help-library/independent-evaluation-of-the-ushahidi-haiti-project)).
