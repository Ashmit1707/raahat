# Blanket allocation under scarcity

[Back to Raahat](../README.md) · [Benchmark code](benchmark.py)

Five methods allocated the same 72,730 blankets in 1,000 synthetic incidents involving 6,443 groups. All five used every blanket and passed the stock and demand checks.

## Exposure and fairness

| Method | Outdoor units missing out of 44,589 | Weighted demand unmet | Mean coverage gap | Groups receiving nothing |
| --- | ---: | ---: | ---: | ---: |
| First come, first served | 19,572 (43.89%) | 45.06% | 94.37 pp | 2,503 (38.85%) |
| Largest group first | 20,190 (45.28%) | 45.32% | 95.35 pp | 3,590 (55.72%) |
| Proportional | 19,998 (44.85%) | 45.20% | **9.47 pp** | **11 (0.17%)** |
| Exposure-first greedy | **5,688 (12.76%)** | **34.03%** | 93.99 pp | 2,447 (37.98%) |
| Raahat | 6,844 (15.35%) | 34.47% | 74.59 pp | 1,247 (19.35%) |

Compared with exposure-first greedy, Raahat left 1,156 more outdoor blankets unfilled but reached 1,200 more groups. Proportional allocation gave groups the most similar coverage. Receiving one blanket counts as reaching a group even if many members still need one.

## Waiting time and computation

| Method | Unmet units among 66,882 requested at least 6 hours ago | Mean age of all unmet units | Median planning time |
| --- | ---: | ---: | ---: |
| First come, first served | **13,950 (20.86%)** | **231.9 min** | 0.0015 ms |
| Largest group first | 30,173 (45.11%) | 359.7 min | 0.0020 ms |
| Proportional | 30,481 (45.57%) | 360.1 min | 0.0021 ms |
| Exposure-first greedy | 25,785 (38.55%) | 322.0 min | 0.0021 ms |
| Raahat | 30,671 (45.86%) | 360.6 min | 0.2288 ms |

FIFO filled the most long-standing demand. Raahat left the largest share of that demand unmet in this sample. Each missing blanket inherits its group's report age. We average those ages across all missing blankets. Six hours is the midpoint of the simulated wait range, not a safety threshold. These are snapshots with no subsequent arrivals or delivery clock.

## Reproducing the results

From the repository root, run the [benchmark](benchmark.py) with Python 3.12. It calls the [application planner](../planner/app_plan.py) offline without AWS credentials or external packages.

```sh
python evidence/benchmark.py
```

- **Inputs.** Seed `20261220` generates 1,000 single-hub incidents, each with 3–10 groups of 2–40 people requesting one blanket per person. Stock is 20–90% of demand, rounded down. Exposure is sampled uniformly from outdoors, unheated rooms and heated rooms. Waits range from 1 to 720 minutes, temperatures from −12 to 4 °C and vulnerable counts from zero to one third of each group, rounded down.
- **Baselines.** FIFO fills the oldest request first. Largest-first fills the biggest group first. Exposure-first greedy fills outdoor groups, then unheated rooms, then heated rooms, exhausting each request before moving on. Proportional allocation uses largest remainders. Earlier reports break ties. All methods see the same incidents.
- **Exposure.** Outdoor demand is a transparent proxy for urgency. The weighted measure divides weighted missing blankets by weighted demand, pooled across all cases. We chose weights of 3 outdoors, 2 in unheated rooms and 1 in heated rooms. This rewards prioritizing exposure. These weights are illustrative and have no clinical validation.
- **Coverage gap.** For each incident, subtract the lowest group fulfillment percentage from the highest, then average across incidents. Smaller gaps mean more equal coverage in percentage points (pp), regardless of urgency.
- **Cancellation.** Each method recovered all 10,397 spare blankets across 1,000 separate cancellation checks. Start from a fully approved plan. The first group's supplier withdraws. A second supplier holds spare stock equal to half that group's need, rounded down. All other approvals stay fixed. Only one group needs reassignment, so this checks recovery and preservation of commitments under a simple cancellation.
- **Timing and scope.** One local CPython 3.12.16 run using the unchanged planner from [e152783](https://github.com/ShashGreninja/raahat/commit/e1527831d2b5254ae3bef3a9495f5b9f4cf8bcc6). Raahat builds an explained plan and converts its lines to counts. Baselines return counts directly. Timings vary by machine and exclude cancellation, network and deployment overhead. These simulations do not measure real deliveries, health outcomes, road access, meals or shelter allocation.

## Research behind the planner

| Principle | How Raahat applies it |
| --- | --- |
| [Sphere Handbook (2018)](https://spherestandards.org/handbook-2018/) · Assistance according to need | The [allocation rules](../planner/confirmed.py) cap supplies at confirmed need and keep smaller households together for shelter. |
| [Holguín-Veras et al. (2013)](https://doi.org/10.1016/j.jom.2013.06.002) · Cost of waiting for relief | The [priority calculation](../planner/priority.py) accounts for time since the first report when ordering needs. |
| [Gutjahr and Fischer (2018)](https://doi.org/10.1016/j.ejor.2018.03.019) · Equity and deprivation costs | The benchmark reports both exposure-weighted shortages and differences in coverage so readers can see the trade-off. |

These sources inform the design. The team chose the planner thresholds and benchmark weights.
