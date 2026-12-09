import { useCallback, useEffect, useMemo, useState } from 'react'
import { Plus, Search, Download, Loader2, FlaskConical, Users, History, ChevronRight, Sparkles, X, CircleAlert } from 'lucide-react'
import { api, type Lead, type Run, type Summary } from './api'
import DiscoveryDrawer from './DiscoveryDrawer'
import LeadDrawer from './LeadDrawer'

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

function Nav({ view, setView, sum }: { view: string; setView: (v: 'leads' | 'runs') => void; sum: Summary | null }) {
  const item = (id: 'leads' | 'runs', icon: React.ReactNode, text: string) => (
    <button onClick={() => setView(id)} className={`flex h-8 w-full items-center gap-2.5 rounded-md px-2.5 text-[13px] font-medium ${view === id ? 'bg-white text-ink shadow-xs ring-1 ring-line' : 'text-slate-600 hover:bg-white/60'}`}>{icon}{text}</button>
  )
  return (
    <aside className="fixed inset-y-0 left-0 hidden w-52 flex-col border-r border-line bg-[#f1f3f6] p-3 lg:flex">
      <div className="mb-5 flex items-center gap-2 px-2 pt-1">
        <div className="grid h-7 w-7 place-items-center rounded-md bg-ink text-white"><Sparkles size={14} /></div>
        <div className="leading-tight"><div className="text-[13px] font-semibold">Sanna Leads</div><div className="text-[11px] text-slate-500">Sales intelligence</div></div>
      </div>
      <nav className="space-y-1">{item('leads', <Users size={15} />, 'Leads')}{item('runs', <History size={15} />, 'Discovery runs')}</nav>
      <div className="mt-auto space-y-2">
        {sum?.spend && (
          <div className="rounded-md border border-line bg-white px-3 py-2 text-[11px] text-slate-600">
            <div className="flex justify-between font-medium"><span>Monthly spend</span><span className="tnum">₹{sum.spend.month_inr} / ₹{sum.spend.monthly_cap_inr}</span></div>
            <div className="mt-1.5 h-1 overflow-hidden rounded-full bg-slate-100"><div className="h-full bg-ink" style={{ width: `${Math.min(100, (sum.spend.month_inr / sum.spend.monthly_cap_inr) * 100)}%` }} /></div>
          </div>
        )}
        <div className="rounded-md border border-line bg-white p-3 text-[11px] leading-relaxed text-slate-500">Public business data only. Emails are drafted for review and never sent automatically.</div>
      </div>
    </aside>
  )
}

function RunsView() {
  const [runs, setRuns] = useState<Run[] | null>(null)
  useEffect(() => { api.runs().then(setRuns) }, [])
  return (
    <div className="dt-wrap rounded-lg border border-line bg-white shadow-xs">
      <table className="dt min-w-[860px] text-[13px]">
        <thead className="border-b border-line bg-slate-50/70 text-[11px] font-medium uppercase tracking-wider text-slate-500">
          <tr><th style={{ width: 190 }}>Started</th><th>Industry</th><th style={{ width: 130 }}>Source</th><th className="num" style={{ width: 90 }}>Fetched</th><th className="num" style={{ width: 90 }}>Saved</th><th className="num" style={{ width: 100 }}>Duplicates</th><th className="num" style={{ width: 80 }}>Failed</th><th style={{ width: 120 }}>Status</th></tr>
        </thead>
        <tbody className="divide-y divide-line">
          {runs?.map(r => (
            <tr key={r.run_id}><td className="tnum text-slate-600">{new Date(r.started_at + 'Z').toLocaleString()}</td><td>{r.industry}</td><td className="text-slate-600">{r.source_name}</td>
              <td className="tnum num">{r.fetched}</td><td className="tnum num font-medium">{r.saved}</td><td className="tnum num">{r.duplicates}</td><td className="tnum num">{r.failed}</td>
              <td><span className={`inline-flex items-center gap-1.5 text-[12px] font-medium ${r.status === 'completed' ? 'text-emerald-700' : 'text-rose-700'}`}><span className={`h-1.5 w-1.5 rounded-full ${r.status === 'completed' ? 'bg-emerald-500' : 'bg-rose-500'}`} />{label(r.status)}</span></td></tr>
          ))}
          {runs?.length === 0 && <tr><td colSpan={8} className="py-16 text-center text-slate-500">No runs yet.</td></tr>}
        </tbody>
      </table>
    </div>
  )
}

