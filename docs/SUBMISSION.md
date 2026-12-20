# Raahat — coordinating winter relief in Kashmir

When snow closes a road, a family may report the same need twice while a volunteer is still counting blankets promised by a shop that can no longer deliver. A local coordinator needs to know who is waiting and what is still missing.

We built Raahat, an English and Hindi web app that groups reports for review, lets neighbours pledge supplies and shows coordinators how to divide them. The planner considers group size and cold exposure. A coordinator approves each plan and records what arrived.

In our Sonamarg simulation, a cancelled pledge leaves 12 blankets uncovered. Redistributing spare stock reduces the gap to six. A coordinator can then look for those six blankets, verify an offer and record the handoff.

DynamoDB Local keeps the shared plan consistent across browser sessions. Amazon Location searches for nearby suppliers and estimates driving times. Listings remain leads until a person confirms the supply. The demo uses fictional reports and deliveries. No emergency service is dispatched.

We used OpenAI Codex and Claude for coding assistance. [Project, setup and third-party credits](../README.md) · [Verification](../evidence/README.md)
