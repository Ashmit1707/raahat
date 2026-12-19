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

The default launcher searches the five saved listings in `discovery/providers.json` by supply type and distance from the relief hub. Listings are unverified leads. For optional live searches, sign in with `aws login --profile raahat --remote`, then run `node start.mjs --live`. The backend uses the raahat profile in Mumbai. An expired session or unavailable API leaves directory results available with a warning. Run `python setup.py` once if upgrading a machine without the Boto3 CRT extra.

Only an authenticated coordinator pressing **Check supplier directory** triggers a lookup in the app. Each resource search can issue up to three billable SearchNearby requests and one route matrix with up to ten destinations. No automatic retries. Verify commitments independently before recording pledges.

### Rehearsal

1. Choose **Continue to Raahat**, then **Report by call or SMS**. Simulate a call and an SMS for two distinct groups in the same village with the same incident type. Give each group its own pretend number: a second report from the same number and village updates the first, unless you choose **Report for another group**. No phone number is connected. The request stays in IndexedDB until the service acknowledges it. Reopen the app to resume retries.
2. Open **Reports & drafts** on the coordinator board. Check the grouped reports, choose the hub and publish. Refreshes run every five seconds when the page is visible.
3. Choose **Make a pledge** on the published incident. Pledge blankets, meals or beds. On the board select that incident and open **Distribution** to run the plan, review allocations and approve. The board shows why each group gets its share, what is still short and the temperature used. Without internet it assumes −7 °C and says so.
   To show a shortage: publish two groups of 15 and 30 people who need hot meals, pledge only 15 meals, and run. Both groups get some, 5 and 10. This is demo data.
4. Select Sonamarg, run and approve distribution, then cancel Shop-3. The shortage is 12 blankets. Re-run to bring it to six.
5. Under **Still short**, choose **Check supplier directory**. It lists saved, unverified leads near the hub town. **Record confirmed supply** works independently of search. Listings use area centres and provide no evidence of available stock. Use a separate reference for a confirmed contribution. Add six blankets, re-run, approve and mark delivered.
6. **Reset demo data** clears shared reports, published incidents, pledges and plans for everyone. Approved calls and SMS return to review on the next inbox refresh with their transcripts and saved edits intact. Emergency referrals stay flagged. Browser drafts, receipts and queued items remain on each device. Reset is disabled in the dashboard and API during `--telephony`.

This is a private evaluation build. It does not dispatch emergency services. Use 112 for emergencies or 108 for an ambulance. No external communication is triggered by an offer or request.

### Calls & SMS

Run `python setup.py` again after upgrading. Use Python 3.12 for the local phone adapter, which uses `audioop`. Normal startup still uses `node start.mjs`. The existing cloud stack does not include the intake listener or coordinator intake routes.

