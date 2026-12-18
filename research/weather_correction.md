# Snowfall correction for the replayed winters

18 Dec 2026. Files: `data/weather_corrected/` (20 winter files). Script: `data/scripts/correct_snowfall.py`.

## Verdict
- **Kangan and Gund were wrong.** In most storms with a local report, the files give 0 to 5 cm where the report says 8 to 30 cm. The water is there, but the model calls it rain in hours cold enough for snow.
- **A published rain/snow rule fixes part of this.** Five-winter snowfall goes from 114 to 422 cm at Kangan and from 209 to 472 cm at Gund.
- **Confidence is moderate.** The rule is well supported by published work. The local evidence is a few newspaper figures, and the fresh check on three December 2026 storms was inconclusive.
- **Sonamarg and Zojila are still too low in big storms.** There the model has too little precipitation, which this rule cannot fix.

## The problem
Our files come from the Open-Meteo archive. For these cells its default choice gives the same values as its 9 km ECMWF IFS model. At Kangan the model has 1,367 mm of water over five winters, but only about 12% of it falls as snow. The average temperature in those wet hours is 2.4 to 2.7 C. The air is not saturated, so falling snow is cooled by evaporation and can reach the ground at that temperature. The "wet-bulb" temperature measures this, and it averages 0.4 to 0.8 C.

We do not know why Open-Meteo labels these hours as rain.

## Evidence: reported and modelled snow
All figures are cm. Reports in inches and feet were converted. "Before" is our old file and "after" is the corrected one, both summed over the dates shown. If a report was posted while the storm was still going, our sum stops at the posting time. Reports are mostly depth on the ground, rounded, and often with no named observer. January 2021 was downloaded only for this comparison.

\* Weak for that site: one figure covering several villages, "towns", or the wider district.

