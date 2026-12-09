import { useCallback, useEffect, useMemo, useState } from 'react'
import { Plus, Search, ExternalLink, Sparkles, Users, Flame, Mail, Globe, Download, Loader2, FlaskConical } from 'lucide-react'
import { api, type Lead, type Summary } from './api'
import DiscoveryDrawer from './DiscoveryDrawer'
import LeadDrawer from './LeadDrawer'

const STATUSES = ['new', 'researched', 'research_failed', 'qualified', 'contacted', 'rejected']
const band: Record<string, string> = {
  Hot: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
  Warm: 'bg-amber-50 text-amber-700 ring-amber-600/20',
  Cold: 'bg-slate-100 text-slate-600 ring-slate-500/20',
}

function Kpi({ icon, label, value }: { icon: React.ReactNode; label: string; value: number | string }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 flex items-center gap-3">
      <div className="h-9 w-9 rounded-lg bg-indigo-50 text-indigo-600 grid place-items-center">{icon}</div>
      <div><div className="text-2xl font-semibold leading-none">{value}</div><div className="text-xs text-slate-500 mt-1">{label}</div></div>
    </div>
  )
}

export default function App() {
  const [leads, setLeads] = useState<Lead[]>([])
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [open, setOpen] = useState(false)
  const [toast, setToast] = useState('')
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState<Lead | null>(null)
  const [priority, setPriority] = useState('')
  const [batch, setBatch] = useState(false)
  const [sum, setSum] = useState<Summary | null>(null)
  useEffect(() => { api.summary().then(setSum).catch(() => {}) }, [leads, toast])

  const load = useCallback(() => {
    setLoading(true)
    api.leads({ ...(q && { q }), ...(status && { status }), ...(priority && { priority }) }).then(setLeads).finally(() => setLoading(false))
  }, [q, status, priority])
  useEffect(() => { const t = setTimeout(load, 200); return () => clearTimeout(t) }, [load])

  const stats = useMemo(() => ({
    total: leads.length,
    hot: leads.filter(l => l.priority_band === 'Hot').length,
    contact: leads.filter(l => l.public_business_email || l.public_business_phone).length,
    site: leads.filter(l => l.domain).length,
  }), [leads])

  const update = (u: Lead) => { setLeads(ls => ls.map(x => x.lead_id === u.lead_id ? u : x)); setSelected(u) }
  const runBatch = async () => {
    setBatch(true)
    try { const r = await api.researchBatch(); const s = await api.scoreBatch(); setToast(`Researched ${r.ok}/${r.attempted} · scored ${s.scored}`); load() }
    catch (e) { setToast((e as Error).message) } finally { setBatch(false); setTimeout(() => setToast(''), 4000) }
  }
  const setLeadStatus = (l: Lead, record_status: string) =>
    api.patch(l.lead_id, { record_status }).then(u => setLeads(ls => ls.map(x => x.lead_id === u.lead_id ? u : x)))

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/80 backdrop-blur">
        <div className="mx-auto max-w-7xl px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-2 font-semibold"><span className="h-7 w-7 rounded-lg bg-indigo-600 text-white grid place-items-center"><Sparkles size={15} /></span>Sanna Leads</div>
          <div className="flex items-center gap-2">
          <button onClick={runBatch} disabled={batch} className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium hover:bg-slate-50 disabled:opacity-60">{batch ? <Loader2 size={15} className="animate-spin" /> : <FlaskConical size={15} />}Research &amp; score new</button>
          <a href="/api/export?format=xlsx" className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium hover:bg-slate-50"><Download size={15} />XLSX</a>
          <a href="/api/export?format=csv" className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium hover:bg-slate-50"><Download size={15} />CSV</a>
          <button onClick={() => setOpen(true)} className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-indigo-700"><Plus size={16} />New discovery run</button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-6 py-6 space-y-5">
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <Kpi icon={<Users size={18} />} label="Total leads" value={stats.total} />
          <Kpi icon={<Flame size={18} />} label="Hot prospects" value={stats.hot} />
          <Kpi icon={<Mail size={18} />} label="With public contact" value={stats.contact} />
          <Kpi icon={<Globe size={18} />} label="With website" value={stats.site} />
        </div>
        {sum && <p className="rounded-lg border border-slate-200 bg-white px-4 py-2.5 text-xs text-slate-600">
          <b className="text-slate-900">Today</b> · {sum.today.runs} runs · {sum.today.fetched} fetched · {sum.today.saved} saved · {sum.today.duplicates} duplicates · {sum.today.failed} failed · est. API cost ₹{sum.today.est_cost_inr.toFixed(0)}
          <span className="mx-2 text-slate-300">|</span>{sum.researched} researched · {sum.qualified} scored · {sum.drafts} drafts · {sum.failed_research} research failures</p>}
        <div className="flex gap-3">
          <div className="relative flex-1 max-w-sm">
            <Search size={16} className="absolute left-3 top-2.5 text-slate-400" />
            <input value={q} onChange={e => setQ(e.target.value)} placeholder="Search company or domain" className="w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 py-2 text-sm outline-none focus:ring-2 focus:ring-indigo-500" />
          </div>
          <select value={priority} onChange={e => setPriority(e.target.value)} className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
            <option value="">All priorities</option><option>Hot</option><option>Warm</option><option>Cold</option>
          </select>
          <select value={status} onChange={e => setStatus(e.target.value)} className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm">
            <option value="">All statuses</option>{STATUSES.map(s => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
              <tr><th className="px-4 py-3">Company</th><th>Industry</th><th>Contact</th><th>Score</th><th>Status</th><th>Source</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading && Array.from({ length: 5 }).map((_, i) => <tr key={i}><td colSpan={6} className="px-4 py-4"><div className="h-4 rounded bg-slate-100 animate-pulse" /></td></tr>)}
              {!loading && leads.map(l => (
                <tr key={l.lead_id} onClick={() => setSelected(l)} className="hover:bg-slate-50/70 cursor-pointer">
                  <td className="px-4 py-3"><div className="font-medium">{l.company_name}</div>
                    <div className="font-mono text-xs text-slate-500">{l.domain ?? 'no website listed'}</div></td>
                  <td className="text-slate-600">{l.industry}</td>
                  <td className="text-xs text-slate-600">{l.public_business_phone || l.public_business_email || <span className="text-slate-400">not checked</span>}</td>
                  <td>{l.priority_band ? <span className={`rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${band[l.priority_band]}`}>{l.priority_band} · {l.score}</span> : <span className="text-xs text-slate-400">Not scored</span>}</td>
                  <td onClick={e => e.stopPropagation()}><select value={l.record_status} onChange={e => setLeadStatus(l, e.target.value)} className="rounded-md border border-slate-200 bg-transparent px-2 py-1 text-xs">{STATUSES.map(s => <option key={s}>{s}</option>)}</select></td>
                  <td onClick={e => e.stopPropagation()}><a href={l.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-xs text-indigo-600 hover:underline">{l.source_name}<ExternalLink size={12} /></a></td>
                </tr>
              ))}
              {!loading && leads.length === 0 && <tr><td colSpan={6} className="px-4 py-16 text-center text-slate-500">No leads yet. Start a discovery run to find Bengaluru businesses.</td></tr>}
            </tbody>
          </table>
        </div>
      </main>
      <DiscoveryDrawer open={open} onClose={() => setOpen(false)} onDone={m => { setToast(m); load(); setTimeout(() => setToast(''), 4000) }} />
      <LeadDrawer lead={selected} onClose={() => setSelected(null)} onChange={update} />
      {toast && <div className="fixed bottom-6 left-1/2 -translate-x-1/2 rounded-lg bg-slate-900 px-4 py-2.5 text-sm text-white shadow-lg">{toast}</div>}
    </div>
  )
}
