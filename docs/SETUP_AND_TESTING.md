# Raahat setup and testing

## Hosted demo

Open [Raahat](https://3-6-47-62.sslip.io/) in a browser. Choose **Continue to Raahat** to report a fictional need or pledge supplies. For staff access, open the [coordinator board](https://3-6-47-62.sslip.io/#coordinator), choose **Sign in securely** and use an assigned Cognito account. The hosted demo requires no local setup or AWS CLI.

Reports, pledges and plans are shared across browsers. The [walkthrough](WALKTHROUGH.md) explains the three sample incidents. For repeatable tests, use a local session.

## Local setup on Windows

Use Node 24+, Python 3.12 and uv. From the repository root run the setup once, then start the app.

```powershell
python setup.py
node start.mjs
```

Open [Raahat](http://127.0.0.1:4188/#welcome) in one browser profile and [the coordinator board](http://127.0.0.1:4188/#coordinator) in a separate profile. Use the displayed demo code (123) locally. Live and telephony modes use a one-time terminal code. Keep the terminal open. Ctrl+C stops the services.

The startup script builds the PWA and runs Vite Preview on loopback port 4188, FastAPI on loopback port 8765 and DynamoDB Local on port 8766. Keep Windows Firewall enabled and decline inbound network permissions. DynamoDB Local has no authentication and may listen on all interfaces. Use a trusted, isolated laptop with no sensitive information. Do not expose these ports to the internet.

## Repeat the browser drill

With the integrated demo running and Chrome installed, run `npm.cmd --prefix web run drill` in a second terminal. The script uses the built web app, ports 4191 and 8767, and a temporary table in DynamoDB Local. It submits a call and an SMS from separate browser sessions, publishes the combined incident, pledges three resources, and confirms the five allocations survive a reload.

## Live supplier search

The default launcher searches the five saved listings in `discovery/providers.json` by supply type and distance from the relief hub. Listings are unverified leads. For optional live searches, sign in with `aws login --profile raahat --remote`, then run `node start.mjs --live`. The backend uses the raahat profile in Mumbai. An expired session or unavailable API leaves directory results available with a warning. Run `python setup.py` once if upgrading a machine without the Boto3 CRT extra.

Only an authenticated coordinator pressing **Search Amazon Location** in live mode or **Check supplier directory** in directory mode triggers a lookup in the app. Each resource search can issue up to three billable SearchNearby requests and one route matrix with up to ten destinations. No automatic retries. Verify commitments independently before recording pledges.

## Verify the local relief workflow

1. Choose **Continue to Raahat**, then **Report by call or SMS**. Simulate a call and an SMS for two distinct groups in the same village with the same incident type. Give each group its own pretend number: a second report from the same number and village updates the first, unless you choose **Report for another group**. No phone number is connected. The request stays in IndexedDB until the service acknowledges it. Reopen the app to resume retries.
2. Open **Reports & drafts** on the coordinator board. Check the grouped reports, choose the hub and publish. Refreshes run every five seconds when the page is visible.
3. Choose **Make a pledge** on the published incident. Pledge blankets, meals or beds. On the board select that incident and open **Distribution** to run the plan, review allocations and approve. The board shows why each group gets its share, what is still short and the temperature used. Without internet it assumes −7 °C and says so.
   For a shortage example, give two equally exposed groups of 15 and 30 people a combined supply of 15 meals. The expected split is 5 and 10.
4. Select Sonamarg, run and approve distribution, then cancel Shop-3. The shortage is 12 blankets. Re-run to bring it to six.
5. Under **Still short**, choose **Search Amazon Location** on the hosted site or in local live mode. The default local preview offers **Check supplier directory** for saved listings. Treat all results as leads. **Record confirmed supply** works independently of search. Use a separate fictional reference for a confirmed contribution. Add six blankets, re-run, approve and mark delivered.
6. **Reset demo data** clears shared reports, published incidents, pledges and plans for everyone. Approved calls and SMS return to review on the next inbox refresh with their transcripts and saved edits intact. Emergency referrals stay flagged. Browser drafts, receipts and queued items remain on each device. Reset is disabled in the dashboard and API during `--telephony`.

This build is for local evaluation. It does not dispatch emergency services. Use 112 for emergencies or 108 for an ambulance. No external communication is triggered by an offer or request.

## Calls & SMS

Run `python setup.py` again after upgrading. Use Python 3.12 for the local phone adapter, which uses `audioop`. Normal startup still uses `node start.mjs`. The existing cloud stack does not include the intake listener or coordinator intake routes.

**Offline drill.** Run `node start.mjs --simulate-intake` and open the [drill board](http://127.0.0.1:14188/#coordinator) with the local demo code. The drill replays fictional English, Hindi, mixed-language and SMS turns with scripted extraction results. It uses scripted turns without AWS credentials after setup. Its API runs on 18765 and DynamoDB Local runs in memory on 18766. Stop with Ctrl+C to discard the drill. Keep these ports private too. The drill shares the compiled web directory, so avoid rebuilding while another preview is serving it.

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

**Deployment boundary.** The optional Twilio listener runs separately from the deployed web app. For hosted phone intake, the adapter would still need a durable worker, signed webhook handling, retention controls and recovery testing. See the [deployed web architecture](../README.md#deployed-aws-architecture) for the services already in use.

## Verification and AWS preparation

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

The local directory contains links to public listings. Distances are straight-line estimates from the hub area. Amazon Location Places and Routes are enabled in the cloud configuration and in optional local live mode. The deployed EC2 host syncs the private S3 bucket and forwards API requests to API Gateway. CloudFront is an alternative hosting option. Local runs require no AWS account. The board's distribution asks [Open-Meteo](https://open-meteo.com/en/terms) for the temperature at the hub; its free service is for non-commercial use. Set `RAAHAT_FORECAST=off` to never ask. The planner is in [planner](../planner/README.md).

Opening a draft incident shows a private summary for the coordinator. Model summaries are off locally by default and enabled in the AWS template with `RAAHAT_LLM=on`. Amazon Bedrock receives the merged incident facts first. If the request fails and a fallback model and key are configured, Lambda sends those facts once to OpenRouter. See [summary configuration](../infra/README.md#summary-model-and-openrouter-fallback) for the Secrets Manager setup. The board uses fixed sentences if no model responds or the result fails number or format checks. Nothing in the summary is published automatically.

For changes to the deployed site, follow the [hosting instructions](../infra/README.md#deploy-the-relief-service-and-host-the-pwa) and retain the EC2 hosting mode. Build with VITE_SHARED=1 and the Cognito outputs. Upload only web/dist to the private bucket. Keep the local session file off AWS.
