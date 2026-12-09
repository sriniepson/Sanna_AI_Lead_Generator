import { useEffect, useState } from 'react'
import { X, ExternalLink, Loader2, Copy, Check, Sparkles, FlaskConical, Gauge } from 'lucide-react'
import { api, type Lead } from './api'

const tabs = ['Overview', 'Score', 'Outreach'] as const
const STAGE = ['not_drafted', 'draft_ready', 'approved', 'sent_manually', 'opted_out']

export default function LeadDrawer({ lead, onClose, onChange }: { lead: Lead | null; onClose: () => void; onChange: (l: Lead) => void }) {
  const [tab, setTab] = useState<(typeof tabs)[number]>('Overview')
  const [busy, setBusy] = useState('')
  const [err, setErr] = useState('')
  const [copied, setCopied] = useState(false)
  const [subject, setSubject] = useState('')
  const [body, setBody] = useState('')
  const [owner, setOwner] = useState('')
  const [followUp, setFollowUp] = useState('')
  const [notes, setNotes] = useState('')
  useEffect(() => {
    setTab('Overview'); setErr('')
    setSubject(lead?.outreach_subject ?? ''); setBody(lead?.outreach_body ?? '')
    setOwner(lead?.owner ?? ''); setFollowUp(lead?.next_follow_up_date ?? ''); setNotes(lead?.notes ?? '')
  }, [lead?.lead_id, lead?.outreach_body, lead?.outreach_subject, lead?.owner, lead?.next_follow_up_date, lead?.notes])

  const run = async (name: string, fn: () => Promise<Lead>) => {
    setBusy(name); setErr('')
    try { onChange(await fn()) } catch (e) { setErr((e as Error).message) } finally { setBusy('') }
  }
  const open = !!lead
  const Btn = ({ n, icon, label, fn, disabled }: { n: string; icon: React.ReactNode; label: string; fn: () => Promise<Lead>; disabled?: boolean }) => (
    <button onClick={() => run(n, fn)} disabled={!!busy || disabled} className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium hover:bg-slate-50 disabled:opacity-50">
      {busy === n ? <Loader2 size={14} className="animate-spin" /> : icon}{label}</button>
  )
  return (
    <div className={`fixed inset-0 z-40 ${open ? '' : 'pointer-events-none'}`}>
      <div onClick={onClose} className={`absolute inset-0 bg-slate-900/30 transition-opacity ${open ? 'opacity-100' : 'opacity-0'}`} />
      <aside className={`absolute right-0 top-0 h-full w-[640px] max-w-full bg-white shadow-2xl border-l border-slate-200 flex flex-col transition-transform duration-300 ${open ? 'translate-x-0' : 'translate-x-full'}`}>
        {lead && <>
          <div className="p-6 pb-3 border-b border-slate-100">
            <div className="flex items-start justify-between gap-4">
              <div><h2 className="text-xl font-semibold">{lead.company_name}</h2>
                <p className="text-sm text-slate-500 mt-0.5">{lead.industry} · {lead.city}
                  {lead.company_website && <> · <a className="font-mono text-indigo-600 hover:underline" href={lead.company_website.startsWith('http') ? lead.company_website : 'https://' + lead.company_website} target="_blank" rel="noreferrer">{lead.domain}</a></>}</p></div>
              <button onClick={onClose} className="p-1.5 rounded-md hover:bg-slate-100"><X size={18} /></button>
            </div>
            <div className="flex gap-2 mt-4">
              <Btn n="r" icon={<FlaskConical size={14} />} label={lead.last_checked_at ? 'Re-research' : 'Research'} fn={() => api.research(lead.lead_id)} />
              <Btn n="s" icon={<Gauge size={14} />} label="Score" fn={() => api.score(lead.lead_id)} disabled={lead.record_status === 'new'} />
              <Btn n="d" icon={<Sparkles size={14} />} label="Draft email" fn={() => api.draft(lead.lead_id)} disabled={lead.score == null} />
            </div>
            {err && <p className="mt-3 text-sm text-rose-600 bg-rose-50 rounded-lg p-2.5">{err}</p>}
            <div className="flex gap-6 mt-4 -mb-3">
              {tabs.map(t => <button key={t} onClick={() => setTab(t)} className={`pb-3 text-sm font-medium border-b-2 ${tab === t ? 'border-ink text-ink' : 'border-transparent text-slate-500 hover:text-slate-800'}`}>{t}</button>)}
            </div>
          </div>
          <div className="flex-1 overflow-y-auto p-6 space-y-5 text-sm">
            {tab === 'Overview' && <>
              <Section title="Contact (public business details)">
                <Row k="Email" v={lead.public_business_email} /><Row k="Phone" v={lead.public_business_phone} />
                <Row k="Contact page" v={lead.contact_page_url} link /><Row k="Verification" v={lead.contact_verification_status.replace(/_/g, ' ')} />
              </Section>
              <Section title="Website">
                <Row k="Title" v={lead.website_title} /><Row k="Description" v={lead.meta_description} />
                {lead.social_links_if_public?.length > 0 && (
                  <div className="flex gap-3"><span className="w-28 shrink-0 text-slate-500">Public socials</span>
                    <div className="flex flex-wrap gap-2">{lead.social_links_if_public.map((u, i) => <a key={i} href={u} target="_blank" rel="noreferrer" className="text-indigo-600 hover:underline truncate max-w-[200px]">{new URL(u).hostname.replace(/^www\./, '')}</a>)}</div>
                  </div>
                )}
              </Section>
              <Section title="Observations">
                {lead.last_checked_at == null ? <p className="text-slate-500">Not checked yet. Run research to collect evidence.</p> :
                  lead.website_observations.length === 0 ? <p className="text-slate-500">No gaps detected on checked pages.</p> :
                    <ul className="space-y-2">{lead.website_observations.map((o, i) => <li key={i} className="flex justify-between gap-3 rounded-lg bg-amber-50/60 px-3 py-2"><span>{o.text}</span><a href={o.evidence} target="_blank" rel="noreferrer" className="shrink-0 text-indigo-600"><ExternalLink size={14} /></a></li>)}</ul>}
              </Section>
              <Section title="Source"><Row k={lead.source_name} v={lead.source_url} link /><Row k="Discovered" v={new Date(lead.discovered_at).toLocaleString()} /></Section>
              <Section title="Owner &amp; follow-up">
                <div className="grid grid-cols-2 gap-2.5">
                  <input value={owner} onChange={e => setOwner(e.target.value)} placeholder="Owner (e.g. Sowmya)" className="rounded-md border border-slate-200 px-2.5 py-1.5 text-sm" />
                  <input type="date" value={followUp} onChange={e => setFollowUp(e.target.value)} className="rounded-md border border-slate-200 px-2.5 py-1.5 text-sm" />
                </div>
                <textarea value={notes} onChange={e => setNotes(e.target.value)} rows={2} placeholder="Internal sales notes..." className="mt-2 w-full rounded-md border border-slate-200 px-2.5 py-1.5 text-sm" />
                <button onClick={() => run('crm', () => api.patch(lead.lead_id, { owner: owner || null, next_follow_up_date: followUp || null, notes: notes || null } as Partial<Lead>))} disabled={!!busy} className="mt-1.5 rounded-md border border-slate-300 bg-white px-3 py-1 text-xs font-medium hover:bg-slate-50">Save notes</button>
              </Section>
            </>}
            {tab === 'Score' && (lead.score == null ? <p className="text-slate-500">Not scored yet. Research the lead, then score it.</p> : <>
              <div className="flex items-baseline gap-3"><span className="text-4xl font-semibold">{lead.score}</span><span className="text-slate-500">/ 100 · {lead.priority_band}{lead.score_overridden_by_human && ' (human override)'}</span></div>
              <p className="rounded-md bg-slate-50 ring-1 ring-line text-slate-800 px-3 py-2">Recommended service: <b>{lead.recommended_sanna_service}</b></p>
              {lead.score_reasons.map((r, i) => <div key={i}>
                <div className="flex justify-between"><span className="font-medium">{r.criterion}</span><span className="font-mono text-xs">{r.points}/{r.max}</span></div>
                <div className="h-1.5 mt-1 rounded bg-slate-100"><div className="h-full rounded bg-ink" style={{ width: `${(r.points / r.max) * 100}%` }} /></div>
                <p className="text-xs text-slate-500 mt-1">{r.why}</p></div>)}
              <button onClick={() => { const v = prompt('Override score (0-100):', String(lead.score)); if (v === null) return; const why = prompt('Reason for override:') ?? ''; run('o', () => api.override(lead.lead_id, +v, why)) }} className="text-sm text-indigo-600 hover:underline">Override score…</button>
            </>)}
            {tab === 'Outreach' && (lead.outreach_status === 'not_drafted' ? <p className="text-slate-500">No draft yet. Score the lead, then click “Draft email”. Emails are never sent automatically.</p> : <>
              <input value={subject} onChange={e => setSubject(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 font-medium" />
              <textarea value={body} onChange={e => setBody(e.target.value)} rows={14} className="w-full rounded-lg border border-slate-300 px-3 py-2 leading-relaxed" />
              <div className="flex items-center gap-3">
                <button onClick={() => { navigator.clipboard.writeText(`Subject: ${subject}\n\n${body}`); setCopied(true); setTimeout(() => setCopied(false), 1500) }} className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 font-medium hover:bg-slate-50">{copied ? <Check size={14} /> : <Copy size={14} />}{copied ? 'Copied' : 'Copy'}</button>
                <button onClick={() => run('sv', () => api.patch(lead.lead_id, { outreach_subject: subject, outreach_body: body } as Partial<Lead>))} className="rounded-md bg-ink px-3 py-1.5 font-medium text-white hover:bg-slate-800">Save edits</button>
                <select value={lead.outreach_status} onChange={e => run('st', () => api.patch(lead.lead_id, { outreach_status: e.target.value }))} className="ml-auto rounded-md border border-slate-200 px-2 py-1.5">{STAGE.map(s => <option key={s} value={s}>{s.replace(/_/g, ' ')}</option>)}</select>
              </div>
            </>)}
          </div>
        </>}
      </aside>
    </div>
  )
}

const Section = ({ title, children }: { title: string; children: React.ReactNode }) =>
  <section><h3 className="text-xs font-semibold uppercase tracking-wide text-slate-400 mb-2">{title}</h3><div className="space-y-1.5">{children}</div></section>
const Row = ({ k, v, link }: { k: string; v?: string | null; link?: boolean }) =>
  <div className="flex gap-3"><span className="w-28 shrink-0 text-slate-500">{k}</span>
    {v ? (link ? <a href={v} target="_blank" rel="noreferrer" className="text-indigo-600 hover:underline break-all">{v}</a> : <span className="break-words">{v}</span>) : <span className="text-slate-400">not found / not checked</span>}</div>