**Offline drill.** Run `node start.mjs --simulate-intake` and open the [drill board](http://127.0.0.1:14188/#coordinator) with the new terminal code. The drill replays fictional English, Hindi, mixed-language and SMS turns with scripted extraction results. It needs no network or credentials after setup. Its API runs on 18765 and DynamoDB Local runs in memory on 18766. Stop with Ctrl+C to discard the drill. Keep these ports private too. The drill shares the compiled web directory, so avoid rebuilding while another preview is serving it.

In **Calls & SMS**, inspect the original message, both summaries, language and private number. Compare quantities with the transcript. A checked supply with a blank count means the quantity is unknown. Save partial edits or approve a complete, safe report. Only Gund, Kangan and Sonamarg have mapped coordinates. Leave any other location for review. Never substitute a nearby village without confirmation. Approval creates one ordinary report for existing grouping, hub selection and publication. A referral stays outside allocation. Correct a mistaken emergency classification explicitly and save before approval. Resetting the session does not erase intake records.

**Live setup.** Use an international Twilio number with voice and messaging enabled. Verify Indian two-way SMS support separately. Configure a private AWS profile with short-lived credentials and permission for Transcribe streaming, Polly synthesis and Bedrock inference on the selected profile and destination models. Confirm model access and regional support first. Set the following process environment variables through your shell or secret manager. The launcher does not load a dotenv file.

```text
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=
TELEPHONY_PUBLIC_URL=
AWS_PROFILE=raahat
AWS_REGION=ap-south-1
BEDROCK_REGION=us-east-1
BEDROCK_MODEL_ID=us.amazon.nova-lite-v1:0
```

Twilio [blocks the Stream verb during trial](https://www.twilio.com/docs/usage/trials/try-out-voice). Live audio requires an upgraded account and a compatible number. The browser drill (`npm.cmd --prefix web run drill`) uses the same port as the phone listener for a separate API. Stop that drill before opening the tunnel and close the tunnel before running it again.

1. Start a trusted HTTPS tunnel with WebSocket support to **127.0.0.1:8767 only**, for example `ngrok http 127.0.0.1:8767 --inspect=false`. Disable request inspection, body logging and recording. Set `TELEPHONY_PUBLIC_URL` to its HTTPS origin without a path, and set the number in E.164 format. Keep secrets out of Git, frontend variables and screenshots.
2. Sign in to the profile, for example with `aws login --profile raahat --remote`. Run `node start.mjs --telephony`. The listener checks signatures against the configured origin. Configure Twilio POST webhooks for `/twilio/voice` and `/twilio/sms` on that origin. Voice TwiML connects to `wss://<tunnel-host>/twilio/media`. Update all URLs and restart after a tunnel change.
3. With consenting testers and fictional details, call in English, switch to Hindi, correct a count and hang up early. Try a complete report and an injury scenario separately. Check for a spoken 112/108 referral without dispatch. Send an SMS and check that no reply is sent. Verify drafts on the [private board](http://127.0.0.1:4188/#coordinator). Approve one safe report, publish it and check aggregate demand. Stop the tunnel after rehearsal.

**Data flow.** FastAPI decodes incoming 8 kHz μ-law to PCM for [Transcribe multilingual streaming](https://docs.aws.amazon.com/transcribe/latest/dg/lang-id-stream.html). Nova Lite extracts the transcript into validated fields and English/Hindi summaries. Backend rules select one missing field at a time, retry twice and play predefined [Kajal prompts](https://docs.aws.amazon.com/polly/latest/dg/neural-voices.html). SMS goes directly to extraction. No outbound SMS, callbacks or automatic dispatch. Calls end after five minutes. Short replies, code switching, noise and model errors can produce incorrect or missing facts. Verify every draft. AWS outages may prevent even the greeting or referral. Direct emergencies to 112 or 108 immediately.

**Storage and privacy.** Each CallSid or MessageSid creates one conditional DynamoDB item separate from the 390 KB session. Final transcript segments are saved during calls. Failed or disconnected calls retain available text. Abandoned active records become editable after six minutes on the next scan. Authenticated staff use GET `/coordinator/intake` and POST `/coordinator/intake/{id}/review` or `/approve` with the current revision and facts. Stale writes return 409. Only allocation fields enter shared reports.

The application keeps incoming audio in memory only. Callback metadata disappears from API responses after 24 hours. An inbox read or minute-by-minute local sweep removes expired numbers while running. Stopping the laptop delays deletion. Original text may itself contain a phone number. Transcripts and summaries persist until separately removed. Restrict disk access, encrypt the device, block inbound database traffic and use fictional data until consent, retention, provider logging, deletion and cross-border processing have been reviewed. Never tunnel the dashboard, coordinator API or database.

**Regional routing.** Polly and Transcribe use `AWS_REGION` (Mumbai by default). Bedrock receives full transcripts and SMS text in the US by default. The US Nova Lite profile from N. Virginia can process them in N. Virginia, Ohio or Oregon. Set `BEDROCK_REGION` and `BEDROCK_MODEL_ID` together when changing profiles. Grant invocation access to the profile and its destination models. An active profile alone does not establish runtime access.

**Optional OpenRouter fallback.** Leave `OPENROUTER_FALLBACK_MODEL` unset for AWS-only operation. To opt in, set it to a supported model ID and supply `OPENROUTER_API_KEY` privately in the server environment. Bedrock runs first. Throttling, account verification delays, service outages and network failures can trigger one OpenRouter request per extraction. Ordinary permission denials and malformed output do not trigger fallback. The request includes the transcript or SMS, which can contain personal information, but excludes callback metadata and audio. Review consent, provider locations, charges and [OpenRouter retention settings](https://openrouter.ai/docs/guides/features/zdr) before use. Routing requests ZDR and denies provider data collection. If no eligible endpoint responds, the normal incomplete-report handling applies.

To verify extraction without Twilio, set `$env:AWS_PROFILE='raahat'` in PowerShell and run `discovery\.venv\Scripts\python.exe -X utf8 discovery/check_bedrock.py` from the repository root. This sends two saved fictional Transcribe samples and a Hinglish correction to Bedrock. Up to three Bedrock calls plus optional fallback calls may incur charges. The check prints the provider that returned each result and makes no coordinator writes.

**Costs and availability.** Budget for number rental, inbound call minutes, messaging segments and carrier fees, streaming audio duration, model input/output tokens per turn, Polly characters and any tunnel plan. Prompts are cached per process. Long calls repeat transcript processing. Set spending alerts and provider limits before opening the number. A sleeping laptop, expired login or broken tunnel interrupts intake. Local scans and in-process background tasks suit a small drill. They provide no durable retry queue.

| Current MVP | Future production |
|---|---|
| Laptop FastAPI | AWS ECS Fargate |
| Secure tunnel | Application Load Balancer with TLS and WebSocket support |
| DynamoDB Local | AWS DynamoDB |
| Local AWS credentials | IAM task roles |
| Environment variables for secrets | AWS Secrets Manager |
| Laptop-dependent availability | Always-on hosting |
| Twilio | Twilio or Amazon Connect after evaluation |

For migration, provision private services, expose only signed Twilio routes through the load balancer and protect staff routes with coordinator identity checks. Move storage to encrypted DynamoDB with indexed inbox queries, separate expiring callback items and audited deletion. Replace local credentials, add durable processing and recovery, then test concurrent calls, failover, retention and billing before changing the number's webhooks. Keep question selection and approval independent of the hosting adapter.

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
