# Raahat — coordinating winter relief in Kashmir

When snow closes a road, a family may report the same need twice while a volunteer is still counting blankets promised by a shop that can no longer deliver. A local coordinator needs to know who is waiting and what is still missing.

Raahat is an English and Hindi web app for winter relief in Kashmir. The welcome screen offers a direct 112 dialler link for emergencies. Raahat does not dispatch responders. In the relief drill, residents report needs and donors pledge blankets, hot meals or warm beds. Coordinators verify reports, publish incidents, approve allocations and track deliveries.

In our Sonamarg simulation, a cancelled pledge leaves 12 blankets uncovered. Reassigning spare stock reduces the gap to six. Amazon Location finds nearby suppliers and estimates travel times. The coordinator verifies a new offer before closing the gap and records delivery separately.

We deployed the app on Amazon EC2 with an Elastic IP. The host pulls the web build from Amazon S3. Amazon Cognito handles coordinator sign-in. API Gateway routes requests to AWS Lambda, where our planner weighs group size and cold exposure. DynamoDB protects approved plans from stale updates. Secrets Manager supplies the caller matching key, IAM controls service access and CloudWatch monitors errors.

We used OpenAI Codex and Claude for coding assistance. [Project, setup and third-party credits](../README.md) · [Verification](../evidence/README.md)