export default function App() {
  const [view, setView] = useState<'leads' | 'runs'>('leads')
  const [leads, setLeads] = useState<Lead[]>([])
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [priority, setPriority] = useState('')
  const [open, setOpen] = useState(false)
  const [toast, setToast] = useState('')
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState<Lead | null>(null)
  const [batch, setBatch] = useState(false)
  const [sum, setSum] = useState<Summary | null>(null)

  const load = useCallback(() => {
    setLoading(true)
    api.leads({ ...(q && { q }), ...(status && { status }), ...(priority && { priority }) }).then(setLeads).finally(() => setLoading(false))
  }, [q, status, priority])
  useEffect(() => { const t = setTimeout(load, 200); return () => clearTimeout(t) }, [load])
  useEffect(() => { api.summary().then(setSum).catch(() => {}) }, [leads])

  const say = (m: string) => { setToast(m); setTimeout(() => setToast(''), 4000) }
  const update = (u: Lead) => { setLeads(ls => ls.map(x => x.lead_id === u.lead_id ? u : x)); setSelected(u) }
  const runBatch = async () => {
    setBatch(true)
    try { const r = await api.researchBatch(); const s = await api.scoreBatch(); say(`Researched ${r.ok} of ${r.attempted} · scored ${s.scored}`); load() }
    catch (e) { say((e as Error).message) } finally { setBatch(false) }
  }
  const setLeadStatus = (l: Lead, record_status: string) =>
    api.patch(l.lead_id, { record_status }).then(u => setLeads(ls => ls.map(x => x.lead_id === u.lead_id ? u : x)))
  const filtered = !!(q || status || priority)
  const pending = useMemo(() => leads.filter(l => l.record_status === 'new').length, [leads])

  return (
    <div className="min-h-screen">
      <Nav view={view} setView={setView} sum={sum} />
      <div className="lg:pl-52">
        <header className="flex flex-wrap items-center justify-between gap-4 px-6 pb-5 pt-6">
          <div className="min-w-0">
            <h1 className="text-[20px] font-semibold tracking-tight">{view === 'leads' ? 'Leads' : 'Discovery runs'}</h1>
            <p className="mt-1 text-[13px] text-slate-500">{view === 'leads' ? 'Bengaluru businesses ranked by fit for Sanna’s services, with evidence for every score.' : 'History of lead-discovery batches, with counts and failures.'}</p>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {view === 'leads' && <>
              <button onClick={runBatch} disabled={batch || pending === 0} className={btn} title="Research and score all new leads">{batch ? <Loader2 size={14} className="animate-spin" /> : <FlaskConical size={14} />}Research &amp; score{pending > 0 && <span className="tnum rounded bg-slate-100 px-1.5 text-[11px] text-slate-600">{pending}</span>}</button>
              <a href="/api/export?format=xlsx" className={btn}><Download size={14} />XLSX</a>
              <a href="/api/export?format=csv" className={btn}><Download size={14} />CSV</a>
            </>}
            <button onClick={() => setOpen(true)} className="inline-flex h-8 items-center gap-1.5 rounded-md bg-ink px-3 text-[13px] font-medium text-white hover:bg-slate-800"><Plus size={14} />New discovery</button>
          </div>
        </header>

        <main className="space-y-4 px-6 pb-12">
          {view === 'runs' ? <RunsView /> : <>
            <div className="grid grid-cols-2 divide-x divide-line overflow-hidden rounded-lg border border-line bg-white shadow-xs lg:grid-cols-4">
              <Stat label="Total leads" value={sum?.total ?? '–'} hint={sum ? `${sum.today.saved} added today` : undefined} />
              <Stat label="Hot prospects" value={sum?.hot ?? '–'} hint={sum ? `${sum.warm} warm · ${sum.cold} cold` : undefined} />
              <Stat label="Public contact found" value={sum?.with_contact ?? '–'} hint={sum && sum.total ? `${Math.round((sum.with_contact / sum.total) * 100)}% coverage` : undefined} />
              <Stat label="Drafts for review" value={sum?.drafts ?? '–'} hint={sum ? `${sum.qualified} scored` : undefined} />
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <div className="relative">
                <Search size={14} className="absolute left-2.5 top-2.5 text-slate-400" />
                <input value={q} onChange={e => setQ(e.target.value)} placeholder="Search company or domain" className={`${field} w-64 pl-8`} />
              </div>
              <select value={priority} onChange={e => setPriority(e.target.value)} className={field}><option value="">Priority: all</option><option>Hot</option><option>Warm</option><option>Cold</option></select>
              <select value={status} onChange={e => setStatus(e.target.value)} className={field}><option value="">Status: all</option>{STATUSES.map(s => <option key={s} value={s}>{label(s)}</option>)}</select>
              {filtered && <button onClick={() => { setQ(''); setStatus(''); setPriority('') }} className="inline-flex h-8 items-center gap-1 px-2 text-[13px] text-slate-500 hover:text-ink"><X size={13} />Clear</button>}
              <span className="tnum ml-auto text-[12px] text-slate-500">{leads.length} {leads.length === 1 ? 'lead' : 'leads'}</span>
            </div>

            <div className="dt-wrap rounded-lg border border-line bg-white shadow-xs">
              <table className="dt min-w-[740px] text-[13px]">
                <colgroup><col style={{ width: '30%' }} /><col style={{ width: '22%' }} /><col style={{ width: '19%' }} /><col style={{ width: '15%' }} /><col style={{ width: '11%' }} /><col style={{ width: 28 }} /></colgroup>
                <thead className="border-b border-line bg-slate-50/70 text-[11px] font-medium uppercase tracking-wider text-slate-500">
                  <tr><th>Company</th><th>Recommended service</th><th>Contact</th><th>Score</th><th>Status</th><th /></tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {loading && leads.length === 0 && Array.from({ length: 6 }).map((_, i) => <tr key={i}><td colSpan={6}><div className="h-8 animate-pulse rounded bg-slate-100" /></td></tr>)}
                  {leads.map(l => (
                    <tr key={l.lead_id} onClick={() => setSelected(l)} className="group cursor-pointer hover:bg-slate-50">
                      <td><div className="flex items-center gap-3"><Initials name={l.company_name} />
                        <div className="min-w-0"><div className="truncate font-medium">{l.company_name}</div><div className="truncate text-[12px] text-slate-500">{l.domain ?? 'No website listed'} · {l.industry}</div></div></div></td>
                      <td className="truncate text-slate-600">{l.recommended_sanna_service ?? <span className="text-slate-400">Not assessed</span>}</td>
                      <td className="truncate text-slate-600">{l.public_business_email || l.public_business_phone || <span className="text-slate-400">{l.last_checked_at ? 'None found' : 'Not checked'}</span>}</td>
                      <td><ScoreCell l={l} /></td>
                      <td onClick={e => e.stopPropagation()} className="!pl-2">
                        <div className="relative inline-flex items-center"><span className={`pointer-events-none absolute left-2 h-1.5 w-1.5 rounded-full ${STATUS_DOT[l.record_status] ?? 'bg-slate-400'}`} />
                          <select value={l.record_status} onChange={e => setLeadStatus(l, e.target.value)} className="h-7 cursor-pointer appearance-none rounded-md border border-transparent bg-transparent pl-5 pr-2 text-[12px] font-medium text-slate-700 hover:border-line hover:bg-white">{STATUSES.map(s => <option key={s} value={s}>{label(s)}</option>)}</select></div></td>
                      <td className="!pl-0 !pr-3 text-slate-300 group-hover:text-slate-500"><ChevronRight size={16} /></td>
                    </tr>
                  ))}
                  {!loading && leads.length === 0 && (
                    <tr><td colSpan={6} className="py-20 text-center">
                      <div className="mx-auto mb-3 grid h-10 w-10 place-items-center rounded-full bg-slate-100 text-slate-400"><Users size={18} /></div>
                      <div className="font-medium">{filtered ? 'No leads match your filters' : 'No leads yet'}</div>
                      <p className="mt-1 text-slate-500">{filtered ? 'Try clearing a filter.' : 'Start a discovery run to find Bengaluru businesses.'}</p></td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </>}
        </main>
      </div>
      <DiscoveryDrawer open={open} onClose={() => setOpen(false)} onDone={m => { say(m); load() }} />
      <LeadDrawer lead={selected} onClose={() => setSelected(null)} onChange={update} />
      {toast && <div className="fixed bottom-6 left-1/2 z-50 flex -translate-x-1/2 items-center gap-2 rounded-md bg-ink px-4 py-2.5 text-[13px] text-white shadow-lg"><CircleAlert size={14} className="text-slate-300" />{toast}</div>}
    </div>
  )
}
