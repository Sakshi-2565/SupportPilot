-- Jira sync columns.

ALTER TABLE jira_tickets ADD COLUMN IF NOT EXISTS jira_remote_id text;
ALTER TABLE jira_tickets ADD COLUMN IF NOT EXISTS jira_priority text;
ALTER TABLE jira_tickets ADD COLUMN IF NOT EXISTS jira_assignee text;
ALTER TABLE jira_tickets ADD COLUMN IF NOT EXISTS jira_assignee_account_id text;
ALTER TABLE jira_tickets ADD COLUMN IF NOT EXISTS sync_enabled boolean NOT NULL DEFAULT true;
ALTER TABLE jira_tickets ADD COLUMN IF NOT EXISTS last_synced timestamptz;

CREATE INDEX IF NOT EXISTS idx_jira_issue_key ON jira_tickets(jira_issue_key);
CREATE INDEX IF NOT EXISTS idx_jira_ticket_id ON jira_tickets(ticket_id);