| Dates | Site | Reported | Before | After | Source |
|---|---|---|---|---|---|
| 3-5 Jan 2021 | Kangan | 7.5 | 0.0 | 7.2 | [JKNS](https://jknewsservice.net/2021/01/05/snow-depth-in-various-districts/) |
| | Gund | 5 | 4.0 | 8.9 | same |
| | Sonamarg | 7.5 | 11.7 | 11.7 | same |
| 3-5 Jan 2022 | Kangan | 8-15* | 0.0 | 5.3 | [Greater Kashmir](https://www.greaterkashmir.com/uncategorized/srinagar-leh-highway-closed-sonamarg-cut-off/) |
| | Gund | 30 | 5.0 | 15.0 | same |
| | Sonamarg | over 91 | 34.6 | 34.6 | same; [Roshan Kashmir](https://roshankashmir.net/2022/01/05/heavy-snowfall-in-kashmir-parts-3-ft-depth-at-gulmarg/) was found in a search with a lower figure, 46 |
| | Zojila | over 91 | 23.2 | 23.2 | same |
| 22-23 Feb 2022 | Kangan (Mamer) | 15 | 0.1 | 19.5 | [Greater Kashmir, "official data"](https://www.greaterkashmir.com/editorial/snowfall-at-fag-end-of-winter-brings-life-to-standstill/) |
| 12-13 Jan 2023 | Kangan | 15-18* | 4.2 | 14.0 | [Greater Kashmir](https://www.greaterkashmir.com/front-page-2/snowfall-affects-life-in-ganderbal/) |
| | Sonamarg | 61 | 18.2 | 18.3 | same |
| 23-25 Jan 2023 | Gund | over 30* | 8.3 | 15.8 | [Greater Kashmir](https://m.greaterkashmir.com/article/snowfall-disrupts-life-in-ganderbal/4942) |
| | Sonamarg | 61 | 14.9 | 14.9 | same |
| 1 Dec 2023 | Sonamarg | 13-15 | 5.3 | 5.3 | [Greater Kashmir](https://www.greaterkashmir.com/front-page-2/zojila-pass-sonamarg-receive-heavy-snowfall/) |
| | Zojila | 15 | 1.8 | 1.8 | same |
| 29-31 Jan 2024 | Sonamarg | 30 | 22.1 | 23.7 | [Greater Kashmir](https://m.greaterkashmir.com/article/snowfall-bring-cheers-to-tourists/275154) |
| 31 Jan-1 Feb 2024 | Kangan | 5-7.5 | 4.5 | 13.4 | [JKUpdate](https://jkupdate.in/snowfall-update-in-jk-district-wise-check-here/), compiled by a weather page |
| 3-4 Feb 2024 | Kangan | 30-61* | 4.5 | 14.0 | [Greater Kashmir](https://www.greaterkashmir.com/front-page-2/traffic-disrupted-on-sgr-jmu-nh-9/) |
| | Gund | 30-61* | 3.0 | 6.2 | same |
| | Sonamarg | over 91 | 26.5 | 26.7 | same |
| | Zojila | over 91 | 25.2 | 25.6** | same |
| 11-12 Dec 2024 | Sonamarg | 13-15 | 10.9 | 10.9 | [Greater Kashmir](https://m.greaterkashmir.com/article/zojila-pass-sonamarg-receive-heavy-snowfall-2/356427) |
| | Zojila | 20-25 | 12.5 | 12.5 | same |
| 27-28 Dec 2024 | Kangan | 18* (Ganderbal) | 0.0 | 1.5 | [ETV Bharat, citing the weather office](https://etvbharat.com/en/!state/heavy-snowfall-across-kashmir-train-flights-affected-december-28-enn24122801425) |
| | Sonamarg | 20 or 91 | 15.7 | 16.8 | ETV Bharat says 20; [Rising Kashmir](https://risingkashmir.com/heavy-snowfall-disrupts-normal-life-in-kashmir) says 91. Both cite the weather office |
| | Zojila | 38 | 13.7 | 13.8** | ETV Bharat |
| 26-27 Feb 2025 | Gund | 8-10* | 0.0 | 1.8 | [Rising Kashmir](https://risingkashmir.com/heavy-snowfall-disrupts-life-in-sonamarg-ganderbal-drass) |
| | Sonamarg | 30-46 | 9.2 | 26.2 | same, and [Greater Kashmir](https://m.greaterkashmir.com/article/srinagar-leh-nh-closed-4/375829) |
| | Zojila | 61-107 | 56.8 | 57.3** | same two |
| 22-23 Jan 2026 | Kangan | 30-61* | 2.7 | 31.0 | [Greater Kashmir](https://m.greaterkashmir.com/article/snowfall-batters-ganderbal-essential-services-disrupted/471855) |
| | Gund | 30-61* | 26.3 | 35.1 | same |
| | Sonamarg | over 61 | 42.8 | 42.8 | same |
| | Zojila | over 91 | 38.2 | 38.2 | same |
| 26-27 Jan 2026 | Kangan | 10 | 0.0 | 6.8 | [Kashmir Life, "official data"](https://kashmirlife.net/zojila-records-up-to-three-feet-of-snow-422460/), [Kashmir Observer](https://kashmirobserver.net/2026/01/27/fresh-snow-throws-life-out-of-gear-across-kashmir/) |
| | Gund | 46* | 4.2 | 11.6 | same |
| | Sonamarg | 61 | 24.6 | 25.1 | same |
| | Zojila | 91 | 27.9 | 27.9 | same |

\** What the rule would give. The delivered Zojila files are unchanged copies.

### What this shows
- **Where our data was right or close:** Kangan on 31 Jan-1 Feb 2024, Gund in January 2021, and Sonamarg on 11-12 Dec 2024, 29-31 Jan 2024 and (on the lower report) 27-28 Dec 2024.
- **Kangan, using only the four figures given for Kangan itself:** the average miss falls from 8.2 to 3.5 cm. All four land within a factor of two, up from one. The 31 Jan-1 Feb 2024 storm gets worse (13.4 cm against 5-7.5).
- **Gund has only two figures of its own:** January 2022 gets closer (15 cm against 30) and January 2021 gets worse (8.9 against 5).
- **The comparison depends on the hours summed.** We shortened five windows to the posting time after seeing the first results, and that improved the match. With whole days, Kangan's average miss is 6.1 cm after correction and three of four are within a factor of two.
- **Sonamarg and Zojila:** most large storms come out at a quarter to a half of the report, even when all the water is already counted as snow.

## Method
An hour's precipitation counts as snow if the wet-bulb temperature is **0.5 C or lower**, otherwise as rain. Snow in cm is 0.7 times the water in mm, the conversion Open-Meteo already uses. Nothing was fitted to our sites.

- **Why this rule:** [Jennings et al. 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC11937591) found 0.5 C the best fixed wet-bulb limit on weather-station data (93.1% correct, against 92.1% for the best air-temperature limit). Volunteer reports slightly favoured 1.0 C (88.7% against 88.5%).
- **Why not plain air temperature:** it is simpler and almost as accurate in that study, so this choice matters. Limits of 1.0 and 1.5 C give Kangan 208 and 289 cm over five winters, and Gund 311 and 378 cm. On Kangan's own four figures they miss by 6.6 and 5.5 cm on average, against 3.5 for wet-bulb. On 22-23 Feb 2022 they give only 0.3 and 2.5 cm where 15 was reported.
- **Other rules tried:** 1 C wet-bulb, the Wang et al. sliding scale, and the Jennings et al. 2018 humidity-adjusted air temperature. All raise Kangan and Gund. We chose on published support, not on which matched our reports best.
- **Other data tried:** the coarser ERA5 (25 km) has the same low valley snowfall (11 to 31 cm a winter in the cell used for Kangan, centred about 14 km to the north-west). ERA5-Land returned temperature but no precipitation through this service.
- **What changed in the files:** only the snowfall column. Every row, hour and other column is identical. The script first checks that a fresh download matches every old temperature and snowfall value. Zojila is copied unchanged because the rule moves it by 1 cm a winter or less.

## Snowfall totals, December to February (cm)
| Winter | Kangan before / after | Gund | Sonamarg | Zojila |
|---|---|---|---|---|
| 2021-22 | 13 / 104 | 55 / 148 | 266 / 268 | 222 / 222 |
| 2022-23 | 38 / 121 | 54 / 138 | 350 / 357 | 252 / 252 |
| 2023-24 | 16 / 48 | 31 / 49 | 131 / 176 | 188 / 188 |
| 2024-25 | 35 / 81 | 27 / 69 | 151 / 213 | 232 / 232 |
| 2025-26 | 13 / 69 | 42 / 68 | 156 / 189 | 209 / 209 |
| **Five winters** (summed before rounding) | **114 / 422** | **209 / 472** | **1054 / 1203** | **1104 / 1104** |

Moving the limit to 0 C or 1 C gives 325 or 502 cm at Kangan, and 421 or 510 cm at Gund.

## Check on storms not looked at before
The 14 storms above were seen while comparing rules, so they are not a fair test. After fixing the rule we scored three December 2026 spells. These dates are outside the winters we replay.

| Dates | Site | Reported | Before | After | Result |
|---|---|---|---|---|---|
| 3-4 Dec | Kangan, Gund | [rain in the plains](https://newsvibesofindia.com/fresh-snowfall-blankets-gulmarg-sonamarg-gurez-rains-lash-plains-across-jk/) (snippet); no snow report found for either | 0, 0 | 0, 0 | No false snow |
| | Sonamarg | [nearly 30](https://thekashmirhorizon.com/2026/12/04/sonamarg-receives-seasons-first-heavy-snowfall-srinagar-leh-highway-closed/) | 5.2 | 10.4 | Better, still low |
| 9-10 Dec | Kangan, Gund | [snow at both](https://asianmail.in/2026/12/10/snowfall-begins-in-parts-of-kashmirs-higher-reaches-orange-alert-for-north-and-south-kashmir-yellow-alert-for-central-kashmir/), no amount | 0, 0.4 | 0.3, 1.4 | Nearly missed |
| 16-17 Dec | Kangan | [2.5-5 in the Ganderbal plains](https://jkadworld.com/jk-news-today/snowfall-accumulation-during-the-last-24hrs), which lie lower | 3.9 | 6.9 | Old value closer, though Kangan is higher up |
| | Gund | [heavy snow, traffic stuck](https://www.greaterkashmir.com/kashmir/hundreds-of-tourists-stranded-as-heavy-snowfall-triggers-massive-gridlock-on-kangansonamarg-road-12917534), no amount | 2.2 | 4.8 | Right direction |

**Three storms, and only one valley amount, cannot confirm the rule.** It did not invent snow in a rain storm, but it nearly missed one storm and may overshoot in another.

## Effect in the simulator
We ran all 71 snow scenes with 12 seeds each, reading from each folder in turn. No project code was changed.

| Site | Runs | Replays with 0 cm, before / after | Under 3 cm | Median cm |
|---|---|---|---|---|
| Kangan | 46 | 3 / 0 | 29 / 14 | 2.0 / 3.6 |
| Gund | 323 | 0 / 0 | 157 / 111 | 3.2 / 3.7 |

**To use the files,** point `WEATHER` in `simulation/timeline.py` at `weather_corrected`. About a third of Kangan and Gund snow replays will still show under 3 cm, because `_weather` relaxes its snow requirement when few cold, snowy windows match. For "heavy snow" scenes, raise the minimum snowfall and relax the -1 C limit instead: in this data Kangan's snow mostly falls a little above 0 C.

## Remaining limits
- **No station record was found** for Kangan, Gund, Sonamarg or Zojila, from the weather office or from the army's snow centre (SASE/DGRE).
- **Big storms stay too small at Sonamarg and Zojila.** We added no multiplier, because published work disagrees on the direction: ERA5 runs too wet in many [High Mountain Asia basins](https://doi.org/10.1088/2515-7620/ac40f0), while gauges themselves [usually read low in mountains](https://doi.org/10.1175/jamc-d-21-0172.1).
- **Zojila now has less snow than Sonamarg over five winters** (1104 against 1203 cm), which is unlikely on the ground. Do not compare the two sites.
- **The correction leans on the model's humidity.** It is 73 to 81% in Kangan's wet hours. If the real air was wetter, the rule makes too much snow. The plain air-temperature totals above show roughly how much lower Kangan could be.
- **The limit is hard to place.** Every surface-weather method does worst just above freezing, which is where Kangan sits.
- **The 0.7 conversion is one fixed density.** Real fresh snow varies, and we found no measured value for these sites.
- **The snow depth column was not corrected** and no longer agrees with snowfall. It was already unusable in the valley.
- **Not in the new folder:** the December 2026 part-files and the two summary tables, which describe the old snowfall.

## Sources and how far we read them
| Source | Read |
|---|---|
| [Jennings et al. 2025, Nature Communications](https://pmc.ncbi.nlm.nih.gov/articles/PMC11937591) | Full text through a reading tool, except the last eighth |
| [Jennings et al. 2018, Nature Communications](https://pmc.ncbi.nlm.nih.gov/articles/PMC5861046) | Full text through a reading tool |
| [Wang et al. 2019, Geophysical Research Letters](https://doi.org/10.1029/2019GL085722) | Abstract; formula taken from the [Noah-MP code](https://github.com/NCAR/noahmp/blob/master/src/AtmosForcingMod.F90) |
| [ERA5 in High Mountain Asia basins](https://doi.org/10.1088/2515-7620/ac40f0) | Abstract |
| [Winter precipitation over the western Himalayas](https://doi.org/10.1175/jamc-d-21-0172.1) | Abstract |
| [ERA5 snow depth on the Tibetan Plateau](https://tc.copernicus.org/articles/13/2221/2019/) | Abstract; blames too much snowfall, so it does not explain our low valley totals |
| [ERA5-Land correction with 13 J&K and Ladakh stations](https://doi.org/10.1016/j.pce.2026.104387) | Search snippet only (page blocked); the most useful paper to obtain |
| [Snowfall at Gulmarg and Pahalgam](https://doi.org/10.1016/j.dynatmoce.2017.05.002) | Search snippet only (page blocked); not used |
| [Open-Meteo archive documentation](https://open-meteo.com/en/docs/historical-weather-api) | Opened |
| News reports in the tables | Opened and figures read from the page text, except the Roshan Kashmir Sonamarg figure and the 3-4 Dec "plains" report, which are snippets |
| [Greater Kashmir, 21 Feb 2024](https://m.greaterkashmir.com/article/srinagar-leh-highway-closes-for-traffic-avalanche-warning-issued-for-ganderbal-higher-reaches/280039) (Sonamarg about 5 ft) | Search snippet only; left out of the comparison |

## Re-run
`python -I correct_snowfall.py RAW_DIR` with any folder outside the project for `RAW_DIR`. It downloads, checks, writes the files and prints every before/after amount above. The simulator counts came from a separate one-off run.
