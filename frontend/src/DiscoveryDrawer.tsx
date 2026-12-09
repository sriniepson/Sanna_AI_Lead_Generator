import { useEffect, useState } from 'react'
import { X, Search, Loader2 } from 'lucide-react'
import { api } from './api'

export default function DiscoveryDrawer({ open, onClose, onDone }: { open: boolean; onClose: () => void; onDone: (msg: string) => void }) {
  const [industries, setIndustries] = useState<string[]>([])
  const [industry, setIndustry] = useState('')
  const [keywords, setKeywords] = useState('')
  const [limit, setLimit] = useState(25)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  useEffect(() => { api.industries().then(i => { setIndustries(i); setIndustry(i[0]) }).catch(() => {}) }, [])

  const submit = async () => {
    setBusy(true); setErr('')
    try {
      const r = await api.startRun({ industry, city: 'Bengaluru', keywords: keywords.split(',').map(s => s.trim()).filter(Boolean), limit })
      if (r.status === 'failed') throw new Error(r.error || 'Source failed')
      onDone(`${r.saved} new leads saved · ${r.duplicates} duplicates skipped`); onClose()
    } catch (e) { setErr((e as Error).message) } finally { setBusy(false) }
  }
  return (
    <div className={`fixed inset-0 z-40 ${open ? '' : 'pointer-events-none'}`}>
      <div onClick={onClose} className={`absolute inset-0 bg-slate-900/30 transition-opacity ${open ? 'opacity-100' : 'opacity-0'}`} />
      <aside className={`absolute right-0 top-0 h-full w-[420px] bg-white shadow-2xl border-l border-slate-200 p-6 flex flex-col gap-5 transition-transform duration-300 ${open ? 'translate-x-0' : 'translate-x-full'}`}>
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">New discovery run</h2>
          <button onClick={onClose} className="p-1.5 rounded-md hover:bg-slate-100"><X size={18} /></button>
        </div>
        <label className="text-sm font-medium">Target industry
          <select value={industry} onChange={e => setIndustry(e.target.value)} className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:ring-2 focus:ring-brand/20 focus:border-brand outline-none">
            {industries.map(i => <option key={i}>{i}</option>)}
          </select>
        </label>
        <label className="text-sm font-medium">Location
          <input value="Bengaluru" disabled className="mt-1.5 w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-500" />
        </label>
        <label className="text-sm font-medium">Keywords <span className="text-slate-400 font-normal">(optional, comma separated)</span>
          <input value={keywords} onChange={e => setKeywords(e.target.value)} placeholder="e.g. dental, diagnostics" className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:ring-2 focus:ring-brand/20 focus:border-brand outline-none" />
        </label>
        <label className="text-sm font-medium">Result limit: <span className="font-mono">{limit}</span>
          <input type="range" min={5} max={100} step={5} value={limit} onChange={e => setLimit(+e.target.value)} className="mt-2 w-full accent-slate-900" />
        </label>
        {err && <p className="text-sm text-rose-600 bg-rose-50 rounded-lg p-3">{err}</p>}
        <p className="text-xs text-slate-500">Source: OpenStreetMap (open data). Only public business records are saved, with source URL and timestamp.</p>
        <button onClick={submit} disabled={busy || !industry} className="mt-auto inline-flex items-center justify-center gap-2 rounded-lg bg-ink text-white py-2.5 text-sm font-medium hover:bg-slate-800 disabled:opacity-60">
          {busy ? <><Loader2 size={16} className="animate-spin" /> Discovering… (up to 60s)</> : <><Search size={16} /> Run discovery</>}
        </button>
      </aside>
    </div>
  )
}
