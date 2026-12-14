# Person 1 | Dashboard and analytics

FastAPI serves index.html at /. The browser requests /api/v1/dashboard every two seconds while visible and after local changes. The header shows the last successful refresh time. This is near-real-time polling. A ticket detail dialog is a snapshot. Reopen it to see changes from another browser.

- Total tickets and awaiting support count all stored records and currently escalated records respectively.
- AI resolutions count original AI answers even if a requester subsequently asks for help. Compare these with the separate count of confirmed AI fixes.
- Mean AI time is the arithmetic mean of elapsed_ms for originally AI-resolved cases. It includes classification through agent decision and excludes startup, transport and database writes.
- Satisfaction is the percentage of valid ratings of 4 or 5. With no ratings the dashboard displays a dash. The goal is 85%.
- Bar charts show current status, category and priority distributions. Filters, subject or ID search and pagination affect only the ticket list. Each page displays up to 20 rows.

The same layout is used at desktop and mobile widths. Ticket text is inserted through textContent. Inspect the agent activity, source references and prior feedback by opening a ticket. The service desk and requester controls share this supervised local dashboard.
