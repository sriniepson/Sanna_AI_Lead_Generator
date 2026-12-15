import { useCallback, useEffect, useMemo, useState } from 'react'
import { Plus, Search, Download, Loader2, FlaskConical, Users, History, ChevronRight, Sparkles, X, CircleAlert, Send, Trash2, Mail, LogOut, RefreshCw, Bot, Play, Activity, MessageCircle, Phone } from 'lucide-react'
import { api, getToken, setToken, type AuthUser, type AutopilotRule, type BackgroundJob, type Lead, type Run, type SendingAccount, type Summary, type TrackerData } from './api'
import DiscoveryDrawer from './DiscoveryDrawer'
import LeadDrawer from './LeadDrawer'
import Login from './Login'

const STATUSES = ['new', 'researched', 'research_failed', 'qualified', 'contacted', 'rejected']
const label = (s: string) => s.replace(/_/g, ' ').replace(/^./, c => c.toUpperCase())
const BAND = {
  Hot: { dot: 'bg-emerald-500', text: 'text-emerald-700', bar: 'bg-emerald-500' },
  Warm: { dot: 'bg-amber-500', text: 'text-amber-700', bar: 'bg-amber-500' },
  Cold: { dot: 'bg-slate-400', text: 'text-slate-600', bar: 'bg-slate-400' },
} as const
const STATUS_DOT: Record<string, string> = { new: 'bg-slate-400', researched: 'bg-sky-500', research_failed: 'bg-rose-500', qualified: 'bg-indigo-500', contacted: 'bg-emerald-500', rejected: 'bg-slate-300' }

const btn = 'inline-flex h-8 items-center gap-1.5 rounded-md border border-line bg-white px-3 text-[13px] font-medium text-slate-700 shadow-xs hover:bg-slate-50 disabled:opacity-50'
const field = 'h-8 rounded-md border border-line bg-white px-2.5 text-[13px] text-slate-700 outline-none hover:border-slate-300 focus:border-brand focus:ring-2 focus:ring-brand/15'

function Stat({ label, value, hint }: { label: string; value: number | string; hint?: string }) {
  return (
    <div className="px-5 py-4">
      <div className="text-[12px] font-medium text-slate-500">{label}</div>
      <div className="tnum mt-1 text-[26px] font-semibold leading-none tracking-tight">{value}</div>
      {hint && <div className="mt-1.5 text-[12px] text-slate-400">{hint}</div>}
    </div>
  )
}

function Initials({ name }: { name: string }) {
  const t = name.split(/\s+/).filter(Boolean).slice(0, 2).map(w => w[0]).join('').toUpperCase()
  return <div className="grid h-8 w-8 shrink-0 place-items-center rounded-md bg-slate-100 text-[11px] font-semibold text-slate-600">{t}</div>
}

function ScoreCell({ l }: { l: Lead }) {
  if (l.score == null || !l.priority_band) return <span className="text-[12px] text-slate-400">—</span>
  const b = BAND[l.priority_band as keyof typeof BAND]
  return (
    <div className="flex items-center gap-2 whitespace-nowrap">
      <span className="tnum w-5 text-[13px] font-semibold">{l.score}</span>
      <div className="h-1 w-10 shrink-0 overflow-hidden rounded-full bg-slate-100"><div className={`h-full ${b.bar}`} style={{ width: `${l.score}%` }} /></div>
      <span className={`text-[12px] font-medium ${b.text}`}>{l.priority_band}</span>
    </div>
  )
}

function Nav({ view, setView, sum, user, onLogout }: { view: string; setView: (v: 'leads' | 'runs' | 'campaigns' | 'autopilot' | 'tracker') => void; sum: Summary | null; user: AuthUser; onLogout: () => void }) {
  const item = (id: 'leads' | 'runs' | 'campaigns' | 'autopilot' | 'tracker', icon: React.ReactNode, text: string) => (
    <button onClick={() => setView(id)} className={`flex h-8 w-full items-center gap-2.5 rounded-md px-2.5 text-left text-[13px] font-medium whitespace-nowrap ${view === id ? 'bg-white text-ink shadow-xs ring-1 ring-line' : 'text-slate-600 hover:bg-white/60'}`}><span className="shrink-0">{icon}</span><span className="truncate">{text}</span></button>
  )
  return (
    <aside className="fixed inset-y-0 left-0 hidden w-60 flex-col border-r border-line bg-[#f1f3f6] p-3 lg:flex">
      <div className="mb-5 flex items-center gap-2 px-2 pt-1">
        <div className="grid h-7 w-7 place-items-center rounded-md bg-ink text-white"><Sparkles size={14} /></div>
        <div className="leading-tight"><div className="text-[13px] font-semibold">Sanna Leads</div><div className="text-[11px] text-slate-500">Global sales engine</div></div>
      </div>
      <nav className="space-y-1">
        {item('leads', <Users size={15} />, 'Leads')}
        {item('tracker', <Activity size={15} />, 'Outreach tracker')}
        {user.role === 'admin' && item('autopilot', <Bot size={15} />, 'Autopilot')}
        {user.role === 'admin' && item('campaigns', <Mail size={15} />, 'Campaigns & SMTP')}
        {item('runs', <History size={15} />, 'Discovery runs')}
      </nav>
      <div className="mt-auto space-y-2">
        {sum?.spend && (
          <div className="rounded-md border border-line bg-white px-3 py-2 text-[11px] text-slate-600">
            <div className="flex justify-between font-medium"><span>Monthly spend</span><span className="tnum">₹{sum.spend.month_inr} / ₹{sum.spend.monthly_cap_inr}</span></div>
            <div className="mt-1.5 h-1 overflow-hidden rounded-full bg-slate-100"><div className="h-full bg-ink" style={{ width: `${Math.min(100, (sum.spend.month_inr / sum.spend.monthly_cap_inr) * 100)}%` }} /></div>
          </div>
        )}
        <div className="flex items-center justify-between rounded-md border border-line bg-white px-3 py-2 text-[12px]">
          <div className="min-w-0">
            <div className="truncate font-medium text-slate-800">{user.name}</div>
            <div className="text-[10px] uppercase tracking-wide text-slate-400">{user.role === 'admin' ? 'Admin' : 'Sales Rep'}</div>
          </div>
          <button onClick={onLogout} title="Sign out" className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"><LogOut size={14} /></button>
        </div>
      </div>
    </aside>
  )
}

