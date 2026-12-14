# Person 2 | Integrated ticket processing

The server is assembled in main.py. The browser and API use the same workflow. There is no intermediate JSON export between milestones.

1. POST /api/v1/tickets validates subject, description or body, optional business impact, affected users and service tier. Category and priority are computed on the server.
2. The TF-IDF models classify the combined text and estimate priority. Severity rules apply service tier, impact and scope. The saved record includes raw model output, final priority, severity reasoning and SLA targets.
3. Diagnosis identifies scope, symptoms and error codes. Retrieval checks restrictions before searching. Resolution verifies the source. Escalation selects AI Resolved or the destination team and reason.
4. The repository allocates a unique TKT identifier and stores the decision, timing and agent history. GET /api/v1/tickets/{key} reads it back.
5. An engineer can POST a solution to /api/v1/tickets/{key}/resolve for an escalated request. The first human resolution awaits requester feedback.
6. POST /api/v1/tickets/{key}/feedback accepts one rating, outcome and optional comment. Positive confirmation closes the ticket. A failed fix returns it to Escalated. A subsequent engineer resolution closes that already-rated case without counting a second rating.

The original agent outcome is preserved even when the current status changes. The initial rated status is also saved so later changes do not distort AI confirmation statistics. The final ticket and feedback updates use SQLite transactions. Classification and retrieval happen synchronously before the insert. In-flight requests appear on the dashboard after completion.
