## Run the integrated Raahat app on Windows

Use Node 24+, Python 3.12 and uv. From the repository root run the setup once, then start the app.

```powershell
python setup.py
node start.mjs
```

Open [Raahat](http://127.0.0.1:4188/#home) in one browser profile and [the coordinator board](http://127.0.0.1:4188/#coordinator) in a separate profile. Use the one-time password printed in the startup terminal. Keep the terminal open. Ctrl+C stops the services.

The startup script builds the PWA and runs Vite Preview on loopback port 4188, FastAPI on loopback port 8765 and DynamoDB Local on port 8766. Keep Windows Firewall enabled and decline inbound network permissions. DynamoDB Local has no authentication and may listen on all interfaces. Use a trusted, isolated laptop with no sensitive information. Do not expose these ports to the internet.

### Repeat the browser drill

With the integrated demo running and Chrome installed, run `npm.cmd --prefix web run drill` in a second terminal. The script uses the built web app, ports 4191 and 8767, and a temporary table in DynamoDB Local. It submits a call and an SMS from separate browser sessions, publishes the combined incident, pledges three resources, and confirms the five allocations survive a reload.

### Live supplier search

The default launcher uses the public directory only. For optional live searches, sign in with `aws login --profile raahat --remote`, then run `node start.mjs --live`. The backend uses the raahat profile in Mumbai. An expired session or unavailable API leaves directory results available with a warning. Run `python setup.py` once if upgrading a machine without the Boto3 CRT extra.

Only an authenticated coordinator pressing **Find suppliers** triggers a lookup in the app. Each resource search can issue up to three billable SearchNearby requests and one route matrix with up to ten destinations. No automatic retries. Verify commitments independently before recording pledges.

### Rehearsal

1. Choose **Report an incident by call or SMS**. Simulate a call and an SMS for two distinct groups in the same village with the same incident type. Give each group its own pretend number: a second report from the same number and village updates the first, unless you choose **Report for another group**. No phone number is connected. The request stays in IndexedDB until the service acknowledges it. Reopen the app to resume retries.
2. Open **Review calls and SMS** on the coordinator board. Check the grouped reports, choose the hub and publish. Refreshes run every five seconds when the page is visible.
3. Choose **Offer help** on the published incident. Pledge blankets, meals or beds. On the board select that incident and choose **Go to distribution** to run the plan, review allocations and approve. The board shows why each group gets its share, what is still short and the temperature used. Without internet it assumes −7 °C and says so.
   To show a shortage: publish two groups of 15 and 30 people who need hot meals, pledge only 15 meals, and run. Both groups get some, 5 and 10. This is demo data.
4. Select Sonamarg, run and approve distribution, then cancel Shop-3. The shortage is 12 blankets. Re-run to bring it to six.
5. Find suppliers. Listings use area centres and provide no evidence of available stock. Use a separate reference for a confirmed contribution. Add six blankets, re-run, approve and mark delivered.
6. Reset session clears shared changes. Browser drafts, receipts and queued items remain on each device. Clear site data between independent sessions.

This is a private evaluation build. It does not dispatch emergency services. Use 112 for emergencies or 108 for an ambulance. No external communication is triggered by an offer or request.

### Verification and AWS preparation

```powershell
$env:VITE_SHARED='1'
npm.cmd --prefix web run build
node --test web/tests/*.test.mjs
discovery/.venv/Scripts/python.exe -m pytest -q discovery planner
npm.cmd --prefix infra ci
npm.cmd --prefix infra run typecheck
python infra/prepare.py
```

FastAPI serializes a versioned session into one conditional DynamoDB item. This keeps writes atomic for small sessions. The API refuses writes above 390 KB. Before field use, partition the data, introduce retention and abuse controls, review access and audit requirements, and test independent network failures.

The local directory contains links to public listings. Distances are straight-line estimates from the hub area. Amazon Location Places and Routes are enabled in the cloud configuration and in optional local live mode. The AWS package uses a private S3 origin, CloudFront, API Gateway JWT authorisation, Cognito, Lambda, DynamoDB, CloudWatch and IAM. The template does not upload the frontend or create accounts. No cloud services are needed to run locally. The board's distribution asks [Open-Meteo](https://open-meteo.com/en/terms) for the temperature at the hub; its free service is for non-commercial use. Set `RAAHAT_FORECAST=off` to never ask. The planner is in [planner](planner/README.md).

Opening a draft incident shows a summary for the coordinator. With `RAAHAT_LLM=on` Amazon Bedrock (`zai.glm-4.7-flash`) writes it from the merged facts; every number in it is checked, and fixed sentences are shown if it fails. It is off locally by default and on in the AWS template. Nothing it writes is published.

Before any authorised deployment, verify the account and available services, choose Mumbai, configure an actual-cost budget excluding credits, and review the template and IAM policy. Use an AWS CLI temporary profile, never frontend credentials. Set a unique domainPrefix and the HTTPS appUrl with trailing slash for Cognito. After provisioning, build with VITE_SHARED=1 and the Cognito outputs described in [infra](infra/README.md). Upload only web/dist to the private bucket. Keep the local session file off AWS.

---

# Raahat

**Raahat is a mobile-first progressive web app for coordinating community relief during winter disasters in India.** People affected by heavy snowfall, cold waves, or winter road closures can ask for essentials. Nearby residents, shops, hotels, community centres, and NGOs can offer supplies or indoor capacity. An AWS-powered allocation engine combines partial offers and recommends how to cover outstanding needs. A live coordinator dashboard lets a local relief lead review the plan, confirm handoffs, and see what still needs attention.

## Problem and users

When snowfall strands people or cuts off access to supplies, nearby communities may be able to help. Requests and offers often arrive through separate calls and messages, so a coordinator has to work out which reports describe the same group, how much help is available, and whether promised supplies arrived. Raahat gives participants a shared view of what is needed, reserved, and delivered.

- **Affected people** request meals, water, blankets, or space at a staffed indoor shelter. They can submit on behalf of a group and can both request and offer help.
- **Local contributors** list quantities they can spare, a pickup point, and when the offer expires. A contribution can cover part of a request.
- **Local coordinators** at an NGO, community centre, or relief hub review reports, approve allocations, coordinate handoffs, and confirm delivery.
- **Official responders** can participate as relief partners and add stock to the same pool. Reports that require rescue or immediate medical attention are directed to official emergency channels. Community handoffs use coordinator-approved locations.

## Core workflow

1. **Report a need.** A resident or traveller submits a text or voice request with the group size, supplies needed, and a landmark or shared map pin. The app turns the report into an editable request and asks the person to confirm the details. Multiple reports about the same place can suggest a cluster or a possible duplicate for a coordinator to review.
2. **Pool supplies.** Contributors post available stock. A restaurant might offer 20 meals, a shop another 15, and a community centre 12 blankets. The coordinator can also enter stock from a relief organisation.
3. **Allocate and commit.** The allocation engine recommends amounts from several offers for several requests. It considers verified need, cold exposure, supplies already received, waiting time, offer expiry, and whether the handoff can be made. The coordinator reviews the recommendation and commits the allocation. The dashboard shows the reasons and any remaining shortage.
4. **Confirm or reallocate.** The coordinator or recipient confirms how much was actually received. Cancelled or expired commitments release their reserved amounts and reopen the shortfall. The engine proposes a revised plan from the stock still available.

## Product surfaces

| Surface | Primary actions |
|---|---|
| **Request help** | Submit text or voice, confirm request details and location, and check progress. |
| **Offer supplies** | List an item, quantity and availability window, then view the pickup or handoff details. |
| **Coordinator dashboard** | Review locations and possible duplicates, compare needs with available stock, approve allocations, confirm deliveries, and review shortages as they change. |

Use a mobile-first layout with large controls, plain-language status labels, and a list view alongside any map. Support Hindi and English in the demo. When connectivity drops, retain a draft locally and clearly show whether it is still on the device or has reached the server. Show public needs by area or relief hub. Share precise handoff details and contact information only with the people coordinating that delivery.

## AWS architecture

| Component | Responsibility |
|---|---|
| **Amazon Bedrock** | Extract item, quantity, group size, and reported landmark from multilingual text. Flag ambiguous fields for confirmation. |
| **Amazon Transcribe** | Convert voice recordings to text for the same request flow. |
| **AWS Lambda** | Run allocation logic, handle status updates, expire commitments, and recalculate affected shortages. |
| **Amazon DynamoDB** | Store incidents, requests, offers, reservations, and delivery confirmations. Use conditional or transactional writes so concurrent updates cannot reserve the same supplies twice. Make retried submissions and confirmations safe to replay. |
| **AWS AppSync** | Push changes in stock, commitments, and outstanding needs to the live coordinator dashboard. |

Keep allocation rules explicit and explainable. Bedrock extracts what people reported. The allocation engine applies coordinator-defined priorities, and the coordinator approves the plan. Store requested, reserved, and confirmed delivered quantities separately. If 20 blankets are requested, 8 are delivered, and 7 are reserved, the dashboard shows **5 still to source** and **12 still to deliver**.

## Hackathon scope and demo

Lead with **one complete allocation loop** in a simulated snowfall incident on the Kangan–Sonamarg corridor. Use three groups, two supply categories such as blankets and meals, and several offers that each cover only part of a request.

1. Submit a request and confirm the extracted quantities and landmark.
2. Add partial offers from several contributors and approve the proposed distribution.
3. Confirm one delivery and cancel a different pledge.
4. Show the dashboard reopen the exact shortage and recommend another available offer.

Demonstrate the confirmed demand, committed stock, delivered quantities, and unmet need before and after the cancellation. Use fictional participant data and label the incident replay as a simulation.

**Build order.** Get text requests, supply offers, allocation, and delivery confirmation working end to end first. Add voice input once that loop works. A live dial-in number via Twilio or Amazon Connect is an optional intake channel. Ask callers to state a landmark or explicitly share their location. Treat a cluster of calls as a signal for coordinator review. The MVP assumes a local civilian coordinator and runs with community offers. Official inventory and responder participation can be added through the same workflow.

## One-sentence pitch

Raahat helps communities respond to winter disasters by pooling small offers of supplies, coordinating who gets what, and tracking what actually arrived.