function RunsView() {
  const [runs, setRuns] = useState<Run[] | null>(null)
  useEffect(() => { api.runs().then(setRuns).catch(() => {}) }, [])
  return (
    <div className="dt-wrap rounded-lg border border-line bg-white shadow-xs">
      <table className="dt min-w-[860px] text-[13px]">
        <thead className="border-b border-line bg-slate-50/70 text-[11px] font-medium uppercase tracking-wider text-slate-500">
          <tr><th style={{ width: 180 }}>Started</th><th>Industry</th><th>Location</th><th style={{ width: 150 }}>Source</th><th className="num" style={{ width: 80 }}>Fetched</th><th className="num" style={{ width: 80 }}>Saved</th><th className="num" style={{ width: 90 }}>Duplicates</th><th style={{ width: 110 }}>Status</th></tr>
        </thead>
        <tbody className="divide-y divide-line">
          {runs?.map(r => (
            <tr key={r.run_id}><td className="tnum text-slate-600">{new Date(r.started_at + 'Z').toLocaleString()}</td><td>{r.industry}</td>
              <td className="text-slate-600">{[r.city, r.state, r.country].filter(Boolean).join(', ') || 'Global'}</td>
              <td className="text-slate-600">{r.source_name}</td>
              <td className="tnum num">{r.fetched}</td><td className="tnum num font-medium">{r.saved}</td><td className="tnum num">{r.duplicates}</td>
              <td><span className={`inline-flex items-center gap-1.5 text-[12px] font-medium ${r.status === 'completed' ? 'text-emerald-700' : 'text-rose-700'}`}><span className={`h-1.5 w-1.5 rounded-full ${r.status === 'completed' ? 'bg-emerald-500' : 'bg-rose-500'}`} />{label(r.status)}</span></td></tr>
          ))}
          {runs?.length === 0 && <tr><td colSpan={8} className="py-16 text-center text-slate-500">No runs yet.</td></tr>}
        </tbody>
      </table>
    </div>
  )
}

