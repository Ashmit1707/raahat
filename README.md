<h1 align="center">Raahat · राहत</h1>

<p align="center">
  <strong>Winter relief along NH1 in Kashmir</strong><br>
  When a shop cancels a pledge, which families are still waiting?<br>
  Raahat helps coordinators find spare supplies, revise the plan and track each delivery.
</p>

<p align="center">
  <strong><a href="https://youtu.be/pn2wM4U1dU8">Watch the 2:55 demo</a></strong> &nbsp;·&nbsp;
  <strong><a href="https://3-6-47-62.sslip.io/">Open Raahat</a></strong> &nbsp;·&nbsp;
  <a href="#try-it-as-a-judge">Judge sign-in</a> &nbsp;·&nbsp;
  <a href="#deployed-aws-architecture">AWS architecture</a> &nbsp;·&nbsp;
  <a href="#run-locally-on-windows">Run locally</a>
</p>

<p align="center">
  <a href="#deployed-aws-architecture"><img alt="AWS Mumbai region" src="https://img.shields.io/badge/AWS-ap--south--1-ED962F"></a>
  <img alt="Installable progressive web app" src="https://img.shields.io/badge/PWA-installable-17636B">
  <img alt="English and Hindi" src="https://img.shields.io/badge/languages-English%20%2B%20Hindi-42648E">
  <a href="evidence/README.md"><img alt="122 tests passed in the recorded local run" src="https://img.shields.io/badge/local%20tests-122%20passed-23845B"></a>
</p>

