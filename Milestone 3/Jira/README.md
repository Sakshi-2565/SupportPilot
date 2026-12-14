# Person 3 | Jira Cloud REST v3

## Enable a test project

Use a dedicated Jira project with permission to search, create, edit, transition and assign issues. Supply JIRA_BASE_URL (HTTPS site origin), JIRA_EMAIL, JIRA_API_TOKEN and JIRA_PROJECT_KEY in the process environment. JIRA_ISSUE_TYPE defaults to Task. Set M3_ENABLE_JIRA=1 only when ready for real Jira writes. Email is controlled separately.

New submissions search the project for a SupportPilot label and matching ticket reference. A unique existing issue is linked for comparison without overwriting it. Multiple matches require review. A missing issue is created with a description, labels and mapped priority. The key is recorded before transitioning it or assigning an owner.

## Commands

From the root in PowerShell, use an existing practice ticket ID. The optional assignee field is the exact Jira account ID. Only use accounts assignable to this project.

~~~powershell
$id = 'TKT-20261214-ABC123'
& $py main.py link $id
& $py main.py compare $id
& $py main.py update $id --priority Critical --status "In Progress" --assignee "JIRA_ACCOUNT_ID"
& $py main.py compare $id
& $py main.py pull $id status priority assignee
& $py main.py push $id priority
& $py main.py history $id
~~~

- link is for a missing local link. It can create an issue. Repeating it on an already linked ticket reads the current state.
- compare reads Jira status, priority, assignee and updated timestamp. It records the snapshot without changing local workflow fields.
- update changes local fields and attempts to push just those changes. Use --assignee clear to remove an owner.
- pull imports only the named fields. A changed status generates a requester notification. An empty owner clears the local assignment. Pulling Done into an active ticket sets Resolved, without claiming AI verification.
- push writes only the named fields from SupportPilot. Pushing an empty assignee unassigns the Jira issue. Changes are read back for verification.
- history shows the before and after snapshots, imported changes and integration errors. No webhook or scheduled polling runs in this standalone package.

## Mapping

| SupportPilot | Jira |
|---|---|
| Open | To Do |
| Escalated, In Progress, Awaiting Requester | In Progress |
| AI Resolved, Resolved, Closed | Done |
| Critical, High, Medium, Low | Highest, High, Medium, Low |

Pull preserves an already equivalent local status. Custom workflows and priority names require mapping changes in client.py and mapping.py. The Jira project must allow setting priority during creation. A transition must be offered by the current Jira status. An unavailable field or transition produces a recorded failure.

If an external operation fails, inspect the actual issue first. A multi-field operation can partially succeed. Run compare before choosing the next push or pull. After an uncertain creation, wait for Jira indexing and check the project before retrying link. Do not remove the SupportPilot labels or ticket reference.
