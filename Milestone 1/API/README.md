# Person 4 | FastAPI and SQLite integration

Start the API using the root README. The following request runs in a second PowerShell window. Use synthetic inputs only.

~~~powershell
$base = 'http://127.0.0.1:8000/api/v1'
Invoke-RestMethod "$base/health"
$body = @{
    subject = 'Office network outage'
    description = 'WiFi network keeps disconnecting from the internet'
    business_impact = 'critical'
    affected_users = 250
    service_criticality = 'tier_1'
} | ConvertTo-Json
$t = Invoke-RestMethod "$base/tickets" -Method Post -ContentType 'application/json' -Body $body
$t | ConvertTo-Json -Depth 8
Invoke-RestMethod "$base/tickets/$($t.ticket_id)"
~~~

Expect HTTP 201, a new TKT-YYYYMMDD-XXXXXX identifier, Network category, Critical priority and Critical severity. The ID uses the UTC date and six random hexadecimal characters. SQLite enforces uniqueness and a collision triggers a new ID. Submitting the same issue again creates a separate ticket.

## Validation

- Subject must contain 5 to 200 characters. Description accepts 10 to 5,000 characters. The body alias is supported. Whitespace at the ends is removed.
- Optional business_impact accepts low, medium, high or critical. affected_users accepts integers from 1 through 1,000,000. service_criticality accepts tier_1 through tier_4.
- Invalid requests return 422 before insertion. An unknown ID returns 404.

## Storage and verification

The submission route joins subject and description, predicts a category, runs priority and severity, then inserts the result into person_4_api/tickets.sqlite3. The tickets table stores searchable prediction columns and a JSON details field for model output, rule inputs and SLA values. Restart the API and repeat GET with the same ID to verify persistence.

The automated tests use temporary databases. They cover input errors, model use, ID collision handling, SQLite round-trip and all severity levels. Run the complete suite from the root with the command below.

~~~powershell
.\.venv\Scripts\python.exe -m pytest -q
~~~