> Built for [AWS Winter Hacks](https://www.wemakedevs.org/aws/winter). The shared demo uses fictional incidents and simulated calls and texts. Use fictional details only. **Call 112** opens your phone dialler for real emergencies. Raahat does not dispatch responders.

## How six new blankets closed a gap of twelve

In the Sonamarg drill, volunteers had a plan for all 18 blankets. Then one shop withdrew its pledge of 12. Before asking donors for more, the coordinator ran the planner again.

| Blankets still needed | What changed |
| ---: | --- |
| **12** | The cancellation left 12 blankets in the approved plan without a supplier. |
| **6** | Raahat found six spare blankets in existing pledges and proposed where to send them. |
| **0** | A second shop confirmed six blankets. The coordinator reviewed and approved the revised plan. |

**The coordinator needed half as many new blankets as the original gap suggested.** The board keeps each handoff open until someone records delivery.

[Follow the Sonamarg walkthrough](docs/WALKTHROUGH.md) · [See the recorded results](evidence/README.md)

## Using Raahat

| Role | Where to start | What happens next |
| --- | --- | --- |
| Resident | **Report by call or SMS** | Review the group size, location and supplies before submitting a simulated report. A pending report stays on the device until the service acknowledges it. |
| Donor | **Make a pledge** on a published incident | Check the shortfall and offer blankets, hot meals or warm beds. The pledge appears on the coordinator board. |
| Coordinator | **Coordinator** → **Sign in securely** | Verify reports, choose a hub and publish the incident. Review allocations, approve the plan and record deliveries. |

Residents and donors can use the public pages without an account. The hosted coordinator board requires an assigned Amazon Cognito account.

## Try it as a judge

Open the [public demo](https://3-6-47-62.sslip.io/) and choose **Continue to Raahat** to explore the resident and donor views. For the coordinator view, open [coordinator sign-in](https://3-6-47-62.sslip.io/#coordinator) and choose **Sign in securely**.

<details>
<summary><strong>Show shared coordinator demo credentials</strong></summary>

| Field | Demo account |
| --- | --- |
| Username | `coordinator1` |
| Password | `Winter#12345` |

> [!WARNING]
> These credentials are for hackathon judging and testing only. They may be changed or discontinued at any time. The board is shared, so please use fictional details only.

</details>

The shared board changes as people use it. To reproduce the cancellation from a clean starting point, [run the browser drill locally](docs/SETUP_AND_TESTING.md#repeat-the-browser-drill).

## How the planner handles scarce supplies

The [Python planner](planner/README.md) weighs group size, cold exposure, urgency and supplies already assigned. It preserves approved and delivered allocations from valid offers and caps each group's share at its confirmed need. Coordinators can review the reasoning and temperature assumption before approving a plan.

**Kangan drill.** Two equally exposed groups of 15 and 30 people need one meal per person. A kitchen offers 15 meals. The planner proposes **5 for the first group and 10 for the second**, covering one third of each group's need.

## Benchmark · 1,000 simulated blanket shortages

**Raahat left 15.35% of outdoor blanket requests unmet, compared with 44.85% under proportional allocation.** Across the same 44,589 blankets requested by outdoor groups, that meant 13,154 fewer unfilled requests. The trade-off was a wider gap in coverage between groups.

| Allocation method | Outdoor demand unmet | Exposure-weighted demand unmet | Mean coverage gap | Median local time |
| --- | ---: | ---: | ---: | ---: |
| First come, first served | 43.89% | 45.06% | 94.37 pp | 0.0019 ms |
| Largest group first | 45.28% | 45.32% | 95.35 pp | 0.0019 ms |
| Proportional | 44.85% | 45.20% | **9.47 pp** | 0.0020 ms |
| **Raahat** | **15.35%** | **34.47%** | 74.59 pp | 0.2282 ms |

All four methods allocated **72,730 of 72,730** available blankets. In a separate cancellation check for each scenario, all four reassigned **10,397 of 10,397** spare blankets. No checked allocation exceeded stock or confirmed demand. The difference was **who received the blankets**.

<details>
<summary><strong>How to reproduce the comparison and interpret the metrics</strong></summary>

Run from the repository root with Python 3.12. The [benchmark](evidence/benchmark.py) uses the [application planner](planner/app_plan.py) offline, without AWS credentials or external packages.

```sh
python evidence/benchmark.py
```

- **Inputs.** Seed `20261220` generates 1,000 single-hub incidents, each with 3–10 groups of 2–40 people requesting one blanket per person. Stock is 20–90% of demand, rounded down. Exposure is sampled uniformly from outdoors, unheated rooms and heated rooms. Waits range from 1 to 720 minutes, temperatures from −12 to 4 °C and vulnerable counts from zero to one third of each group, rounded down.
- **Baselines.** Arrival order and largest-first fill one group at a time. Proportional allocation uses largest remainders. Earlier reports break ties. All methods receive the same cases. Only Raahat uses cold exposure in its decisions.
- **Exposure.** Outdoor demand is a transparent proxy for urgency. The weighted measure divides weighted missing blankets by weighted demand, pooled across all cases. We chose weights of 3 outdoors, 2 in unheated rooms and 1 in heated rooms. This rewards prioritizing exposure. These weights are illustrative and have no clinical validation.
- **Coverage gap.** For each incident, subtract the lowest group fulfillment percentage from the highest, then average across incidents. Smaller gaps mean more equal coverage in percentage points (pp), regardless of urgency.
- **Cancellation.** Start from a fully approved plan. The first group's supplier withdraws. A second supplier holds spare stock equal to half that group's need, rounded down. All other approvals stay fixed. Only one group needs reassignment, so this checks recovery and preservation of commitments under a simple cancellation.
- **Timing and scope.** One local CPython 3.12.16 run against [revision e421294](https://github.com/ShashGreninja/raahat/commit/e4212948ca7c211fd9d23d1775b5ec9217a80680). Raahat builds an explained plan and converts its lines to counts. Baselines return counts directly. Timings vary by machine and exclude cancellation, network and deployment overhead. These simulations do not measure real deliveries, health outcomes, road access, meals or shelter allocation.

</details>

### Research behind the planner

| Principle | How Raahat applies it |
| --- | --- |
| [Sphere Handbook (2018)](https://spherestandards.org/handbook-2018/) · Assistance according to need | The [allocation rules](planner/confirmed.py) cap supplies at confirmed need and keep smaller households together for shelter. |
| [Holguín-Veras et al. (2013)](https://doi.org/10.1016/j.jom.2013.06.002) · Cost of waiting for relief | The [priority calculation](planner/priority.py) accounts for time since the first report when ordering needs. |
| [Gutjahr and Fischer (2018)](https://doi.org/10.1016/j.ejor.2018.03.019) · Equity and deprivation costs | The benchmark reports both exposure-weighted shortages and differences in coverage so readers can see the trade-off. |

These sources inform the design. The team chose the planner thresholds and benchmark weights.

## Simulation and test results

[Local verification on 20 December 2026](evidence/README.md) included an isolated Chrome drill with DynamoDB Local.

| Check | Recorded result |
| --- | --- |
| Automated tests | **122 passed** across 38 web tests and 84 Python tests |
| Sonamarg · Cancellation | Blanket shortage fell from **12 → 6 → 0** |
| Kangan · Concurrent edits | A stale update returned HTTP 409 and left the newer approval intact |
| Gund · Delivery records | All five simulated deliveries remained on the board after a reload |

## Screenshots

<p align="center">
  <img src="docs/images/screens-phones.jpg" alt="Two phones: the Raahat welcome screen with Call 112 first, and the distribution plan in Hindi" width="760">
</p>

### Coordinator board

The map, pledges against need and the approved distribution for the Sonamarg drill, with the reason for each line.

<p align="center">
  <img src="docs/images/board-plan.jpg" alt="Coordinator board with incident map, pledges against need and the approved distribution plan" width="760">
</p>

### Reports and AI summary

Three reports in Kashmiri, Hindi and Urdu are grouped into one draft incident, with a summary for the coordinator to check against the calls.

<p align="center">
  <img src="docs/images/reports-summary.jpg" alt="Draft incident for a power outage in Kullan, with a summary and three reports in different languages" width="760">
</p>

## Deployed AWS architecture

[![Raahat role paths, web hosting, API, storage and shortage recovery](docs/architecture.svg)](docs/architecture.svg)

[Download the interactive SVG](docs/architecture.svg?raw=1) and open it in a browser. Select a step to explore the people, hosting, relief service, allocation rules or delivery outcomes. Choose **Overview** to return. GitHub’s embedded preview shows the overview.

| What happens | AWS services in the deployed app |
| --- | --- |
| A visitor opens Raahat | **Amazon S3** stores the web build privately. **Amazon EC2** syncs it every minute. An **Elastic IP** gives the host a stable address. Caddy serves HTTPS and forwards API requests. |
| A coordinator signs in | **Amazon Cognito** handles sign-in. **Amazon API Gateway** checks tokens on protected routes. The backend checks membership in the coordinators group. |
| A report or pledge arrives | **AWS Lambda** runs the Python relief service and planner. **AWS Secrets Manager** supplies the key for matching repeat callers without using their phone numbers as group identifiers. |
| Coordinators update a plan | **Amazon DynamoDB** checks the saved version so a stale plan cannot overwrite a newer approval. The visible board polls every five seconds. |
| A pledge falls through | **Amazon Location Service** searches near the hub and estimates driving times. Staff verify stock and road access before recording replacement supply. |
| The team operates the app | **AWS IAM** grants permissions to EC2 and Lambda. **Amazon CloudWatch** collects Lambda logs and raises an alarm on function errors. |

See the configuration for [EC2 hosting](infra/ec2-host.ts) and the [relief API](infra/relief.ts). The hosted drill uses fictional incidents. MapLibre uses Amazon Location when configured and OpenStreetMap otherwise.

## Run locally on Windows

Install Node.js 24+, Python 3.12 and [uv](https://docs.astral.sh/uv/). From the repository root in PowerShell, run

```powershell
python setup.py
node start.mjs
```

Open [Raahat](http://127.0.0.1:4188/#welcome) and the [coordinator board](http://127.0.0.1:4188/#coordinator) in separate browser profiles. Use the displayed local demo code `123`. Choose Sonamarg → **Distribution** → **Run distribution** to start with seeded data. Stop with Ctrl+C.

Use fictional data on an isolated laptop with the firewall on. DynamoDB Local has no authentication and may listen beyond loopback. Keep ports private. The app does not dispatch emergency services.

For Chrome tests, live supplier search, simulated multilingual intake and deployment prerequisites, see the [setup and testing guide](docs/SETUP_AND_TESTING.md). Live and telephony modes use a one-time terminal code and can incur charges.

### Local and optional features

- Local runs use DynamoDB Local and a saved supplier directory by default. The shared session has a 390 KB limit. Use `--live` for Amazon Location searches.
- The planner labels its −7 °C assumption when an Open-Meteo forecast is unavailable.
- Coordinator summaries use Amazon Bedrock when enabled. If the request fails, [a configured OpenRouter fallback](infra/README.md#summary-model-and-openrouter-fallback) can try once. The board uses fixed sentences if no summary passes validation.
- Browser call and SMS reports are simulations. The separate Twilio adapter uses Amazon Transcribe, Polly and Bedrock for phone intake. The hosted web drill does not require a phone line.

## Credits

We used **OpenAI Codex** and **Claude** for coding assistance.

### Research references

- Sphere Association, [*The Sphere Handbook*](https://spherestandards.org/handbook-2018/), 4th ed., 2018.
- Holguín-Veras, Pérez, Jaller, Van Wassenhove and Aros-Vera (2013), [On the appropriate objective function for post-disaster humanitarian logistics models](https://doi.org/10.1016/j.jom.2013.06.002), *Journal of Operations Management* 31(5). Deprivation cost: urgency grows with waiting time.
- Gutjahr and Fischer (2018), [Equity and deprivation costs in humanitarian logistics](https://doi.org/10.1016/j.ejor.2018.03.019), *European Journal of Operational Research* 270(1). Why scarce supplies are shared rather than optimised for the total alone.

### Photography, data and software

- Background adapted by cropping and fading [Sonamarg, winter edition](https://commons.wikimedia.org/w/index.php?curid=182486659) by Humaira Ali. The adaptation retains [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See [other photo credits and licences](web/public/photos/credits.json).
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Weather by [Open-Meteo](https://open-meteo.com/en/terms).
- Built with [React](https://github.com/facebook/react/blob/main/LICENSE), [Vite](https://github.com/vitejs/vite/blob/main/LICENSE), [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js/blob/main/LICENSE.txt), [Lucide](https://lucide.dev/license), [FastAPI](https://github.com/fastapi/fastapi/blob/master/LICENSE) and [Boto3](https://github.com/boto/boto3/blob/develop/LICENSE). See the [web dependency lockfile](web/package-lock.json) and [Python requirements](discovery/requirements.txt).
