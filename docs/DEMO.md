# Raahat recording guide · 2 min 45 s

**Team handoff.** Pick a recorder and one person to submit. The recorder delivers the final video and a tested YouTube link. The submitter checks the public repository and [writeup](SUBMISSION.md), then completes the form once for the team.

**Story to capture** — A shop withdraws a pledge. The coordinator cuts the blanket shortage from **12 → 6 → 0** and records a delivery. Keep the AWS search and its source labels in the cut.

[Before pressing record](#before-pressing-record) · [Timed script](#shots-and-narration) · [Troubleshooting](#troubleshooting) · [Final handoff](#before-submitting)

## Record the hosted demo

Open [Raahat](https://3-6-47-62.sslip.io/) and [the coordinator board](https://3-6-47-62.sslip.io/#coordinator) in separate profiles. No terminal or AWS CLI is needed. On the welcome screen, show **Call 112** without activating it, then choose **Continue to Raahat**.

The board is shared. Coordinate a recording window with your team and use fictional details only. For repeat takes or a board that already has activity on the target incidents, use the [isolated local setup](#isolated-local-take). Never reset the shared board for a retake.

## Before pressing record

- [ ] Sign in off camera on the [coordinator board](https://3-6-47-62.sslip.io/#coordinator) via **Sign in securely** with your assigned Cognito account. Confirm Sonamarg has no plan yet, Shop-3 is active, and no previous Gund road closure reports will mix with your take.
- [ ] Open [Raahat](https://3-6-47-62.sslip.io/) in separate clean browser profiles for the two reporters and three contributors. Residents and donors do not need accounts.
- [ ] Pre-fill both reports from the table below. Stop before submitting. Keep the welcome page open in a contributor window for the opening shot.
- [ ] Enable Do Not Disturb. Hide bookmarks, personal tabs, profile names and autofill. Capture only the app window. Keep credentials, phone fields and supplier contacts out of frame. Leave map and photo credits visible.
- [ ] Record **10 seconds** of English narration while switching windows. Play it back with headphones. Check the microphone, cursor, cropped edges and readable Hindi text. Try 1080p at 30 fps. If capture stays on the first window, record each role separately.
- [ ] Read the quoted lines once with a stopwatch. Aim for **2:45** including pauses. Cut typing and polling delays. Leave time to read each shortage count.

Pre-fill these fictional reports via **Continue to Raahat → Report by call or SMS**. Use two different pretend numbers. Choose Gund, road closure and outdoors for both.

| Channel | People | Vulnerable | Blankets | Hot meals | Warm beds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Call | 3 | 1 | 3 | 3 | 0 |
| SMS | 2 | 0 | 2 | 2 | 2 |

## Shots and narration

### 0:00–0:15 · The problem

Show the welcome page, then the incident map. Capture the map before publishing Gund so incidents in the same town don't overlap. Add the caption **Kashmir winter relief simulation · Fictional reports, pledges and deliveries**.

> For emergencies, Raahat opens the 112 dialler. In this relief drill, snow blocks the road above Sonamarg. A blanket donor cancels. How many replacements do volunteers need?

### 0:15–0:40 · Report

Briefly switch to Hindi and back. Show **Review request**, submit both reports, and hold on the service acknowledgement.

> First, here’s how people get counted. In Gund, three people outdoors need blankets and food. Another two need warm beds as well. We're simulating a call and a text. People can review the details in Hindi or English. The app keeps a pending report on the device until the service acknowledges it.

### 0:40–1:00 · Verify

Open **Reports & drafts** and expand the Gund road closure. Show two reports and five people. Choose **Create incident**, name it “Verified Gund road closure”, verify the hub and adjust the first group's blankets from three to four for this simulated follow-up. Choose **Confirm and publish**.

> Only the coordinator can review both reports. Five people in two groups need help. During a follow-up, the first group confirms they need an extra blanket. We publish the corrected totals for donors to see.

### 1:00–1:25 · Allocate

Show **Make a pledge** for six blankets. Cut to pledges of five meals and two warm beds from two other contributors. Open **Distribution → Run distribution**. Zoom in on the split, approve, mark each line delivered and reload.

> Donors open the published incident and pledge what they can spare. The planner splits blankets four and two, and meals three and two. The coordinator checks the reasons, approves the plan and records each delivery. Reload the board and all five handoffs are still there, saved in Amazon DynamoDB.

### 1:25–1:55 · Recover from a cancellation

Caption the switch **Sonamarg · separate seeded incident**. Run and approve distribution. Open **Pledges**, cancel **Shop-3**, confirm, and return to **Distribution**. Hold on **12 blankets**, then **Re-run distribution** and pause on **6 blankets**.

> Back in Sonamarg, the volunteer has a problem. Shop-3 can’t deliver. As soon as we cancel its pledge, twelve blankets are uncovered. Before we call another shop, let’s see what the other donors can cover. Running the planner again puts six spare blankets to work. We only need to find six more.

### 1:55–2:20 · Show AWS

Under **Still short**, press **Search Amazon Location** once. This can incur AWS charges. Show the source label on an actual Amazon result and its approximate distance. Mask contact details. Keep the unconfirmed warning legible.

> For those last six blankets, Raahat searches near the relief hub using Amazon Location. The board labels which results came from AWS and which came from our saved directory. These are places a volunteer could check. A listing can’t tell us what’s on the shelf or whether a snowy road is safe.

### 2:20–2:45 · Close the loop

Caption **Simulated confirmation**. Open **Record confirmed supply**. Enter Demo shop, Sonamarg, six blankets. Check confirmation, choose **Add pledge**, rerun and approve. Hold on the coverage message. Mark one handoff delivered and show its changed status.

> In this simulation, Demo shop confirms six blankets. We record the pledge and rerun the plan. Every need is covered. When the blankets arrive, we mark that handoff delivered. The next volunteer can see what’s still on the way.

## Troubleshooting

- **One group instead of two.** Check that each reporter used a distinct fictional ten-digit number and the same village and incident type. A repeated number can update an earlier report. Allow five seconds for the visible board to refresh.
- **Wrong starting quantities.** Use a fresh table and clean profiles for an [isolated local take](#isolated-local-take).
- **Only “Check supplier directory” appears.** The app is in directory mode. Record the live clip separately using the [local live setup](#isolated-local-take). Capture the seeded Sonamarg cancellation first to recreate the six-blanket gap.
- **AWS unavailable.** Show the warning if present and the dated [December 20 rehearsal results](../evidence/README.md). Say “Here’s our earlier Amazon Location test near Sonamarg. Today the board is using saved listings.” Keep the historical label visible. Continue with **Record confirmed supply**. Never describe a directory entry as a live result.

## Isolated local take

On a new Windows laptop, install Git, Node.js 24+, Python 3.12, uv and Chrome. Use a trusted network with the firewall on. Keep the demo ports private. For a fresh checkout, open PowerShell and run

```powershell
git clone --branch doc-and-demo https://github.com/ShashGreninja/raahat.git
cd raahat
python setup.py
```

Already have the project? Use the [Windows runbook](RUNBOOK.md) from the repository root. A local take with live supplier search needs AWS CLI v2 with login support and your own authorized `raahat` profile with `geo-places:SearchNearby` and `geo-routes:CalculateRouteMatrix` in Mumbai. Never share credentials or a login session. If only one teammate has access, have them record the AWS clip.

Stop any previous preview with Ctrl+C. Run this block from the repository root for each fresh take. The new table keeps prior sessions intact.

```powershell
$env:RELIEF_TABLE = 'take-' + [guid]::NewGuid().ToString()
$env:RAAHAT_FORECAST = 'off'
$env:RAAHAT_LLM = 'off'
aws login --profile raahat
node start.mjs --live
```

For a practice run without AWS, run the three environment settings above, skip AWS login and use `node start.mjs`. The coordinator code is `123` in that mode. Live mode uses a one-time terminal code. Keep the terminal running off camera.

Use the [local welcome page](http://127.0.0.1:4188/#welcome) and [local board](http://127.0.0.1:4188/#coordinator) in the checklist above. At the reload shot, say “DynamoDB Local” in place of “Amazon DynamoDB”. If you combine hosted and local footage, label the local clips.

## Before submitting

- [ ] **Recorder** — Stop any local preview with Ctrl+C. Check the final cut stays **under three minutes** including credits. Watch it at phone size and confirm AWS usage and all three shortage counts are legible.
- [ ] **Recorder** — Upload to YouTube as public or unlisted. Test playback signed out and send the link and final video to the submitter.
- [ ] **Submitter** — Check the public repository signed out. Make sure the link opens the [documented build](https://github.com/ShashGreninja/raahat/tree/doc-and-demo) if the docs haven't reached the default branch. Paste the [writeup](SUBMISSION.md) and check its public links. Confirm student verification for each teammate.
- [ ] **Submitter** — Submit once per team before midnight IST ending December 20, 2026. Save the confirmation for the team. See the [Winter Hacks brief](https://www.wemakedevs.org/aws/winter) and [rules](https://www.wemakedevs.org/aws/winter/rules).
