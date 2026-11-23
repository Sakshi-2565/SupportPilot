import { useState } from 'react'
import { Copy, KeyRound, MailCheck } from 'lucide-react'
import { api } from '../lib/api'
import { fmtDate } from '../lib/format'
import { Badge, Card, ErrorBox, PageHeader, Spinner, useApi } from '../components/ui.jsx'

export default function Users() {
  const { data, error, loading, reload } = useApi(() => api.adminUsers(), [])
  const [link, setLink] = useState(null)
  const [err, setErr] = useState('')
  const [copied, setCopied] = useState(false)

  async function makeLink(u) {
    setErr(''); setCopied(false)
    try { const r = await api.resetLink(u.user_id); setLink({ user: u, ...r }) } catch (e) { setErr(e.message) }
  }
  async function verify(u) { setErr(''); try { await api.markVerified(u.user_id); reload() } catch (e) { setErr(e.message) } }
  async function copy() { try { await navigator.clipboard.writeText(link.link); setCopied(true) } catch { setErr('Copy failed. Select the link and copy it by hand.') } }

  if (error) return <ErrorBox error={error} onRetry={reload} />
  return (
    <>
      <PageHeader title="Users" subtitle="Help people who cannot get a password email. A reset link works once, and is shown only on this screen." />
      {err && <p role="alert" className="mb-3 text-sm text-status-critical">{err}</p>}
      {link && (
        <Card title={`Reset link for ${link.user.name}`} className="mb-5">
          <p className="break-all rounded-xl bg-page p-3 font-mono text-xs text-heading" data-testid="reset-link">{link.link}</p>
          <p className="muted mt-2 text-xs">Give it to {link.user.name} privately (chat or in person). It expires in {link.expires_minutes} minutes and stops working after one use. It will not be shown again.</p>
          <div className="mt-3 flex gap-2"><button className="btn-primary" onClick={copy}><Copy className="h-4 w-4" aria-hidden /> {copied ? 'Copied' : 'Copy link'}</button><button className="btn-ghost" onClick={() => setLink(null)}>Hide</button></div>
        </Card>
      )}
      {loading && !data ? <Spinner /> : (
        <div className="glass overflow-x-auto p-0"><table className="w-full text-left text-sm" data-testid="users-table">
          <thead className="border-b border-line text-xs uppercase tracking-wide text-secondary"><tr><th className="p-3">Name</th><th className="p-3">Email</th><th className="p-3">Role</th><th className="p-3">Email check</th><th className="p-3">Joined</th><th className="p-3" /></tr></thead>
          <tbody>{data.items.map((u) => (
            <tr key={u.user_id} className="border-b border-line/60 last:border-0">
              <td className="p-3 font-medium text-heading">{u.name}</td><td className="p-3 text-secondary">{u.email}</td>
              <td className="p-3"><Badge tone="neutral">{u.role.replace('_', ' ')}</Badge></td>
              <td className="p-3">{u.email_verified ? <Badge tone="resolved">Confirmed</Badge> : <Badge tone="medium">Not confirmed</Badge>}</td>
              <td className="p-3 text-secondary">{fmtDate(u.created_at)}</td>
              <td className="whitespace-nowrap p-3 text-right"><button className="btn-ghost" onClick={() => makeLink(u)}><KeyRound className="h-4 w-4" aria-hidden /> Reset link</button>{!u.email_verified && <button className="btn-ghost ml-2" onClick={() => verify(u)}><MailCheck className="h-4 w-4" aria-hidden /> Mark confirmed</button>}</td>
            </tr>))}</tbody></table></div>
      )}
    </>
  )
}
