# Raahat product handoff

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
