# Planner

Plans one incident from groups, pledges and the lines already approved. Plain Python: no packages, database or network.

These files are copied unchanged from `engine/` on the `distribution-engine` branch, plus `app_plan.py` and `confirmed.py`. Only `suggestion()` in `discovery/service.py` uses them. To run the planner in a Lambda of its own, change that one function: everything `suggest()` takes and returns is plain JSON.

- `app_plan.py`: the app's field names in and out. Start here.
- `confirmed.py`: never more than the coordinator confirmed; approved and delivered lines stay.

Tests: `python -m pytest -q planner`
