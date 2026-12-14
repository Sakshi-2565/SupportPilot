# Person 1 | Multi-agent architecture

Coordinator.process creates a new Context for each ticket. The input is the flat JSON object returned by Milestone 1, including ticket_id, subject, description, category, priority and severity. Optional classification and triage fields supply confidence and affected users.

| Agent | Reads | Writes |
|---|---|---|
| DiagnosisAgent | Ticket and optional triage | Category, scope, users, error codes, query and confidence |
| KnowledgeRetrievalAgent | Diagnosis and ticket text | Ranked documents or a policy handoff |
| ResolutionAgent | Ticket and retrieved documents | Validated steps, source and generation mode or review reason |
| EscalationAgent | Resolution | Status, team and reason |

Stages run sequentially in the same process. The coordinator records a status, elapsed milliseconds and output summary per stage. On failure it stores the exception type, skips downstream generation and routes the case to support. Network and VPN issues route to Network Engineering. Security goes to InfoSec. A destination team is independent of a Jira account assignment.

Run the root example, then inspect the runs array with python main.py show TKT-20261214-ABC123. Compare it with a second input using a new ID and Critical severity. The latter shows a skipped resolution stage. Agent timings exclude the separate Jira and mail calls.
