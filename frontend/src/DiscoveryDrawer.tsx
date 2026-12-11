import { useEffect, useState } from 'react'
import { X, Search, Loader2 } from 'lucide-react'
import { api } from './api'

const COUNTRIES = ['India', 'United Arab Emirates', 'United States', 'United Kingdom', 'Singapore', 'Australia', 'Canada', 'Global']

export default function DiscoveryDrawer({ open, onClose, onDone }: { open: boolean; onClose: () => void; onDone: (msg: string) => void }) {
  const [industries, setIndustries] = useState<string[]>([])
  const [industry, setIndustry] = useState('')
  const [country, setCountry] = useState('India')
  const [state, setState] = useState('')
  const [city, setCity] = useState('')
  const [keywords, setKeywords] = useState('')
  const [adapter, setAdapter] = useState('all')
  const [limit, setLimit] = useState(50)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  useEffect(() => { api.industries().then(i => { setIndustries(i); setIndustry(i[0]) }).catch(() => {}) }, [])

  const submit = async () => {
    setBusy(true); setErr('')
    try {
      const r = await api.startRun({
        industry,
        country: country === 'Global' ? '' : country,
        state: state.trim(),
        city: city.trim(),
        keywords: keywords.split(',').map(s => s.trim()).filter(Boolean),
        limit,
        adapter,
      })
      if (r.status === 'failed') throw new Error(r.error || 'Source failed')
      onDone(`${r.saved} new leads saved · ${r.duplicates} duplicates skipped`); onClose()
    } catch (e) { setErr((e as Error).message) } finally { setBusy(false) }
  }
  return (
    <div className={`fixed inset-0 z-40 ${open ? '' : 'pointer-events-none'}`}>
      <div onClick={onClose} className={`absolute inset-0 bg-slate-900/30 transition-opacity ${open ? 'opacity-100' : 'opacity-0'}`} />
      <aside className={`absolute right-0 top-0 h-full w-[440px] max-w-full overflow-y-auto bg-white shadow-2xl border-l border-slate-200 p-6 flex flex-col gap-4 transition-transform duration-300 ${open ? 'translate-x-0' : 'translate-x-full'}`}>
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">New discovery run</h2>
          <button onClick={onClose} className="p-1.5 rounded-md hover:bg-slate-100"><X size={18} /></button>
        </div>
        <label className="text-sm font-medium">Target industry
          <select value={industry} onChange={e => setIndustry(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:ring-2 focus:ring-brand/20 focus:border-brand outline-none">
            {industries.map(i => <option key={i}>{i}</option>)}
          </select>
        </label>
        <div className="grid grid-cols-2 gap-3">
          <label className="text-sm font-medium">Country
            <select value={country} onChange={e => setCountry(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:ring-2 focus:ring-brand/20 focus:border-brand outline-none">
              {COUNTRIES.map(c => <option key={c}>{c}</option>)}
            </select>
          </label>
          <label className="text-sm font-medium">State / Region <span className="text-slate-400 font-normal">(opt)</span>
            <input value={state} onChange={e => setState(e.target.value)} placeholder="e.g. Maharashtra" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:ring-2 focus:ring-brand/20 focus:border-brand outline-none" />
          </label>
        </div>
        <label className="text-sm font-medium">City <span className="text-slate-400 font-normal">(optional — leave blank for country/state-wide)</span>
          <input value={city} onChange={e => setCity(e.target.value)} placeholder="e.g. Mumbai, Bengaluru, Dubai, London" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:ring-2 focus:ring-brand/20 focus:border-brand outline-none" />
        </label>
        <label className="text-sm font-medium">Source (₹0 free tier)
          <select value={adapter} onChange={e => setAdapter(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:ring-2 focus:ring-brand/20 focus:border-brand outline-none">
            <option value="all">All Free Sources (Web Search + OpenStreetMap)</option>
            <option value="duckduckgo">Web Search (DuckDuckGo — best for B2B &amp; global)</option>
            <option value="openstreetmap">OpenStreetMap (best for local clinics/retail)</option>
          </select>
        </label>
        <label className="text-sm font-medium">Keywords <span className="text-slate-400 font-normal">(optional, comma separated)</span>
          <input value={keywords} onChange={e => setKeywords(e.target.value)} placeholder="e.g. dental, b2b, SaaS, logistics" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:ring-2 focus:ring-brand/20 focus:border-brand outline-none" />
        </label>
        <label className="text-sm font-medium">Result limit: <span className="font-mono">{limit}</span>
          <input type="range" min={10} max={500} step={10} value={limit} onChange={e => setLimit(+e.target.value)} className="mt-2 w-full accent-slate-900" />
        </label>
        {err && <p className="text-sm text-rose-600 bg-rose-50 rounded-lg p-3">{err}</p>}
        <p className="text-xs text-slate-500">100% free public sources. Aggregators (Justdial, Practo, etc.) are filtered out automatically.</p>
        <button onClick={submit} disabled={busy || !industry} className="mt-auto inline-flex items-center justify-center gap-2 rounded-lg bg-ink text-white py-2.5 text-sm font-medium hover:bg-slate-800 disabled:opacity-60">
          {busy ? <><Loader2 size={16} className="animate-spin" /> Discovering… (may take 30–60s)</> : <><Search size={16} /> Run discovery</>}
        </button>
      </aside>
    </div>
  )
}
