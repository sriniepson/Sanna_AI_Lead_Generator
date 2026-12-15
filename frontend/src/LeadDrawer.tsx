import { useEffect, useState } from 'react'
import { X, ExternalLink, Loader2, Copy, Check, Sparkles, FlaskConical, Gauge, Send, Phone, MessageCircle, Share2, Globe } from 'lucide-react'
import { api, type Lead, type LeadActivity } from './api'

const tabs = ['Overview', 'Score', 'Outreach', 'Activity'] as const
const STAGE = ['not_drafted', 'draft_ready', 'approved', 'sent', 'sent_manually', 'opted_out']
const CALL_OUTCOMES = ['', 'No Answer', 'Callback Requested', 'Interested', 'Not Interested', 'Wrong Number']

export default function LeadDrawer({ lead, isAdmin, onClose, onChange }: { lead: Lead | null; isAdmin: boolean; onClose: () => void; onChange: (l: Lead) => void }) {
  const [tab, setTab] = useState<(typeof tabs)[number]>('Overview')
  const [busy, setBusy] = useState('')
  const [err, setErr] = useState('')
  const [copied, setCopied] = useState('')
  const [subject, setSubject] = useState('')
  const [body, setBody] = useState('')
  const [wa, setWa] = useState('')
  const [callScript, setCallScript] = useState('')
  const [socialDm, setSocialDm] = useState('')
  const [callOutcome, setCallOutcome] = useState('')
  const [owner, setOwner] = useState('')
  const [followUp, setFollowUp] = useState('')
  const [notes, setNotes] = useState('')
  const [acts, setActs] = useState<LeadActivity[]>([])

  useEffect(() => {
    setTab('Overview'); setErr('')
    setSubject(lead?.outreach_subject ?? ''); setBody(lead?.outreach_body ?? '')
    setWa(lead?.whatsapp_draft ?? ''); setCallScript(lead?.call_script ?? ''); setSocialDm(lead?.social_dm_draft ?? '')
    setCallOutcome(lead?.call_outcome ?? '')
    setOwner(lead?.owner ?? ''); setFollowUp(lead?.next_follow_up_date ?? ''); setNotes(lead?.notes ?? '')
    if (lead?.lead_id) api.activities(lead.lead_id).then(setActs).catch(() => setActs([]))
  }, [lead?.lead_id, lead?.outreach_body, lead?.outreach_subject, lead?.whatsapp_draft, lead?.call_script, lead?.social_dm_draft, lead?.call_outcome, lead?.owner, lead?.next_follow_up_date, lead?.notes])

  const run = async (name: string, fn: () => Promise<Lead>) => {
    setBusy(name); setErr('')
    try { onChange(await fn()) } catch (e) { setErr((e as Error).message) } finally { setBusy('') }
  }
  const copy = (k: string, text: string) => {
    navigator.clipboard.writeText(text); setCopied(k); setTimeout(() => setCopied(''), 1500)
  }
  const open = !!lead
  const Btn = ({ n, icon, label, fn, disabled }: { n: string; icon: React.ReactNode; label: string; fn: () => Promise<Lead>; disabled?: boolean }) => (
    <button onClick={() => run(n, fn)} disabled={!!busy || disabled} className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium hover:bg-slate-50 disabled:opacity-50">
      {busy === n ? <Loader2 size={14} className="animate-spin" /> : icon}{label}</button>
  )
  const waHref = lead?.whatsapp_number ? `https://wa.me/${lead.whatsapp_number}?text=${encodeURIComponent(wa)}` : null

  return (
    <div className={`fixed inset-0 z-40 ${open ? '' : 'pointer-events-none'}`}>
      <div onClick={onClose} className={`absolute inset-0 bg-slate-900/30 transition-opacity ${open ? 'opacity-100' : 'opacity-0'}`} />
      <aside className={`absolute right-0 top-0 h-full w-[660px] max-w-full bg-white shadow-2xl border-l border-slate-200 flex flex-col transition-transform duration-300 ${open ? 'translate-x-0' : 'translate-x-full'}`}>
        {lead && <>
          <div className="p-6 pb-3 border-b border-slate-100">
            <div className="flex items-start justify-between gap-4">
              <div><h2 className="text-xl font-semibold">{lead.company_name}</h2>
                <p className="text-sm text-slate-500 mt-0.5">{lead.industry} · {[lead.city, lead.state, lead.country].filter(Boolean).join(', ')}
                  {lead.company_website && <> · <a className="font-mono text-indigo-600 hover:underline" href={lead.company_website.startsWith('http') ? lead.company_website : 'https://' + lead.company_website} target="_blank" rel="noreferrer">{lead.domain}</a></>}</p></div>
              <button onClick={onClose} className="p-1.5 rounded-md hover:bg-slate-100"><X size={18} /></button>
            </div>
            <div className="flex flex-wrap gap-2 mt-4">
              <Btn n="r" icon={<FlaskConical size={14} />} label={lead.last_checked_at ? 'Re-research' : 'Research'} fn={() => api.research(lead.lead_id, true)} />
              <Btn n="s" icon={<Gauge size={14} />} label="Score" fn={() => api.score(lead.lead_id)} disabled={lead.record_status === 'new'} />
              <Btn n="d" icon={<Sparkles size={14} />} label="Draft 5-channel" fn={() => api.draft(lead.lead_id)} disabled={lead.score == null} />
            </div>
            {err && <p className="mt-3 text-sm text-rose-600 bg-rose-50 rounded-lg p-2.5 break-words">{err}</p>}
            <div className="flex gap-6 mt-4 -mb-3">
              {tabs.map(t => <button key={t} onClick={() => setTab(t)} className={`pb-3 text-sm font-medium border-b-2 ${tab === t ? 'border-ink text-ink' : 'border-transparent text-slate-500 hover:text-slate-800'}`}>{t}</button>)}
            </div>
          </div>
          <div className="flex-1 overflow-y-auto p-6 space-y-5 text-sm">
            {tab === 'Overview' && <>
              <Section title="Contact (public business details)">
                <Row k="Email" v={lead.public_business_email ? `${lead.public_business_email} (${lead.email_verification_status.replace(/_/g, ' ')})` : null} />
                <Row k="Phone" v={lead.public_business_phone} />
                <Row k="WhatsApp" v={lead.whatsapp_number ? `+${lead.whatsapp_number}` : null} />
                <Row k="Contact page" v={lead.contact_page_url} link />
                <Row k="Verification" v={lead.contact_verification_status.replace(/_/g, ' ')} />
              </Section>
              <Section title="Website & Tech Signals">
                <Row k="Title" v={lead.website_title} /><Row k="Description" v={lead.meta_description} />
                <Row k="Mobile speed" v={lead.pagespeed_mobile != null ? `${lead.pagespeed_mobile} / 100` : null} />
                <Row k="Tech stack" v={lead.tech_stack?.length ? lead.tech_stack.join(', ') : null} />
                <Row k="Ad pixels" v={lead.ad_pixels?.length ? lead.ad_pixels.join(', ') : null} />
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
              {lead.quality_status && lead.quality_status !== 'pending' && (
                <p className={`rounded-md px-3 py-2 text-xs font-medium ${lead.quality_status === 'qualified_high_intent' ? 'bg-emerald-50 text-emerald-800' : 'bg-amber-50 text-amber-800'}`}>
                  Quality Gate: {lead.quality_status.replace(/_/g, ' ')} {lead.quality_reason ? `— ${lead.quality_reason}` : ''}
                </p>
              )}
              {lead.score_reasons.map((r, i) => <div key={i}>
                <div className="flex justify-between"><span className="font-medium">{r.criterion}</span><span className="font-mono text-xs">{r.points}/{r.max}</span></div>
                <div className="h-1.5 mt-1 rounded bg-slate-100"><div className="h-full rounded bg-ink" style={{ width: `${(r.points / r.max) * 100}%` }} /></div>
                <p className="text-xs text-slate-500 mt-1">{r.why}</p></div>)}
              {isAdmin && <button onClick={() => { const v = prompt('Override score (0-100):', String(lead.score)); if (v === null) return; const why = prompt('Reason for override:') ?? ''; run('o', () => api.override(lead.lead_id, +v, why)) }} className="text-sm text-indigo-600 hover:underline">Override score…</button>}
            </>)}
            {tab === 'Outreach' && (lead.outreach_status === 'not_drafted' ? <p className="text-slate-500">No drafts yet. Score the lead, then click “Draft 5-channel”.</p> : <>
              <div className="space-y-2 rounded-lg border border-slate-200 p-3.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">1. Email {lead.email_sent_at && `· Sent (step ${lead.sequence_step})`}</span>
                  <select value={lead.outreach_status} onChange={e => run('st', () => api.patch(lead.lead_id, { outreach_status: e.target.value }))} className="rounded-md border border-slate-200 px-2 py-1 text-xs">{STAGE.map(s => <option key={s} value={s}>{s.replace(/_/g, ' ')}</option>)}</select>
                </div>
                <input value={subject} onChange={e => setSubject(e.target.value)} className="w-full rounded-md border border-slate-300 px-3 py-1.5 font-medium" />
                <textarea value={body} onChange={e => setBody(e.target.value)} rows={8} className="w-full rounded-md border border-slate-300 px-3 py-2 leading-relaxed" />
                <div className="flex flex-wrap items-center gap-2">
                  <button onClick={() => copy('em', `Subject: ${subject}\n\n${body}`)} className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 px-2.5 py-1.5 text-xs font-medium hover:bg-slate-50">{copied === 'em' ? <Check size={13} /> : <Copy size={13} />}{copied === 'em' ? 'Copied' : 'Copy'}</button>
                  <button onClick={() => run('sv', () => api.patch(lead.lead_id, { outreach_subject: subject, outreach_body: body, whatsapp_draft: wa, call_script: callScript, social_dm_draft: socialDm } as Partial<Lead>))} className="rounded-md border border-slate-300 px-2.5 py-1.5 text-xs font-medium hover:bg-slate-50">Save edits</button>
                  <button onClick={() => run('send', () => api.sendOne(lead.lead_id))} disabled={!lead.public_business_email || !!busy} className="ml-auto inline-flex items-center gap-1.5 rounded-md bg-ink px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"><Send size={13} />Send via SMTP</button>
                </div>
              </div>

              <div className="space-y-2 rounded-lg border border-slate-200 p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">2. WhatsApp ({lead.whatsapp_number ? `+${lead.whatsapp_number}` : 'No number'})</span>
                  <div className="flex items-center gap-1.5">
                    {lead.whatsapp_number && <button onClick={() => run('wac', () => api.sendWhatsAppCloud(lead.lead_id))} disabled={!!busy} className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium hover:bg-slate-50">Auto-Send API</button>}
                    {waHref && <a href={waHref} target="_blank" rel="noreferrer" onClick={() => api.logActivity(lead.lead_id, { channel: 'whatsapp', event: 'opened_whatsapp', detail: 'Opened pre-filled WhatsApp message', mark_contacted: true }).then(() => api.activities(lead.lead_id).then(setActs))} className="inline-flex items-center gap-1 rounded-md bg-emerald-600 px-2.5 py-1 text-xs font-medium text-white hover:bg-emerald-700"><MessageCircle size={13} />Open in WhatsApp</a>}
                  </div>
                </div>
                <textarea value={wa} onChange={e => setWa(e.target.value)} rows={3} className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-xs leading-relaxed" />
                <button onClick={() => copy('wa', wa)} className="inline-flex items-center gap-1 rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium hover:bg-slate-50">{copied === 'wa' ? <Check size={13} /> : <Copy size={13} />}{copied === 'wa' ? 'Copied' : 'Copy WhatsApp'}</button>
              </div>

              <div className="space-y-2 rounded-lg border border-slate-200 p-3.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">3. Phone Call &amp; 20s Script</span>
                  <div className="flex items-center gap-2">
                    {lead.public_business_phone && <a href={`tel:${lead.public_business_phone}`} className="inline-flex items-center gap-1 rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium hover:bg-slate-50"><Phone size={12} />Call {lead.public_business_phone}</a>}
                    <select value={callOutcome} onChange={e => { const val = e.target.value; setCallOutcome(val); run('co', () => api.patch(lead.lead_id, { call_outcome: val || null } as Partial<Lead>)); if (val) api.logActivity(lead.lead_id, { channel: 'call', event: 'call_logged', detail: `Call outcome: ${val}`, mark_contacted: val === 'Interested' || val === 'Callback Requested' }).then(() => api.activities(lead.lead_id).then(setActs)) }} className="rounded-md border border-slate-200 px-2 py-1 text-xs">
                      {CALL_OUTCOMES.map(o => <option key={o} value={o}>{o || 'Call outcome…'}</option>)}
                    </select>
                  </div>
                </div>
                <textarea value={callScript} onChange={e => setCallScript(e.target.value)} rows={3} className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-xs leading-relaxed" />
              </div>

              <div className="space-y-2 rounded-lg border border-slate-200 p-3.5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">4. LinkedIn / Social DM &amp; 5. Contact Form</span>
                  <div className="flex items-center gap-2">
                    {lead.contact_page_url && <a href={lead.contact_page_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded-md border border-slate-300 px-2 py-1 text-xs font-medium hover:bg-slate-50"><Globe size={12} />Contact page</a>}
                    {lead.social_links_if_public?.[0] && <a href={lead.social_links_if_public[0]} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded-md border border-slate-300 px-2 py-1 text-xs font-medium hover:bg-slate-50"><Share2 size={12} />Open Social</a>}
                  </div>
                </div>
                <textarea value={socialDm} onChange={e => setSocialDm(e.target.value)} rows={2} className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-xs leading-relaxed" />
                <button onClick={() => copy('dm', socialDm)} className="inline-flex items-center gap-1 rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium hover:bg-slate-50">{copied === 'dm' ? <Check size={13} /> : <Copy size={13} />}{copied === 'dm' ? 'Copied' : 'Copy DM'}</button>
              </div>
            </>)}
            {tab === 'Activity' && (
              <div className="space-y-2.5">
                {acts.length === 0 ? <p className="text-slate-500">No outreach activity logged yet.</p> :
                  acts.map(a => (
                    <div key={a.id} className="rounded-lg border border-slate-200 px-3.5 py-2.5">
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-semibold uppercase tracking-wide text-slate-700">{a.channel} · {a.event.replace(/_/g, ' ')}</span>
                        <span className="text-slate-400">{new Date(a.created_at + (a.created_at.endsWith('Z') ? '' : 'Z')).toLocaleString()}</span>
                      </div>
                      {a.detail && <p className="mt-1 text-xs text-slate-600">{a.detail}</p>}
                      <p className="mt-0.5 text-[11px] text-slate-400">By {a.actor}</p>
                    </div>
                  ))}
              </div>
            )}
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
