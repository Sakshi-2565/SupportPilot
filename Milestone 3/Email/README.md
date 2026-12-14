# Person 4 | Email automation

The workflow records email events in the SQLite journal. By default the payload includes both a plain-text preview and rendered HTML. The template uses SupportPilot's blue, cream and cocoa palette and escapes dynamic content.

| Trigger | Requester message |
|---|---|
| First submission | Ticket received, ID, subject and initial priority |
| Verified response | Numbered steps, guide title and document ID |
| Escalation | Current status and responsible team without unverified steps |
| Local or imported status change | Updated status, priority and severity |

Submitting an existing ID or importing an unchanged status does not send another message. A priority-only or assignment-only edit does not generate a status message.

## Configure one provider

Set environment values before starting the process. M3_ENABLE_EMAIL=1 enables delivery. Leave it unset for preview. Use authorized test recipients and keep credentials outside the repository.

- SMTP uses EMAIL_PROVIDER=smtp, EMAIL_FROM, SMTP_HOST, SMTP_PORT, SMTP_SECURITY, SMTP_USER and SMTP_PASSWORD. STARTTLS on 587 is the default. Use ssl for port 465. Unencrypted test mail is restricted to IPv4 loopback.
- Brevo uses EMAIL_PROVIDER=brevo, BREVO_API_KEY and an authorized EMAIL_FROM address.
- Google Apps Script uses EMAIL_PROVIDER=apps_script. Copy SupportPilot.gs into a private standalone Apps Script project, run setup and authorize mail. Deploy as a web app running as its owner, accessible to the signed client. Use the deployment URL as APPS_SCRIPT_URL and the private APPS_SCRIPT_SECRET script property as the matching backend value.

REPLY_TO is optional. Set APP_URL only if the linked frontend actually hosts these ticket IDs. A standalone milestone record does not automatically exist in the deployed portal.

Check history for preview, accepted or failed. Acceptance means the transport accepted the message. Verify inbox receipt separately. Failure does not roll back the local ticket or Jira link. No automatic resend occurs. Check the provider log before any manual resend.
