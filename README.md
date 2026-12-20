# Raahat | राहत

**Community winter relief for the Kangan–Sonamarg corridor in Kashmir.**

A shop promised blankets for people stranded by snow. Now it can't deliver. Which groups still need help, and how many blankets should the coordinator ask for?

Raahat brings reports, pledges and deliveries into one English and Hindi web app. In our Sonamarg simulation, a withdrawal leaves **12 blankets uncovered**. Redistributing existing offers cuts the gap to **6**. One more confirmed pledge covers the rest. The coordinator still has to verify each delivery.

[Submission writeup](docs/SUBMISSION.md) · [Demo script](docs/DEMO.md) · [Runbook](docs/RUNBOOK.md) · [Test results](evidence/README.md)

## Follow a request

1. **Report a need.** A resident describes the group, exposure and supplies needed. The browser simulates a call or SMS. A queued report stays on the device until the service acknowledges it.
2. **Review the incident.** A coordinator checks drafts and the map. A correction from the same caller for the same group updates demand. The coordinator verifies quantities and publishes the incident at a relief hub.
3. **Pool supplies.** Contributors pledge blankets, hot meals or warm beds against the published incident. Private intake details stay on the coordinator side.
4. **Allocate and follow up.** Review the proposed split, approve it and record each handoff. If a pledge falls through, rerun distribution and search for suppliers only for the remaining gap.

### How scarce supplies are divided

The [Python planner](planner/README.md) accounts for group size, exposure, urgency and supplies already assigned. It preserves existing approved and delivered lines from valid offers and caps allocations at confirmed need. The board shows the reasons and temperature assumption for review.

In the Kangan test, two equally exposed groups of 15 and 30 people request one meal each. With 15 meals available, they receive **5 and 10**. A coordinator approves the proposal. A version check rejects a stale plan if someone else has updated the board.

## Run the demo on Windows

Install Node.js 24+, Python 3.12 and [uv](https://docs.astral.sh/uv/). From the repository root in PowerShell, run

```powershell
python setup.py
node start.mjs
```

Open [Raahat](http://127.0.0.1:4188/#welcome) and the [coordinator board](http://127.0.0.1:4188/#coordinator) in separate browser profiles. Use the displayed local demo code `123`. Choose Sonamarg → **Distribution** → **Run distribution** to start with seeded data. Stop with Ctrl+C.

Use fictional data on an isolated laptop with the firewall on. DynamoDB Local has no authentication and may listen beyond loopback. Keep ports private. The app does not dispatch emergency services.

For Chrome tests, live supplier search, simulated multilingual intake and deployment prerequisites, see the [runbook](docs/RUNBOOK.md). Live and telephony modes use a one-time terminal code and can incur charges.

## Architecture and AWS usage

```mermaid
flowchart LR
  P[Public PWA] --> A[FastAPI]
  C[Coordinator board] --> A
  A <--> D[(DynamoDB Local)]
  A <--> R[Python planner]
  A -. Supplier lookup .-> L[Amazon Location]
  A -. Draft summary .-> B[Amazon Bedrock]
  T[Twilio adapter] -. Reviewed intake .-> D
  T -. Voice .-> V[Amazon Transcribe and Polly]
  T -. Extraction .-> B
```

Solid lines show the local workflow. Dashed lines show optional integrations.

| Component | Role and limits |
| --- | --- |
| DynamoDB Local | Stores a versioned shared session with conditional writes. Visible boards poll every five seconds. The session has a 390 KB limit. |
| Amazon Location | Live mode searches Places and requests route estimates near the hub. The default directory uses saved listings. A listing cannot establish stock or winter road access. |
| Amazon Bedrock | Optional draft summaries use checked counts and a deterministic fallback. The separate phone adapter extracts structured needs from transcripts and SMS. Staff review the results. |
| Amazon Transcribe and Polly | The optional Twilio adapter streams speech to Transcribe and plays synthesized prompts. Browser simulations use no phone line. |
| [AWS infrastructure](infra/README.md) | Templates cover hosting, Cognito, API Gateway, Lambda and DynamoDB. This submission runs locally. The phone listener is separate. |

The incident map uses MapLibre with Amazon Location when configured and OpenStreetMap otherwise. The planner can use Open-Meteo temperatures and labels its −7 °C fallback. Map tiles and live searches require connectivity.

## Credits

AI coding tools used by the team were **OpenAI Codex** and **Claude**.

- Background adapted by cropping and fading [Sonamarg, winter edition](https://commons.wikimedia.org/w/index.php?curid=182486659) by Humaira Ali. The adaptation retains [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See [other photo credits and licences](web/public/photos/credits.json).
- Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Weather by [Open-Meteo](https://open-meteo.com/en/terms).
- Built with [React](https://github.com/facebook/react/blob/main/LICENSE), [Vite](https://github.com/vitejs/vite/blob/main/LICENSE), [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js/blob/main/LICENSE.txt), [Lucide](https://lucide.dev/license), [FastAPI](https://github.com/fastapi/fastapi/blob/master/LICENSE) and [Boto3](https://github.com/boto/boto3/blob/develop/LICENSE). See the [web dependency lockfile](web/package-lock.json) and [Python requirements](discovery/requirements.txt).
