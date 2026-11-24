import { useState } from 'react'
import { Link } from 'react-router-dom'
import { GitBranch, RefreshCw, Send, User, AlertTriangle, CheckCircle2, ExternalLink, Clock } from 'lucide-react'
import { api } from '../lib/api'
import { timeAgo } from '../lib/format'
import { Badge, Card, Empty, ErrorBox, PageHeader, Spinner, useApi } from '../components/ui.jsx'

const STATUS_TONE = { 'Done': 'resolved', 'In Progress': 'lav', 'To Do': 'medium' }
const PRIO_TONE = { 'Highest': 'critical', 'High': 'high', 'Medium': 'medium', 'Low': 'low' }

function JiraIssueRow({ issue, onSync }) {
  const [syncing, setSyncing] = useState(false)
  async function handleSync() {
    setSyncing(true)
    try { await api.jiraSyncOne(issue.ticket_id); onSync?.() } finally { setSyncing(false) }
  }
  return (
    <li className="flex flex-wrap items-center gap-3 py-3 text-sm border-b border-line last:border-0">
      <b className="w-24 font-mono text-heading">{issue.jira_issue_key}</b>
      <Link to={`/tickets/${issue.ticket_id}`} className="min-w-0 flex-1 truncate text-secondary hover:text-heading" title={issue.ticket_subject}>
        {issue.ticket_subject || issue.ticket_id}
      </Link>
      <Badge tone={STATUS_TONE[issue.jira_status] || 'neutral'}>{issue.jira_status}</Badge>
      {issue.jira_priority && <Badge tone={PRIO_TONE[issue.jira_priority] || 'muted'}>{issue.jira_priority}</Badge>}
      {issue.jira_assignee && <span className="inline-flex items-center gap-1 text-xs text-heading"><User className="h-3 w-3" aria-hidden />{issue.jira_assignee}</span>}
      <span className="muted text-xs w-20 text-right">{timeAgo(issue.last_synced || issue.last_updated)}</span>
      <button onClick={handleSync} disabled={syncing} className="btn-ghost p-1" title="Sync from Jira">
        <RefreshCw className={`h-3.5 w-3.5 ${syncing ? 'animate-spin' : ''}`} aria-hidden />
      </button>
      {issue.mode === 'real' && issue.jira_url && (
        <a href={issue.jira_url} target="_blank" rel="noreferrer" className="text-secondary hover:text-heading" title="Open in Jira">
          <ExternalLink className="h-3.5 w-3.5" aria-hidden />
        </a>
      )}
    </li>
  )
}

function AssignPanel({ issues, onDone }) {
  const [ticketId, setTicketId] = useState('')
  const [name, setName] = useState('')
  const [accountId, setAccountId] = useState('')
  const [action, setAction] = useState('assign')
  const [busy, setBusy] = useState(false)
  async function handleAssign(e) {
    e.preventDefault()
    setBusy(true)
    try {
      await api.jiraAssign({
        ticket_id: ticketId,
        assignee_account_id: action === 'assign' ? accountId.trim() : null,
        assignee_display: action === 'assign' ? name.trim() || null : null,
      })
      setAccountId('')
      setName('')
      onDone?.()
    } finally { setBusy(false) }
  }
  return (
    <form onSubmit={handleAssign} className="space-y-3">
      <select value={ticketId} onChange={(e) => setTicketId(e.target.value)} className="input w-full" required>
        <option value="">Select ticket…</option>
        {issues.map((i) => <option key={i.ticket_id} value={i.ticket_id}>{i.jira_issue_key} – {i.ticket_subject || i.ticket_id}</option>)}
      </select>
      <select value={action} onChange={(e) => setAction(e.target.value)} className="input w-full">
        <option value="assign">Assign Jira user</option>
        <option value="unassign">Clear assignee</option>
      </select>
      {action === 'assign' && <>
        <input value={accountId} onChange={(e) => setAccountId(e.target.value)} placeholder="Jira account ID" className="input w-full" required />
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Display name (optional)" className="input w-full" />
      </>}
      <button type="submit" disabled={busy} className="btn-primary flex items-center gap-2">
        <User className="h-4 w-4" aria-hidden /> {action === 'assign' ? 'Assign' : 'Unassign'}
      </button>
    </form>
  )
}

