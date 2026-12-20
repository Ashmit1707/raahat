# Raahat | राहत

**[Watch the 2:55 demo](https://youtu.be/pn2wM4U1dU8)** · **[Try Raahat](https://3-6-47-62.sslip.io/)** · [Coordinator sign-in](https://3-6-47-62.sslip.io/#coordinator) · [Verification results](evidence/README.md)

**In a simulated winter relief drill in Sonamarg, Kashmir, Raahat cut a 12-blanket shortage in half before anyone donated another blanket.**

When a shop withdrew its pledge, Raahat found six spare blankets in existing pledges. The coordinator reviewed the revised plan, and a new pledge of six covered the remaining gap. The board tracks deliveries separately so volunteers can see who is still waiting.

![Raahat: winter relief, coordinated](docs/images/raahat-title.png)

Raahat helps residents report winter relief needs, donors pledge supplies and local coordinators track deliveries along NH1 in Kashmir. The app supports English and Hindi. Its planner explains how group size, urgency and cold exposure affect each allocation while respecting confirmed needs and existing commitments.

## Simulation and test results

| Check | Recorded result |
| --- | --- |
| Sonamarg · Blanket shortage | **12 → 6 → 0** after redistribution and a replacement pledge |
| New supply needed | **6 blankets**, 50% of the original gap |
| Kangan · Proportional allocation | Two equally exposed groups of 15 and 30 people received allocations of 5 and 10 meals |
| Concurrent updates | A stale write returned HTTP 409 and preserved the newer approval |
| Gund · Delivery records | All five simulated deliveries remained on the board after a reload |
| Automated tests | **122 passed** (38 web, 84 Python) |

These results come from [local tests and fictional drills](evidence/README.md) on 20 December 2026. The shared demo changes as people use it.

[Product walkthrough](docs/WALKTHROUGH.md) · [AWS architecture](#deployed-aws-architecture) · [Setup and testing](docs/SETUP_AND_TESTING.md)

## Screenshots

| Welcome, with Call 112 first | The distribution plan in Hindi |
| :---: | :---: |
| <img src="docs/images/welcome-phone.jpg" alt="Raahat welcome screen on a phone, with Call 112 and Continue to Raahat" width="300"> | <img src="docs/images/hindi-plan-phone.png" alt="Raahat distribution plan in Hindi on a phone" width="300"> |

**Reports and AI summary.** Three reports in Kashmiri, Hindi and Urdu are grouped into one draft incident, with a summary for the coordinator to check against the calls.

![Draft incident for a power outage in Kullan, with a summary and three reports in different languages](docs/images/reports-summary.jpg)

**Coordinator board.** The map, pledges against need and the proposed distribution, with the reason for each line.

<img src="docs/images/board-plan.jpg" alt="Coordinator board with incident map, pledges against need and the approved distribution plan" width="640">

All screenshots show the fictional relief drill.

## Try it as a judge

1. Open the [coordinator sign-in](https://3-6-47-62.sslip.io/#coordinator) and choose **Sign in securely**.
2. Sign in with:

| | |
| --- | --- |
| Username | `coordinator1` |
| Password | `Winter#12345` |

> [!WARNING]
> These credentials are for hackathon judging and testing only. They may be changed or discontinued at any time. The board is shared, so please use fictional details only.

## Using Raahat

**Immediate danger** — **Call 112** opens the phone dialler. Raahat does not dispatch responders. For the simulation, choose **Continue to Raahat** and use fictional details only. The hosted board is shared.

| Role | Where to start | What happens next |
| --- | --- | --- |
| Resident | **Report by call or SMS** | Review the group size, location and supplies before submitting a simulated report. A pending report stays on the device until the service acknowledges it. |
| Donor | **Make a pledge** on a published incident | Check the shortfall and offer blankets, hot meals or warm beds. The pledge appears on the coordinator board. |
| Coordinator | **Coordinator** → **Sign in securely** | Verify reports, choose a hub and publish the incident. Review allocations, approve the plan and record deliveries. |

Residents and donors can use the public pages without an account. The hosted coordinator board requires an assigned Amazon Cognito account.

### How scarce supplies are divided

The [Python planner](planner/README.md) accounts for group size, exposure, urgency and supplies already assigned. It preserves existing approved and delivered lines from valid offers and caps allocations at confirmed need. The board shows the reasons and temperature assumption for review.

In the Kangan test, two equally exposed groups of 15 and 30 people request one meal each. With 15 meals available, they receive **5 and 10**. A coordinator approves the proposal. A version check rejects a stale plan if someone else has updated the board.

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

The distribution engine draws on these references, among others:

- Sphere Association, [*The Sphere Handbook*](https://globalprotectioncluster.org/sites/default/files/2022-11/sphere-handbook-2018-en.pdf), 4th ed., 2018. Aid in proportion to need, keeping families together and a minimum of one blanket per person.
- Holguín-Veras, Pérez, Jaller, Van Wassenhove and Aros-Vera (2013), [On the appropriate objective function for post-disaster humanitarian logistics models](https://doi.org/10.1016/j.jom.2013.06.002), *Journal of Operations Management* 31(5). Deprivation cost: urgency grows with waiting time.
- Gutjahr and Fischer (2018), [Equity and deprivation costs in humanitarian logistics](https://doi.org/10.1016/j.ejor.2018.03.019), *European Journal of Operational Research* 270(1). Why scarce supplies are shared rather than optimised for the total alone.

- Background adapted by cropping and fading [Sonamarg, winter edition](https://commons.wikimedia.org/w/index.php?curid=182486659) by Humaira Ali. The adaptation retains [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See [other photo credits and licences](web/public/photos/credits.json).
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Weather by [Open-Meteo](https://open-meteo.com/en/terms).
- Built with [React](https://github.com/facebook/react/blob/main/LICENSE), [Vite](https://github.com/vitejs/vite/blob/main/LICENSE), [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js/blob/main/LICENSE.txt), [Lucide](https://lucide.dev/license), [FastAPI](https://github.com/fastapi/fastapi/blob/master/LICENSE) and [Boto3](https://github.com/boto/boto3/blob/develop/LICENSE). See the [web dependency lockfile](web/package-lock.json) and [Python requirements](discovery/requirements.txt).
