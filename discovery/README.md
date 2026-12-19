# Raahat provider discovery

Run from the discovery directory with Python 3.12.

```powershell
uv venv --python 3.12
uv pip install -r requirements.txt pytest httpx
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m uvicorn main:app --port 8765
```

Open http://127.0.0.1:8765 for the fictional Kangan–Sonamarg replay. Select a hub or enter an approved pin. The browser saves the last search inputs on the device. Expand a result for the match reason and contact details. API schema and interactive requests are at /docs.

## Integration

Send outstanding resource types to `POST /providers/discover` when a shortage opens or reopens.

```json
{"disaster_id":"corridor","location":{"latitude":34.267,"longitude":74.91},"resources":["blankets","meals"]}
```

Read `groups[resource].providers` and check `warnings` for incomplete searches. Each group searches 10, 30 and 60 km until five candidates appear. Exact IDs or matching normalized names within 100 m merge within each group. Up to 20 candidates enter routing. The top ten favor listed capabilities, then estimated driving time from the hub, then straight-line distance. Distances shown in the UI are straight-line. Verify roads, staffing, heat and capacity separately. Only a subsequent confirmed offer can contribute supply to allocation. Emergency cases go to official responders.

## Live configuration

Set RAAHAT_MODE=live and provide RAAHAT_PASSWORD through the environment. Use Basic authentication with username coordinator over HTTPS outside localhost. Set RAAHAT_DIRECTORY to a private JSON file shaped like simulation.json with unique IDs, approved contact details and optional ISO updated_at. Omit it for Amazon-only searches. Use opt-in residents and approved meeting points. Keep private directories outside Git.

Use the AWS credential chain with permission for geo-places:SearchNearby and geo-routes:CalculateRouteMatrix. AWS_REGION defaults to ap-south-1. Opening the page triggers a search. Live queries may incur charges. Places contacts use SingleUse and results are served with no-store. Lambda entry point is main.handler with this directory and its dependencies packaged at the function root.

## Research behind the design

- [Disaster resource matching](https://arxiv.org/abs/2007.09368) motivates matching by need and location. The radius thresholds and ranking are demo heuristics.
- [Nepal shelter mapping validation](https://wrap.warwick.ac.uk/id/eprint/78701/1/WRAP_Nepal_Earthquake.pdf) found rapid changes in camp occupancy. Retrieval time and provider update time have distinct meanings.
- [Colorado flood interviews](https://hazards.colorado.edu/quick-response-report/an-empirical-investigation-of-the-material-convergence-problem) support targeting specific shortages to reduce unsuitable donations.
- [Humanitarian supplier selection](https://doi.org/10.1016/j.omega.2018.10.011) motivates keeping a regional directory alongside public listings.
