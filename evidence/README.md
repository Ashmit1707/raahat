# Raahat verification record

18 December 2026 · Integration revision `9aeebcc` · Sonamarg, Ganderbal

## Live Amazon Location checks

At 15:25 UTC (20:55 IST), Raahat queried Amazon Location in Mumbai (`ap-south-1`) through Boto3 1.45.3. All four requests returned HTTP 200. Retries were disabled.

| Search category | Radius | Matching listings | With a contact field | Elapsed |
|---|---:|---:|---:|---:|
| Potential blanket suppliers | 60 km | 30 | 6 | 721 ms |
| Restaurants and meal providers | 10 km | 28 | 9 | 176 ms |
| Potential accommodation | 10 km | 30 | 22 | 175 ms |

Each search was capped at 30 results. The 88 matches may overlap across categories. A contact field can contain a website, email or phone number. The search did not check stock, staffing, heating or willingness to contribute.

One car route matrix from the Sonamarg reference point to the nearest match in each category returned **3 of 3 driving-time estimates** in 1,681 ms, with zero cell errors. These estimates do not establish winter road safety. Timings describe one run only.

The [timestamped results](location-20261218T152512Z.json) preserve request parameters and aggregate counts. The [opt-in check](../discovery/check_location.py) calls the application's nearby search and deduplication functions and issues a bounded route request. It uses the local AWS profile and requires the Boto3 CRT extra for browser-based login. Running it with `--live` can incur charges. No credentials, raw listings or contacts are included.

## Local verification

| Check | Outcome |
|---|---|
| Shared PWA production build | Passed, 50 precached assets |
| [Web tests](web-tests.txt) | 27 passed, 0 failed |
| [FastAPI and discovery tests](api-tests.txt) | 11 passed, 0 failed, 2 dependency warnings |

Earlier browser rehearsal on two independent Chrome profiles used DynamoDB Local. An offline request survived reload, synced after reconnecting, and was published by a coordinator. A pledge cancellation, redistribution and confirmed replacement reduced the blanket shortage from 12 to 6 to 0. This was an exercise with synthetic quantities. It used the local directory. The live AWS checks above were separate.

No physical phone test, hosted deployment, supplier outreach or real delivery was performed.

## Coordinator integration follow-up

The shared production build passed with 50 precached assets. All 27 web tests and [12 API tests](coordinator-api-tests.txt) passed. The new in-process test uses stubbed Location responses to check coordinator access, source labels, unconfirmed status, the ten-destination limit and the directory fallback. No additional paid queries were made. A live browser-to-AWS run remains unverified.