function CommentPanel({ issues, onDone }) {
  const [ticketId, setTicketId] = useState('')
  const [comment, setComment] = useState('')
  const [busy, setBusy] = useState(false)
  async function handleComment(e) {
    e.preventDefault()
    setBusy(true)
    try { await api.jiraComment({ ticket_id: ticketId, comment }); setComment(''); onDone?.() } finally { setBusy(false) }
  }
  return (
    <form onSubmit={handleComment} className="space-y-3">
      <select value={ticketId} onChange={(e) => setTicketId(e.target.value)} className="input w-full" required>
        <option value="">Select ticket…</option>
        {issues.map((i) => <option key={i.ticket_id} value={i.ticket_id}>{i.jira_issue_key} – {i.ticket_subject || i.ticket_id}</option>)}
      </select>
      <textarea value={comment} onChange={(e) => setComment(e.target.value)} placeholder="Write a comment…" rows={3} className="input w-full" required />
      <button type="submit" disabled={busy} className="btn-primary flex items-center gap-2">
        <Send className="h-4 w-4" aria-hidden /> Post comment
      </button>
    </form>
  )
}

export default function JiraManagement() {
  const { data, error, loading, reload } = useApi(() => api.jiraIssues(100), [])
  const { data: summary } = useApi(() => api.jiraSummary(), [])
  const [syncingAll, setSyncingAll] = useState(false)

  async function handleSyncAll() {
    setSyncingAll(true)
    try { await api.jiraSyncAll(); reload() } finally { setSyncingAll(false) }
  }

  if (error) return <ErrorBox error={error} onRetry={reload} />
  if (loading && !data) return <Spinner label="Loading Jira issues" />

  const issues = data?.items || []
  return (
    <>
      <PageHeader title="Jira Integration" subtitle="Track, synchronise and manage Jira issues linked to SupportPilot tickets." />

      {summary && (
        <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <div className="glass p-4 text-center">
            <p className="text-3xl font-bold text-heading">{summary.total_issues}</p>
            <p className="muted text-sm">Total Issues</p>
          </div>
          <div className="glass p-4 text-center">
            <p className="text-3xl font-bold text-heading">{summary.synced_issues}</p>
            <p className="muted text-sm">Synced</p>
          </div>
          <div className="glass p-4 text-center">
            <Badge tone={summary.mode === 'mock' ? 'medium' : summary.configured ? 'resolved' : 'high'} className="text-lg">
              {summary.mode === 'mock' ? 'Mock Mode' : summary.configured ? 'Configured' : 'Needs setup'}
            </Badge>
            <p className="muted mt-1 text-sm">Mode</p>
          </div>
          <div className="glass p-4 text-center">
            <p className="text-lg font-semibold text-heading">{summary.project_key}</p>
            <p className="muted text-sm">Project Key</p>
          </div>
        </div>
      )}

      <div className="mb-4 flex justify-end">
        <button onClick={handleSyncAll} disabled={syncingAll} className="btn-primary flex items-center gap-2">
          <RefreshCw className={`h-4 w-4 ${syncingAll ? 'animate-spin' : ''}`} aria-hidden />
          {syncingAll ? 'Syncing…' : 'Sync All Issues'}
        </button>
      </div>

      <Card title={`Jira Issues (${issues.length})`}>
        {issues.length === 0 ? <Empty title="No Jira issues yet" /> : (
          <ul>{issues.map((issue) => <JiraIssueRow key={issue.jira_id} issue={issue} onSync={reload} />)}</ul>
        )}
      </Card>

      <div className="mt-5 grid gap-5 xl:grid-cols-2">
        <Card title="Assign Issue">
          <AssignPanel issues={issues} onDone={reload} />
        </Card>
        <Card title="Add Comment">
          <CommentPanel issues={issues} onDone={reload} />
        </Card>
      </div>
    </>
  )
}
