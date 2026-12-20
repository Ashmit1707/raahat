# Raahat | राहत

**Community winter relief for the Kangan–Sonamarg corridor in Kashmir.**

**[Open the live Raahat demo](https://3-6-47-62.sslip.io/)** · [Coordinator sign-in](https://3-6-47-62.sslip.io/#coordinator)

The hosted drill uses shared data. Explore the public pages without an account and use only fictional details. Coordinators need an assigned Amazon Cognito account. The local demo code works only on a local preview.

A shop promised blankets for people stranded by snow. Now it can't deliver. Which groups still need help, and how many blankets should the coordinator ask for?

Raahat brings reports, pledges and deliveries into one English and Hindi web app. In our Sonamarg simulation, a withdrawal leaves **12 blankets uncovered**. Redistributing existing offers cuts the gap to **6**. One more confirmed pledge covers the rest. The coordinator still has to verify each delivery.

[Submission writeup](docs/SUBMISSION.md) · [Demo script](docs/DEMO.md) · [Runbook](docs/RUNBOOK.md) · [Test results](evidence/README.md)

## Which path should I take?

**Immediate danger → Call 112.** The welcome screen opens the phone dialler. Raahat does not dispatch responders. During the demo, show this choice without placing a call. Choose **Continue to Raahat** to enter the winter relief drill.

| Who you are | Where to start | What happens next |
| --- | --- | --- |
| **Resident reporting a need** | Choose **Report by call or SMS**. | Review the group size, location and supplies before submitting a simulated report. Pending reports stay on the device until acknowledged. A correction can update the original count. |
| **Donor offering supplies** | Open a published incident and choose **Make a pledge**. | Check what is still needed. Offer a quantity of blankets, hot meals or warm beds. The pledge appears on the board. The coordinator records delivery separately. |
| **Coordinator managing relief** | Choose **Coordinator** and sign in with Amazon Cognito on the hosted site. | Review **Reports & drafts**, verify counts, choose a hub and publish. Approve allocations and record handoffs. If a donor withdraws, rerun distribution and source the remaining supplies. |

Residents and donors use public pages. Only signed-in coordinators can review private reports, search for suppliers or change the plan.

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

## Run a separate local demo on Windows

Install Node.js 24+, Python 3.12 and [uv](https://docs.astral.sh/uv/). From the repository root in PowerShell, run

```powershell
python setup.py
node start.mjs
```

Open [Raahat](http://127.0.0.1:4188/#welcome) and the [coordinator board](http://127.0.0.1:4188/#coordinator) in separate browser profiles. Use the displayed local demo code `123`. Choose Sonamarg → **Distribution** → **Run distribution** to start with seeded data. Stop with Ctrl+C.

Use fictional data on an isolated laptop with the firewall on. DynamoDB Local has no authentication and may listen beyond loopback. Keep ports private. The app does not dispatch emergency services.

For Chrome tests, live supplier search, simulated multilingual intake and deployment prerequisites, see the [runbook](docs/RUNBOOK.md). Live and telephony modes use a one-time terminal code and can incur charges.

### Local and optional features

- Local runs use DynamoDB Local and a saved supplier directory by default. The shared session has a 390 KB limit. Use `--live` for Amazon Location searches.
- The planner labels its −7 °C assumption when an Open-Meteo forecast is unavailable.
- Coordinator summaries use Amazon Bedrock when enabled. If the request fails, [a configured OpenRouter fallback](infra/README.md#summary-model-and-openrouter-fallback) can try once. The board uses fixed sentences if no summary passes validation.
- Browser call and SMS reports are simulations. The separate Twilio adapter uses Amazon Transcribe, Polly and Bedrock for phone intake. The hosted web drill does not require a phone line.

## Credits

AI coding tools used by the team were **OpenAI Codex** and **Claude**.

- Background adapted by cropping and fading [Sonamarg, winter edition](https://commons.wikimedia.org/w/index.php?curid=182486659) by Humaira Ali. The adaptation retains [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See [other photo credits and licences](web/public/photos/credits.json).
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Weather by [Open-Meteo](https://open-meteo.com/en/terms).
- Built with [React](https://github.com/facebook/react/blob/main/LICENSE), [Vite](https://github.com/vitejs/vite/blob/main/LICENSE), [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js/blob/main/LICENSE.txt), [Lucide](https://lucide.dev/license), [FastAPI](https://github.com/fastapi/fastapi/blob/master/LICENSE) and [Boto3](https://github.com/boto/boto3/blob/develop/LICENSE). See the [web dependency lockfile](web/package-lock.json) and [Python requirements](discovery/requirements.txt).