function CampaignsView({ say, onRefresh }: { say: (m: string) => void; onRefresh: () => void }) {
  const [accounts, setAccounts] = useState<SendingAccount[]>([])
  const [users, setUsers] = useState<AuthUser[]>([])
  const [email, setEmail] = useState('')
  const [host, setHost] = useState('smtp.gmail.com')
  const [port, setPort] = useState(587)
  const [pwd, setPwd] = useState('')
  const [limit, setLimit] = useState(40)
  const [uName, setUName] = useState('')
  const [uEmail, setUEmail] = useState('')
  const [uPwd, setUPwd] = useState('')
  const [uRole, setURole] = useState<'user' | 'admin'>('user')
  const [busy, setBusy] = useState(false)

  const loadAll = () => {
    api.sendingAccounts().then(setAccounts).catch(() => {})
    api.users().then(setUsers).catch(() => {})
  }
  useEffect(() => { loadAll() }, [])

  const add = async () => {
    if (!email || !pwd) return
    setBusy(true)
    try {
      await api.addSendingAccount({ label: email.split('@')[0], email, smtp_host: host, smtp_port: port, smtp_user: email, smtp_password: pwd, daily_limit: limit })
      setEmail(''); setPwd(''); loadAll(); say('SMTP sending account added')
    } catch (e) { say((e as Error).message) } finally { setBusy(false) }
  }

  const addUser = async () => {
    if (!uName || !uEmail || !uPwd) return
    setBusy(true)
    try {
      await api.createUser({ name: uName, email: uEmail, password: uPwd, role: uRole })
      setUName(''); setUEmail(''); setUPwd(''); loadAll(); say('Team user created')
    } catch (e) { say((e as Error).message) } finally { setBusy(false) }
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-lg border border-line bg-white p-5 shadow-xs space-y-3">
          <h2 className="text-[15px] font-semibold">Add Free SMTP Sending Account</h2>
          <p className="text-[12px] text-slate-500">Use Gmail, Google Workspace, or Zoho Mail App Passwords (₹0 cost). Multiple accounts rotate automatically.</p>
          <div className="grid grid-cols-2 gap-2.5">
            <input value={email} onChange={e => setEmail(e.target.value)} placeholder="Sender email (you@company.com)" className={field} />
            <input type="password" value={pwd} onChange={e => setPwd(e.target.value)} placeholder="SMTP App Password" className={field} />
            <input value={host} onChange={e => setHost(e.target.value)} placeholder="smtp.gmail.com" className={field} />
            <div className="flex gap-2">
              <input type="number" value={port} onChange={e => setPort(+e.target.value)} className={`${field} w-24`} />
              <input type="number" value={limit} onChange={e => setLimit(+e.target.value)} title="Daily limit" className={`${field} w-full`} placeholder="Daily cap" />
            </div>
          </div>
          <button onClick={add} disabled={busy || !email || !pwd} className="inline-flex h-8 items-center gap-1.5 rounded-md bg-ink px-3 text-[13px] font-medium text-white hover:bg-slate-800 disabled:opacity-50"><Plus size={14} />Connect SMTP</button>
        </div>

        <div className="rounded-lg border border-line bg-white p-5 shadow-xs space-y-3">
          <h2 className="text-[15px] font-semibold">Automated Batch Sending &amp; Reply Sync</h2>
          <p className="text-[12px] text-slate-500">Send drafted emails, run Day 3 / Day 7 follow-ups, and sync IMAP replies/bounces automatically.</p>
          <div className="flex flex-wrap gap-2 pt-2">
            <button onClick={async () => { const r = await api.sendBatch(undefined, 25); say(`Sent ${r.sent} of ${r.attempted} emails (${r.failed} failed)`); onRefresh(); loadAll() }} className={btn}><Send size={14} />Send batch (25)</button>
            <button onClick={async () => { const r = await api.runSequences(); say(`Follow-ups: ${r.sent} sent of ${r.due} due`); onRefresh(); loadAll() }} className={btn}><Sparkles size={14} />Run follow-ups</button>
            <button onClick={async () => { const r = await api.syncReplies(); say(`IMAP sync: ${r.replied} replies, ${r.bounced} bounces`); onRefresh() }} className={btn}><RefreshCw size={14} />Sync replies (IMAP)</button>
          </div>
        </div>
      </div>

      <div className="dt-wrap rounded-lg border border-line bg-white shadow-xs">
        <table className="dt text-[13px]">
          <thead className="border-b border-line bg-slate-50/70 text-[11px] font-medium uppercase tracking-wider text-slate-500">
            <tr><th>Sender Email</th><th>SMTP Host</th><th className="num">Sent Today</th><th className="num">Daily Limit</th><th /></tr>
          </thead>
          <tbody className="divide-y divide-line">
            {accounts.map(a => (
              <tr key={a.id}><td className="font-medium">{a.email}</td><td className="text-slate-600">{a.smtp_host}:{a.smtp_port}</td>
                <td className="tnum num">{a.sent_today}</td><td className="tnum num">{a.daily_limit}</td>
                <td className="text-right"><button onClick={() => api.deleteSendingAccount(a.id).then(loadAll)} className="text-slate-400 hover:text-rose-600"><Trash2 size={14} /></button></td></tr>
            ))}
            {accounts.length === 0 && <tr><td colSpan={5} className="py-8 text-center text-slate-500">No SMTP accounts connected yet.</td></tr>}
          </tbody>
        </table>
      </div>

      <div className="rounded-lg border border-line bg-white p-5 shadow-xs space-y-4">
        <div>
          <h2 className="text-[15px] font-semibold">Team Access (Admin &amp; Sales Rep Accounts)</h2>
          <p className="text-[12px] text-slate-500">Create logins for your team so each member can verify leads, log calls, and send outreach.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <input value={uName} onChange={e => setUName(e.target.value)} placeholder="Full name" className={field} />
          <input value={uEmail} onChange={e => setUEmail(e.target.value)} placeholder="Email" className={field} />
          <input type="password" value={uPwd} onChange={e => setUPwd(e.target.value)} placeholder="Password" className={field} />
          <select value={uRole} onChange={e => setURole(e.target.value as 'user' | 'admin')} className={field}><option value="user">Sales Rep (User)</option><option value="admin">Admin</option></select>
          <button onClick={addUser} disabled={busy || !uName || !uEmail || !uPwd} className="inline-flex h-8 items-center gap-1.5 rounded-md bg-ink px-3 text-[13px] font-medium text-white hover:bg-slate-800 disabled:opacity-50"><Plus size={14} />Add user</button>
        </div>
        <div className="dt-wrap rounded-md border border-line">
          <table className="dt text-[13px]">
            <thead className="border-b border-line bg-slate-50/70 text-[11px] font-medium uppercase tracking-wider text-slate-500">
              <tr><th>Name</th><th>Email</th><th>Role</th><th /></tr>
            </thead>
            <tbody className="divide-y divide-line">
              {users.map(u => (
                <tr key={u.id}><td className="font-medium">{u.name}</td><td className="text-slate-600">{u.email}</td><td className="uppercase text-[11px] font-medium text-slate-500">{u.role}</td>
                  <td className="text-right"><button onClick={() => api.deleteUser(u.id).then(loadAll).catch(e => say(e.message))} className="text-slate-400 hover:text-rose-600"><Trash2 size={14} /></button></td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

function AutopilotView({ say }: { say: (m: string) => void }) {
  const [rules, setRules] = useState<AutopilotRule[]>([])
  const [industries, setIndustries] = useState<string[]>([])
  const [industry, setIndustry] = useState('')
  const [country, setCountry] = useState('India')
  const [city, setCity] = useState('')
  const [limit, setLimit] = useState(50)
  const [minScore, setMinScore] = useState(70)
  const [autoSend, setAutoSend] = useState(false)
  const [busy, setBusy] = useState(false)

  const loadRules = () => api.autopilotRules().then(setRules).catch(() => {})
  useEffect(() => {
    loadRules()
    api.industries().then(i => { setIndustries(i); setIndustry(i[0] || 'IT & SaaS') }).catch(() => {})
  }, [])

  const create = async () => {
    setBusy(true)
    try {
      await api.createAutopilotRule({ industry, country, city, limit, min_score: minScore, auto_send_email: autoSend })
      loadRules(); say('Autopilot rule created')
    } catch (e) { say((e as Error).message) } finally { setBusy(false) }
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-lg border border-line bg-white p-5 shadow-xs space-y-3">
          <h2 className="text-[15px] font-semibold">Daily Autonomous Lead Pipeline</h2>
          <p className="text-[12px] text-slate-500">Automatically discovers leads, crawls sites, runs the Quality Gate (filters out junk), drafts 5-channel outreach, and optionally sends emails.</p>
          <div className="grid grid-cols-2 gap-2.5">
            <select value={industry} onChange={e => setIndustry(e.target.value)} className={field}>{industries.map(i => <option key={i}>{i}</option>)}</select>
            <input value={country} onChange={e => setCountry(e.target.value)} placeholder="Country (e.g. India)" className={field} />
            <input value={city} onChange={e => setCity(e.target.value)} placeholder="City (optional)" className={field} />
            <div className="flex gap-2">
              <input type="number" value={limit} onChange={e => setLimit(+e.target.value)} title="Daily lead limit" className={`${field} w-full`} placeholder="Limit" />
              <input type="number" value={minScore} onChange={e => setMinScore(+e.target.value)} title="Minimum score" className={`${field} w-full`} placeholder="Min score" />
            </div>
          </div>
          <label className="flex items-center gap-2 text-[12px] text-slate-700">
            <input type="checkbox" checked={autoSend} onChange={e => setAutoSend(e.target.checked)} />
            Auto-send SMTP emails to qualified leads (uses connected SMTP daily limit)
          </label>
          <button onClick={create} disabled={busy || !industry} className="inline-flex h-8 items-center gap-1.5 rounded-md bg-ink px-3 text-[13px] font-medium text-white hover:bg-slate-800 disabled:opacity-50"><Plus size={14} />Add autopilot rule</button>
        </div>

        <div className="rounded-lg border border-line bg-white p-5 shadow-xs space-y-3">
          <h2 className="text-[15px] font-semibold">Inbound Lead Capture &amp; Channel Webhooks</h2>
          <p className="text-[12px] text-slate-500">Connect your website forms, Meta/Google Lead Ads, Meta WhatsApp Cloud API, or Bolna/Vapi AI Voice calls directly to Sanna Leads.</p>
          <div className="space-y-2 text-[12px]">
            <div className="rounded bg-slate-50 p-2 font-mono text-[11px] text-slate-700">POST {window.location.origin}/api/webhooks/capture</div>
            <div className="rounded bg-slate-50 p-2 font-mono text-[11px] text-slate-700">POST {window.location.origin}/api/webhooks/whatsapp</div>
            <div className="rounded bg-slate-50 p-2 font-mono text-[11px] text-slate-700">POST {window.location.origin}/api/webhooks/call-outcome</div>
          </div>
        </div>
      </div>

      <div className="dt-wrap rounded-lg border border-line bg-white shadow-xs">
        <table className="dt text-[13px]">
          <thead className="border-b border-line bg-slate-50/70 text-[11px] font-medium uppercase tracking-wider text-slate-500">
            <tr><th>Rule</th><th>Target</th><th className="num">Limit / Min Score</th><th>Last Run</th><th>Active</th><th /></tr>
          </thead>
          <tbody className="divide-y divide-line">
            {rules.map(r => (
              <tr key={r.id}>
                <td className="font-medium">{r.industry}{r.auto_send_email && <span className="ml-2 rounded bg-emerald-50 px-1.5 py-0.5 text-[10px] text-emerald-700">Auto-Email</span>}</td>
                <td className="text-slate-600">{[r.city, r.country].filter(Boolean).join(', ') || 'Global'}</td>
                <td className="tnum num">{r.limit} / {r.min_score}+</td>
                <td className="text-[12px] text-slate-500">{r.last_summary || 'Not run yet'}</td>
                <td><input type="checkbox" checked={r.is_active} onChange={e => api.toggleAutopilotRule(r.id, { is_active: e.target.checked }).then(loadRules)} /></td>
                <td className="text-right space-x-2">
                  <button onClick={() => api.runAutopilotRule(r.id).then(() => say('Autopilot started in background'))} title="Run now" className="inline-flex items-center gap-1 rounded border border-line px-2 py-1 text-[11px] hover:bg-slate-50"><Play size={11} />Run now</button>
                  <button onClick={() => api.deleteAutopilotRule(r.id).then(loadRules)} className="text-slate-400 hover:text-rose-600"><Trash2 size={14} /></button>
                </td>
              </tr>
            ))}
            {rules.length === 0 && <tr><td colSpan={6} className="py-10 text-center text-slate-500">No autopilot rules yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function TrackerView({ onSelect }: { onSelect: (l: Lead) => void }) {
  const [stage, setStage] = useState('all')
  const [data, setData] = useState<TrackerData | null>(null)
  const loadTrk = useCallback(() => { api.tracker(stage).then(setData).catch(() => {}) }, [stage])
  useEffect(() => { loadTrk() }, [loadTrk])

  const cards = [
    { id: 'qualified', label: 'Ready to Send', val: data?.funnel.qualified ?? 0 },
    { id: 'sent_1', label: 'Email #1 Sent', val: data?.funnel.sent_1 ?? 0 },
    { id: 'followed_up', label: 'Followed Up', val: data?.funnel.followed_up ?? 0 },
    { id: 'bounced', label: 'Bounced (Fallback)', val: data?.funnel.bounced ?? 0 },
    { id: 'replied', label: 'Replied', val: data?.funnel.replied ?? 0 },
    { id: 'contacted', label: 'Contacted', val: data?.funnel.contacted ?? 0 },
  ]

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
        {cards.map(c => (
          <button key={c.id} onClick={() => setStage(s => s === c.id ? 'all' : c.id)} className={`rounded-lg border p-3.5 text-left transition-colors ${stage === c.id ? 'border-ink bg-white ring-1 ring-ink' : 'border-line bg-white hover:bg-slate-50'}`}>
            <div className="text-[11px] font-medium text-slate-500">{c.label}</div>
            <div className="tnum mt-1 text-[22px] font-semibold">{c.val}</div>
          </button>
        ))}
      </div>

      <div className="dt-wrap rounded-lg border border-line bg-white shadow-xs">
        <table className="dt min-w-[820px] text-[13px]">
          <thead className="border-b border-line bg-slate-50/70 text-[11px] font-medium uppercase tracking-wider text-slate-500">
            <tr><th>Company</th><th>Email &amp; Status</th><th>Sequence</th><th>Fallback / Next Channel</th><th>Quick Reconnect</th></tr>
          </thead>
          <tbody className="divide-y divide-line">
            {data?.leads.map(l => (
              <tr key={l.lead_id} onClick={() => onSelect(l)} className="cursor-pointer hover:bg-slate-50">
                <td><div className="font-medium">{l.company_name}</div><div className="text-[12px] text-slate-500">{l.recommended_sanna_service || l.industry} · Score {l.score ?? '—'}</div></td>
                <td>
                  <div className="truncate text-[12px]">{l.public_business_email || 'No email'}</div>
                  <span className={`text-[11px] font-medium ${l.outreach_status === 'email_bounced' ? 'text-rose-600' : l.outreach_status === 'replied' ? 'text-emerald-600' : 'text-slate-500'}`}>
                    {label(l.outreach_status)} ({l.email_verification_status.replace(/_/g, ' ')})
                  </span>
                </td>
                <td className="text-[12px] text-slate-600">
                  {l.sequence_step > 0 ? `Step ${l.sequence_step} sent` : 'Not sent'}
                  {l.next_sequence_at && <div className="text-[11px] text-slate-400">Next: {new Date(l.next_sequence_at).toLocaleDateString()}</div>}
                </td>
                <td className="text-[12px]">
                  {l.fallback_channel ? <span className="rounded bg-amber-50 px-2 py-0.5 font-medium text-amber-800 uppercase text-[11px]">{l.fallback_channel}</span> : <span className="text-slate-400">—</span>}
                </td>
                <td onClick={e => e.stopPropagation()} className="space-x-1.5">
                  {l.whatsapp_number && l.whatsapp_draft && (
                    <a href={`https://wa.me/${l.whatsapp_number}?text=${encodeURIComponent(l.whatsapp_draft)}`} target="_blank" rel="noreferrer" onClick={() => api.logActivity(l.lead_id, { channel: 'whatsapp', event: 'opened_whatsapp', detail: 'Opened from Outreach Tracker', mark_contacted: true }).then(loadTrk)} className="inline-flex items-center gap-1 rounded border border-emerald-200 bg-emerald-50 px-2 py-1 text-[11px] font-medium text-emerald-700 hover:bg-emerald-100"><MessageCircle size={11} />WA</a>
                  )}
                  {l.public_business_phone && (
                    <a href={`tel:${l.public_business_phone}`} onClick={() => api.logActivity(l.lead_id, { channel: 'call', event: 'call_initiated', detail: `Dialed ${l.public_business_phone}` }).then(loadTrk)} className="inline-flex items-center gap-1 rounded border border-line bg-white px-2 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-50"><Phone size={11} />Call</a>
                  )}
                </td>
              </tr>
            ))}
            {data?.leads.length === 0 && <tr><td colSpan={5} className="py-16 text-center text-slate-500">No leads in this tracker stage yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default function App() {
  const [user, setUser] = useState<AuthUser | null>(null)
  const [authReady, setAuthReady] = useState(false)
  const [view, setView] = useState<'leads' | 'runs' | 'campaigns' | 'autopilot' | 'tracker'>('leads')
  const [leads, setLeads] = useState<Lead[]>([])
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [priority, setPriority] = useState('')
  const [country, setCountry] = useState('')
  const [sort, setSort] = useState('score_desc')
  const [mine, setMine] = useState(false)
  const [due, setDue] = useState(false)
  const [open, setOpen] = useState(false)
  const [toast, setToast] = useState('')
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState<Lead | null>(null)
  const [checked, setChecked] = useState<Set<string>>(new Set())
  const [job, setJob] = useState<BackgroundJob | null>(null)
  const [sum, setSum] = useState<Summary | null>(null)

  useEffect(() => {
    const onUnauth = () => setUser(null)
    window.addEventListener('sanna:unauth', onUnauth)
    if (getToken()) api.me().then(setUser).catch(() => setToken('')).finally(() => setAuthReady(true))
    else setAuthReady(true)
    return () => window.removeEventListener('sanna:unauth', onUnauth)
  }, [])

  const load = useCallback(() => {
    if (!user) return
    setLoading(true)
    api.leads({ ...(q && { q }), ...(status && { status }), ...(priority && { priority }), ...(country && { country }), sort, ...(mine && { mine: 'true' }), ...(due && { due: 'true' }) })
      .then(setLeads).finally(() => setLoading(false))
  }, [user, q, status, priority, country, sort, mine, due])
  useEffect(() => { const t = setTimeout(load, 200); return () => clearTimeout(t) }, [load])
  useEffect(() => { if (user) api.summary().then(setSum).catch(() => {}) }, [user, leads])

  useEffect(() => {
    if (!job || job.status !== 'running') return
    const t = setInterval(async () => {
      const j = await api.getJob(job.job_id)
      setJob(j)
      if (j.status !== 'running') {
        say(j.message || 'Background job finished')
        load()
      }
    }, 1500)
    return () => clearInterval(t)
  }, [job, load])

  const say = (m: string) => { setToast(m); setTimeout(() => setToast(''), 4000) }
  const pending = useMemo(() => leads.filter(l => l.record_status === 'new').length, [leads])
  const countries = useMemo(() => Array.from(new Set(leads.map(l => l.country).filter(Boolean))), [leads])

  if (!authReady) return <div className="min-h-screen grid place-items-center bg-[#E6E8EC] text-slate-500 text-sm">Loading workspace…</div>
  if (!user) return <Login onSuccess={u => { setUser(u); setView('leads') }} />

  const isAdmin = user.role === 'admin'
  const update = (u: Lead) => { setLeads(ls => ls.map(x => x.lead_id === u.lead_id ? u : x)); setSelected(u) }
  const startJob = async (ids?: string[]) => {
    try { setJob(await api.startResearchJob(ids, false)) } catch (e) { say((e as Error).message) }
  }
  const setLeadStatus = (l: Lead, record_status: string) =>
    api.patch(l.lead_id, { record_status }).then(u => setLeads(ls => ls.map(x => x.lead_id === u.lead_id ? u : x)))

  const filtered = !!(q || status || priority || country || mine || due)
  const exportQs = new URLSearchParams({ token: getToken(), ...(priority && { priority }), ...(status && { status }), ...(country && { country }) }).toString()
  const toggleAll = () => setChecked(c => c.size === leads.length ? new Set() : new Set(leads.map(l => l.lead_id)))
  const toggleOne = (id: string) => setChecked(c => { const n = new Set(c); n.has(id) ? n.delete(id) : n.add(id); return n })
  const selIds = Array.from(checked)

  return (
    <div className="min-h-screen">
      <Nav view={view} setView={setView} sum={sum} user={user} onLogout={() => { setToken(''); setUser(null) }} />
      <div className="lg:pl-60">
        <header className="flex flex-wrap items-center justify-between gap-4 px-6 pb-5 pt-6">
          <div className="min-w-0">
            <h1 className="text-[20px] font-semibold tracking-tight">{view === 'leads' ? 'Leads' : view === 'tracker' ? 'Outreach tracker' : view === 'autopilot' ? 'Autopilot & Webhooks' : view === 'campaigns' ? 'Campaigns & SMTP' : 'Discovery runs'}</h1>
            <p className="mt-1 text-[13px] text-slate-500">
              {view === 'leads' ? 'Pan-India & global businesses ranked by fit, with 5-channel outreach ready.' :
                view === 'tracker' ? 'Track sent emails, follow-ups, bounces, and reconnect via WhatsApp or Phone.' :
                  view === 'autopilot' ? 'Automated daily discovery, quality gate filtering, and inbound capture webhooks.' :
                    view === 'campaigns' ? 'Connect free SMTP accounts, manage team logins, and run follow-up sequences.' :
                      'History of lead-discovery batches, with counts and failures.'}
            </p>
          </div>
          <div className="flex flex-wrap shrink-0 items-center gap-2">
            {view === 'leads' && <>
              <button onClick={() => startJob()} disabled={job?.status === 'running' || pending === 0} className={btn}>
                {job?.status === 'running' ? <Loader2 size={14} className="animate-spin" /> : <FlaskConical size={14} />}
                Research &amp; score{pending > 0 && <span className="tnum rounded bg-slate-100 px-1.5 text-[11px] text-slate-600">{pending}</span>}
              </button>
              <button onClick={async () => { const r = await api.draftBatch(); say(r.drafted ? `Generated 5-channel drafts for ${r.drafted} leads` : 'All scored leads already have 5-channel drafts'); load() }} className={btn}>
                <Sparkles size={14} />Draft all
              </button>
              <a href={`/api/export?format=xlsx&${exportQs}`} className={btn}><Download size={14} />XLSX</a>
              <a href={`/api/export?format=csv&${exportQs}`} className={btn}><Download size={14} />CSV</a>
            </>}
            {isAdmin && <button onClick={() => setOpen(true)} className="inline-flex h-8 items-center gap-1.5 rounded-md bg-ink px-3 text-[13px] font-medium text-white hover:bg-slate-800"><Plus size={14} />New discovery</button>}
          </div>
        </header>

        <main className="space-y-4 px-6 pb-12">
          {sum?.spend?.daily_alert_triggered && (
            <div className="rounded-md border border-amber-200 bg-amber-50 px-4 py-2.5 text-[13px] text-amber-800">
              Daily API spend alert: ₹{sum.spend.today_inr} used today (threshold ₹{sum.spend.daily_alert_inr}).
            </div>
          )}
          {job && job.status === 'running' && (
            <div className="rounded-lg border border-line bg-white px-4 py-3 shadow-xs">
              <div className="flex justify-between text-[12px] font-medium"><span>Researching &amp; scoring leads in background…</span><span className="tnum">{job.done} / {job.total} ({job.ok} ok · {job.failed} failed)</span></div>
              <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-slate-100"><div className="h-full bg-ink transition-all" style={{ width: `${job.total ? (job.done / job.total) * 100 : 0}%` }} /></div>
            </div>
          )}

          {view === 'runs' ? <RunsView /> : view === 'tracker' ? <TrackerView onSelect={setSelected} /> : view === 'autopilot' && isAdmin ? <AutopilotView say={say} /> : view === 'campaigns' && isAdmin ? <CampaignsView say={say} onRefresh={load} /> : <>
            <div className="grid grid-cols-2 divide-x divide-line overflow-hidden rounded-lg border border-line bg-white shadow-xs lg:grid-cols-4">
              <Stat label="Total leads" value={sum?.total ?? '–'} hint={sum ? `${sum.today.saved} added today` : undefined} />
              <Stat label="Hot prospects" value={sum?.hot ?? '–'} hint={sum ? `${sum.warm} warm · ${sum.cold} cold` : undefined} />
              <Stat label="Public contact found" value={sum?.with_contact ?? '–'} hint={sum && sum.total ? `${Math.round((sum.with_contact / sum.total) * 100)}% coverage` : undefined} />
              <Stat label="Drafts / Sent" value={`${sum?.drafts ?? '–'} / ${sum?.sent ?? 0}`} hint={sum ? `${sum.qualified} scored` : undefined} />
            </div>

            {selIds.length > 0 && (
              <div className="flex flex-wrap items-center gap-2 rounded-lg border border-indigo-200 bg-indigo-50/70 px-3 py-2 text-[13px]">
                <span className="font-medium text-indigo-900">{selIds.length} selected</span>
                <button onClick={() => startJob(selIds)} className={btn}>Research &amp; score</button>
                <button onClick={async () => { const r = await api.draftBatch(selIds); say(`Drafted ${r.drafted} leads`); load() }} className={btn}>Draft 5-channel</button>
                <button onClick={async () => { const r = await api.sendBatch(selIds); say(`Sent ${r.sent} of ${r.attempted} emails`); load() }} className={btn}>Send Email</button>
                <button onClick={async () => { const o = prompt('Assign owner:', user.name); if (!o) return; await api.bulkUpdate(selIds, { owner: o }); say('Owner updated'); load() }} className={btn}>Assign owner</button>
                {isAdmin && <button onClick={async () => { if (!confirm(`Delete ${selIds.length} leads?`)) return; const r = await api.bulkDelete(selIds); setChecked(new Set()); say(`Deleted ${r.deleted} leads`); load() }} className="inline-flex h-8 items-center gap-1 rounded-md border border-rose-200 bg-white px-3 text-[13px] font-medium text-rose-600 hover:bg-rose-50"><Trash2 size={13} />Delete</button>}
                <button onClick={() => setChecked(new Set())} className="ml-auto text-xs text-slate-600 hover:text-ink">Clear selection</button>
              </div>
            )}

            <div className="flex flex-wrap items-center gap-2">
              <div className="relative">
                <Search size={14} className="absolute left-2.5 top-2.5 text-slate-400" />
                <input value={q} onChange={e => setQ(e.target.value)} placeholder="Search company, domain, city" className={`${field} w-56 pl-8`} />
              </div>
              <select value={sort} onChange={e => setSort(e.target.value)} className={field}><option value="score_desc">Sort: Top score</option><option value="newest">Sort: Newest</option></select>
              <select value={country} onChange={e => setCountry(e.target.value)} className={field}><option value="">Country: all</option>{countries.map(c => <option key={c}>{c}</option>)}</select>
              <select value={priority} onChange={e => setPriority(e.target.value)} className={field}><option value="">Priority: all</option><option>Hot</option><option>Warm</option><option>Cold</option></select>
              <select value={status} onChange={e => setStatus(e.target.value)} className={field}><option value="">Status: all</option>{STATUSES.map(s => <option key={s} value={s}>{label(s)}</option>)}</select>
              <button onClick={() => setMine(m => !m)} className={`h-8 rounded-md border px-2.5 text-[12px] font-medium ${mine ? 'border-ink bg-ink text-white' : 'border-line bg-white text-slate-600 hover:bg-slate-50'}`}>My leads</button>
              <button onClick={() => setDue(d => !d)} className={`h-8 rounded-md border px-2.5 text-[12px] font-medium ${due ? 'border-ink bg-ink text-white' : 'border-line bg-white text-slate-600 hover:bg-slate-50'}`}>Due today</button>
              {filtered && <button onClick={() => { setQ(''); setStatus(''); setPriority(''); setCountry(''); setMine(false); setDue(false) }} className="inline-flex h-8 items-center gap-1 px-2 text-[13px] text-slate-500 hover:text-ink"><X size={13} />Clear</button>}
              <span className="tnum ml-auto text-[12px] text-slate-500">{leads.length} {leads.length === 1 ? 'lead' : 'leads'}</span>
            </div>

            <div className="dt-wrap rounded-lg border border-line bg-white shadow-xs">
              <table className="dt min-w-[780px] text-[13px]">
                <colgroup><col style={{ width: 36 }} /><col style={{ width: '28%' }} /><col style={{ width: '21%' }} /><col style={{ width: '19%' }} /><col style={{ width: '15%' }} /><col style={{ width: '11%' }} /><col style={{ width: 28 }} /></colgroup>
                <thead className="border-b border-line bg-slate-50/70 text-[11px] font-medium uppercase tracking-wider text-slate-500">
                  <tr>
                    <th><input type="checkbox" checked={leads.length > 0 && checked.size === leads.length} onChange={toggleAll} /></th>
                    <th>Company</th><th>Recommended service</th><th>Contact</th><th>Score</th><th>Status</th><th />
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {loading && leads.length === 0 && Array.from({ length: 6 }).map((_, i) => <tr key={i}><td colSpan={7}><div className="h-8 animate-pulse rounded bg-slate-100" /></td></tr>)}
                  {leads.map(l => (
                    <tr key={l.lead_id} onClick={() => setSelected(l)} className="group cursor-pointer hover:bg-slate-50">
                      <td onClick={e => e.stopPropagation()}><input type="checkbox" checked={checked.has(l.lead_id)} onChange={() => toggleOne(l.lead_id)} /></td>
                      <td><div className="flex items-center gap-3"><Initials name={l.company_name} />
                        <div className="min-w-0"><div className="truncate font-medium">{l.company_name}</div><div className="truncate text-[12px] text-slate-500">{l.domain ?? 'No website'} · {[l.city, l.country].filter(Boolean).join(', ')}</div></div></div></td>
                      <td className="truncate text-slate-600">{l.recommended_sanna_service ?? <span className="text-slate-400">Not assessed</span>}</td>
                      <td className="truncate text-slate-600">{l.public_business_email || l.public_business_phone || (l.whatsapp_number ? `+${l.whatsapp_number}` : null) || <span className="text-slate-400">{l.last_checked_at ? 'None found' : 'Not checked'}</span>}</td>
                      <td><ScoreCell l={l} /></td>
                      <td onClick={e => e.stopPropagation()} className="!pl-2">
                        <div className="relative inline-flex items-center"><span className={`pointer-events-none absolute left-2 h-1.5 w-1.5 rounded-full ${STATUS_DOT[l.record_status] ?? 'bg-slate-400'}`} />
                          <select value={l.record_status} onChange={e => setLeadStatus(l, e.target.value)} className="h-7 cursor-pointer appearance-none rounded-md border border-transparent bg-transparent pl-5 pr-2 text-[12px] font-medium text-slate-700 hover:border-line hover:bg-white">{STATUSES.map(s => <option key={s} value={s}>{label(s)}</option>)}</select></div></td>
                      <td className="!pl-0 !pr-3 text-slate-300 group-hover:text-slate-500"><ChevronRight size={16} /></td>
                    </tr>
                  ))}
                  {!loading && leads.length === 0 && (
                    <tr><td colSpan={7} className="py-20 text-center">
                      <div className="mx-auto mb-3 grid h-10 w-10 place-items-center rounded-full bg-slate-100 text-slate-400"><Users size={18} /></div>
                      <div className="font-medium">{filtered ? 'No leads match your filters' : 'No leads yet'}</div>
                      <p className="mt-1 text-slate-500">{filtered ? 'Try clearing a filter.' : 'Start a discovery run to find businesses across India or globally.'}</p></td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </>}
        </main>
      </div>
      <DiscoveryDrawer open={open} onClose={() => setOpen(false)} onDone={m => { say(m); load() }} />
      <LeadDrawer lead={selected} isAdmin={isAdmin} onClose={() => setSelected(null)} onChange={update} />
      {toast && <div className="fixed bottom-6 left-1/2 z-50 flex -translate-x-1/2 items-center gap-2 rounded-md bg-ink px-4 py-2.5 text-[13px] text-white shadow-lg"><CircleAlert size={14} className="text-slate-300" />{toast}</div>}
    </div>
  )
}
