# Raahat verification record

## 20 December 2026 · Hosted demo

At 08:47 UTC (14:17 IST), read-only requests to the [public site](https://3-6-47-62.sslip.io/) and its [incident feed](https://3-6-47-62.sslip.io/api/incidents) both returned HTTP 200 over HTTPS. The site identified Caddy as its server. The JSON response included an API Gateway request ID.

| Public check | Observed result |
| --- | --- |
| [Web manifest](https://3-6-47-62.sslip.io/manifest.webmanifest) | Raahat: winter relief, starting at `/#welcome` |
| Incident feed | Sonamarg avalanche, Gund power outage and Kangan roof collapse |
| Deployed web assets | Included the emergency dialler choice, simulated reporting, pledging, coordinator sign-in and Amazon Location search labels |

These checks establish public availability at the time of the test. They did not sign in, submit data, run a supplier search or inspect private AWS resources. The public feed shows unmet quantities and cannot establish whether the coordinator has approved a plan or confirmed deliveries. Check the board before recording.

## 20 December 2026 · Local checks after merging the deployment changes

On `doc-and-demo` with [main revision f89e3ed](https://github.com/ShashGreninja/raahat/commit/f89e3ed2c6ba2da671cf452aa00299b9ad628594), the shared production build passed with 46 precache entries. All 38 web tests and 84 Python tests passed, with three Python warnings. The isolated Chrome drill verified five delivered allocations after reload, rejection of a stale update, and the Sonamarg shortage changing from 12 to 6 to 0. This run used in-memory DynamoDB Local and no paid model or supplier requests.

## 20 December 2026 · Submission rehearsal

Tested application revision [ca1255a](https://github.com/ShashGreninja/raahat/commit/ca1255a) on Windows with Node 24.16.0, Python 3.12.5, Chrome and an isolated in-memory DynamoDB Local instance. The [runbook](../docs/RUNBOOK.md) gives the setup and test commands.

| Check | Observed result |
| --- | --- |
| Shared production build | Passed, 46 precache entries |
| Web tests | 38 passed |
| Discovery and planner tests | 79 passed, three warnings |
| Gund | Two simulated reports, five people, three pledges. All five delivered lines persisted after reload. |
| Kangan | 15 meals split 5 and 10. Checked Hindi explanations at mobile width. A stale write returned the expected HTTP 409 and preserved approval. |
| Sonamarg | Cancelling Shop-3 exposed a gap of 12 blankets. Replanning reduced it to six. A fictional pledge of six closed the gap after replanning. |

The standard Chrome drill deliberately interrupts a directory request to test manual entry. A separate automated browser rehearsal used the live backend setting and the Mumbai region for **one blanket lookup** at the Sonamarg hub. Of ten displayed leads, eight carried the Amazon Location source label. Eight rows had driving-time estimates. The API returned no warnings. After adding the fictional pledge and approving the plan, we marked one allocation delivered.

The live search can incur charges. No business was contacted and no physical delivery was made. The runs used scripted browser input, fixed summaries and the labelled fallback temperature. They did not test a live phone line or hosted deployment. No supplier identities or session credentials are included here.

## Earlier results

18 December 2026 · Integration revision `9aeebcc` · Sonamarg, Ganderbal

### Live Amazon Location checks

At 15:25 UTC (20:55 IST), Raahat queried Amazon Location in Mumbai (`ap-south-1`) through Boto3 1.45.3. All four requests returned HTTP 200. Retries were disabled.

| Search category | Radius | Matching listings | With a contact field | Elapsed |
|---|---:|---:|---:|---:|
| Potential blanket suppliers | 60 km | 30 | 6 | 721 ms |
| Restaurants and meal providers | 10 km | 28 | 9 | 176 ms |
| Potential accommodation | 10 km | 30 | 22 | 175 ms |

Each search was capped at 30 results. The 88 matches may overlap across categories. A contact field can contain a website, email or phone number. The search did not check stock, staffing, heating or willingness to contribute.

One car route matrix from the Sonamarg reference point to the nearest match in each category returned **3 of 3 driving-time estimates** in 1,681 ms, with zero cell errors. These estimates do not establish winter road safety. Timings describe one run only.

The [timestamped results](location-20261218T152512Z.json) preserve request parameters and aggregate counts. The [opt-in check](../discovery/check_location.py) calls the application's nearby search and deduplication functions and issues a bounded route request. It uses the local AWS profile and requires the Boto3 CRT extra for browser-based login. Running it with `--live` can incur charges. No credentials, raw listings or contacts are included.

### Local verification

| Check | Outcome |
|---|---|
| Shared PWA production build | Passed, 50 precached assets |
| [Web tests](web-tests.txt) | 27 passed, 0 failed |
| [FastAPI and discovery tests](api-tests.txt) | 11 passed, 0 failed, 2 dependency warnings |

Earlier browser rehearsal on two independent Chrome profiles used DynamoDB Local. An offline request survived reload, synced after reconnecting, and was published by a coordinator. A pledge cancellation, redistribution and confirmed replacement reduced the blanket shortage from 12 to 6 to 0. This was an exercise with synthetic quantities. It used the local directory. The live AWS checks above were separate.

The December 18 checks did not cover a physical phone, a hosted deployment, supplier outreach or a real delivery.

### Coordinator integration follow-up

The shared production build passed with 50 precached assets. All 27 web tests and [12 API tests](coordinator-api-tests.txt) passed. The in-process test used stubbed Location responses to check coordinator access, source labels, unconfirmed status, the ten-destination limit and the directory fallback. No additional paid queries were made in this follow-up. The December 20 rehearsal above covers the later live search.
