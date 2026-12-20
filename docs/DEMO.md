# Raahat recording guide · 2 min 45 s

**Opening caption** — Kashmir winter relief simulation · Fictional reports, pledges and deliveries

## Prepare before recording

Follow the [Windows setup](RUNBOOK.md). Stop any previous preview. In a fresh PowerShell window use a new local table for each take so other sessions stay intact.

```powershell
$env:RELIEF_TABLE = 'take-' + [guid]::NewGuid().ToString()
$env:RAAHAT_FORECAST = 'off'
$env:RAAHAT_LLM = 'off'
aws login --profile raahat
node start.mjs --live
```

Sign in off camera at [the board](http://127.0.0.1:4188/#coordinator) with the one-time terminal code. Open [the welcome page](http://127.0.0.1:4188/#welcome) in separate clean profiles for each reporter and contributor. Keep English narration throughout. Capture the app window only. Hide phone fields, credentials, contacts and notifications. Keep map and photo credits visible.

Pre-fill these fictional reports via **Continue to Raahat → Report by call or SMS**. Use two different pretend numbers. Choose Gund, road closure and outdoors for both.

| Channel | People | Vulnerable | Blankets | Hot meals | Warm beds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Call | 3 | 1 | 3 | 3 | 0 |
| SMS | 2 | 0 | 2 | 2 | 2 |

Record in clips. Cut typing and polling delays. Allow a beat for each number to register.

## Shots and narration

### 0:00–0:15 · The problem

Show the welcome page, then the incident map. Capture the map before publishing Gund so incidents in the same town don't overlap. Keep the simulation caption on screen.

> Snow has blocked the road above Sonamarg. Families need warmth tonight. A shop that promised blankets has just cancelled. How many replacements should volunteers find? Raahat helps a local coordinator answer that question.

### 0:15–0:40 · Report

Briefly switch to Hindi and back. Show **Review request**, submit both reports, and hold on the service acknowledgement.

> First, here’s how people get counted. In Gund, three people outdoors need blankets and food. Another two need warm beds as well. We're simulating a call and a text. People can review the details in Hindi or English. The app keeps a pending report on the device until the service acknowledges it.

### 0:40–1:00 · Verify

Open **Reports & drafts** and expand the Gund road closure. Show two reports and five people. Choose **Create incident**, name it “Verified Gund road closure”, verify the hub and adjust the first group's blankets from three to four for this simulated follow-up. Choose **Confirm and publish**.

> The coordinator sees two groups at the same road closure. Five people in all. During a follow-up, the first group confirms they need one extra blanket. We correct the count before publishing the request for six blankets, five meals and two beds.

### 1:00–1:25 · Allocate

Show **Make a pledge** for six blankets. Cut to pledges of five meals and two warm beds from two other contributors. Open **Distribution → Run distribution**. Zoom in on the split, approve, mark each line delivered and reload.

> Three neighbours can cover different parts of the request. The planner splits the blankets four and two and the meals three and two. It shows the assumptions behind each recommendation. The coordinator approves the plan and records each delivery. Reload the board and all five handoffs are still there, saved in DynamoDB Local.

### 1:25–1:55 · Recover from a cancellation

Caption the switch **Sonamarg · separate seeded incident**. Run and approve distribution. Open **Pledges**, cancel **Shop-3**, confirm, and return to **Distribution**. Hold on **12 blankets**, then **Re-run distribution** and pause on **6 blankets**.

> Back in Sonamarg, the volunteer has a problem. Shop-3 can’t deliver. As soon as we cancel its pledge, twelve blankets are uncovered. Before we call another shop, let’s see what the other donors can cover. Running the planner again puts six spare blankets to work. We only need to find six more.

### 1:55–2:20 · Show AWS

Under **Still short**, press **Search Amazon Location** once. This can incur AWS charges. Show the source label on an actual Amazon result and its approximate distance. Mask contact details. Keep the unconfirmed warning legible.

> For those last six blankets, Raahat searches near the relief hub using Amazon Location. The board labels which results came from AWS and which came from our saved directory. These are places a volunteer could check. A listing can’t tell us what’s on the shelf or whether a snowy road is safe.

### 2:20–2:45 · Close the loop

Caption **Simulated confirmation**. Open **Record confirmed supply**. Enter Demo shop, Sonamarg, six blankets. Check confirmation, choose **Add pledge**, rerun and approve. Hold on the coverage message. Mark one handoff delivered and show its changed status.

> In this simulation, Demo shop confirms six blankets. We record the pledge and rerun the plan. Every need is covered. When the blankets arrive, we mark that handoff delivered. The next volunteer can see what’s still on the way.

## Before submitting

- If live search fails, show the warning and a clearly dated [earlier AWS check](../evidence/README.md). Say “Here’s our earlier Amazon Location test near Sonamarg. Today the board is using saved listings.” Never describe a directory entry as a live result.
- Stop the app with Ctrl+C. Check the final cut stays **under three minutes** including credits. Watch it once at phone size and confirm AWS usage and all three shortage counts are legible.
- Upload to YouTube as public or unlisted. Test the video and final public repository links signed out. Include the [writeup](SUBMISSION.md), replacing its relative links with public URLs when pasting. Confirm student verification for each teammate.
- Submit once per team before midnight IST ending December 20, 2026. See the [Winter Hacks brief](https://www.wemakedevs.org/aws/winter) and [rules](https://www.wemakedevs.org/aws/winter/rules).
