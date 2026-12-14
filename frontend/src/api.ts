export interface AuthUser {
  id: string; name: string; email: string; role: 'admin' | 'user'; is_active: boolean
}
export interface Lead {
  lead_id: string; company_name: string; industry: string; city: string; state: string; country: string
  company_website: string | null; domain: string | null
  source_name: string; source_url: string; discovered_at: string
  public_business_email: string | null; public_business_phone: string | null; whatsapp_number: string | null
  email_verification_status: string; contact_verification_status: string; record_status: string
  score: number | null; priority_band: string | null
  recommended_sanna_service: string | null; outreach_status: string
  owner: string | null; next_follow_up_date: string | null; notes: string | null
  website_title: string | null; meta_description: string | null; contact_page_url: string | null
  pagespeed_mobile: number | null; tech_stack: string[]; ad_pixels: string[]
  website_observations: { signal: string; text: string; evidence: string }[]
  score_reasons: { criterion: string; points: number; max: number; why: string }[]
  outreach_subject: string | null; outreach_body: string | null
  whatsapp_draft: string | null; call_script: string | null; social_dm_draft: string | null
  call_outcome: string | null; email_sent_at: string | null; sequence_step: number; next_sequence_at: string | null
  quality_status: string; quality_reason: string | null; fallback_channel: string | null
  score_overridden_by_human: boolean; social_links_if_public: string[]; last_checked_at: string | null
}
export interface Summary {
  total: number; researched: number; failed_research: number; qualified: number; hot: number; warm: number; cold: number
  with_contact: number; drafts: number; sent: number
  spend: { today_inr: number; month_inr: number; monthly_cap_inr: number; daily_alert_inr: number; cap_reached: boolean; daily_alert_triggered: boolean }
  today: { runs: number; fetched: number; saved: number; duplicates: number; failed: number; est_cost_inr: number }
}
export interface Run {
  run_id: string; source_name: string; started_at: string; industry: string; country: string; state: string; city: string; status: string
  fetched: number; saved: number; duplicates: number; failed: number; error: string | null
}
export interface SendingAccount {
  id: string; label: string; email: string; smtp_host: string; smtp_port: number; smtp_user: string
  daily_limit: number; sent_today: number; is_active: boolean
}
export interface BackgroundJob {
  job_id: string; kind: string; status: string; total: number; done: number; ok: number; failed: number; message: string | null
}
export interface AutopilotRule {
  id: string; name: string; industry: string; country: string; state: string; city: string
  keywords: string[]; limit: number; min_score: number; auto_send_email: boolean
  run_hour_utc: number; last_run_date: string; last_summary: string | null; is_active: boolean
}
export interface LeadActivity {
  id: string; lead_id: string; channel: string; event: string; detail: string; actor: string; created_at: string
}
export interface TrackerData {
  funnel: { qualified: number; sent_1: number; followed_up: number; bounced: number; replied: number; contacted: number }
  leads: Lead[]
}

const TOKEN_KEY = 'sanna_token'
export const getToken = () => localStorage.getItem(TOKEN_KEY) || ''
export const setToken = (t: string) => t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY)

function authHeaders(extra: Record<string, string> = {}): Record<string, string> {
  const t = getToken()
  return t ? { Authorization: `Bearer ${t}`, ...extra } : extra
}

async function j<T>(r: Response): Promise<T> {
  if (r.status === 401) {
    setToken('')
    window.dispatchEvent(new Event('sanna:unauth'))
  }
  if (!r.ok) {
    const txt = await r.text().catch(() => r.statusText)
    throw new Error(txt || `${r.status} ${r.statusText}`)
  }
  return r.json()
}
const get = <T,>(u: string) => fetch(u, { headers: authHeaders() }).then(j<T>)
const post = <T,>(u: string, body?: unknown) =>
  fetch(u, { method: 'POST', headers: authHeaders({ 'content-type': 'application/json' }), body: body ? JSON.stringify(body) : undefined }).then(j<T>)

export const api = {
  login: (email: string, password: string) =>
    fetch('/api/auth/login', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email, password }) })
      .then(r => { if (!r.ok) throw new Error('Invalid email or password'); return r.json() as Promise<{ token: string; user: AuthUser }> }),
  me: () => get<AuthUser>('/api/auth/me'),
  users: () => get<AuthUser[]>('/api/users'),
  createUser: (b: { name: string; email: string; password: string; role: 'admin' | 'user' }) => post<AuthUser>('/api/users', b),
  deleteUser: (id: string) => fetch(`/api/users/${id}`, { method: 'DELETE', headers: authHeaders() }).then(j<{ deleted: boolean }>),
  summary: () => get<Summary>('/api/summary'),
  one: (id: string) => get<Lead>(`/api/leads/${id}`),
  research: (id: string, checkSpeed = false) => post<Lead>(`/api/leads/${id}/research?check_speed=${checkSpeed}`),
  score: (id: string) => post<Lead>(`/api/leads/${id}/score`),
  draft: (id: string) => post<Lead>(`/api/leads/${id}/draft`),
  sendOne: (id: string) => post<Lead>(`/api/leads/${id}/send`),
  override: (id: string, score: number, reason: string) => post<Lead>(`/api/leads/${id}/override`, { score, reason }),
  startResearchJob: (leadIds?: string[], checkSpeed = false) =>
    post<BackgroundJob>('/api/jobs/research-score', { ...(leadIds ? { lead_ids: leadIds } : {}), limit: 500, check_speed: checkSpeed }),
  getJob: (jobId: string) => get<BackgroundJob>(`/api/jobs/${jobId}`),
  draftBatch: (leadIds?: string[]) => post<{ drafted: number }>('/api/draft/batch?limit=200', leadIds ? { lead_ids: leadIds } : undefined),
  sendBatch: (leadIds?: string[], limit = 25) => post<{ attempted: number; sent: number; failed: number; errors: string[] }>('/api/send/batch', { ...(leadIds ? { lead_ids: leadIds } : {}), limit }),
  runSequences: () => post<{ due: number; sent: number; failed: number }>('/api/sequences/run'),
  syncReplies: () => post<{ checked_accounts: number; replied: number; bounced: number }>('/api/sequences/sync-replies'),
  bulkUpdate: (lead_ids: string[], patch: { record_status?: string; owner?: string; outreach_status?: string }) =>
    post<{ updated: number }>('/api/leads/bulk', { lead_ids, ...patch }),
  bulkDelete: (lead_ids: string[]) => post<{ deleted: number }>('/api/leads/bulk-delete', { lead_ids }),
  leads: (p: Record<string, string> = {}) => get<Lead[]>('/api/leads?' + new URLSearchParams(p)),
  patch: (id: string, body: Partial<Lead>) =>
    fetch(`/api/leads/${id}`, { method: 'PATCH', headers: authHeaders({ 'content-type': 'application/json' }), body: JSON.stringify(body) }).then(j<Lead>),
  industries: () => get<string[]>('/api/runs/industries'),
  runs: () => get<Run[]>('/api/runs'),
  startRun: (b: { industry: string; country: string; state: string; city: string; keywords: string[]; limit: number; adapter: string }) =>
    post<Run>('/api/runs', b),
  sendingAccounts: () => get<SendingAccount[]>('/api/sending-accounts'),
  addSendingAccount: (b: { label: string; email: string; smtp_host: string; smtp_port: number; smtp_user: string; smtp_password: string; daily_limit: number }) =>
    post<SendingAccount>('/api/sending-accounts', b),
  deleteSendingAccount: (id: string) => fetch(`/api/sending-accounts/${id}`, { method: 'DELETE', headers: authHeaders() }).then(j<{ deleted: boolean }>),
  sendWhatsAppCloud: (id: string) => post<Lead>(`/api/leads/${id}/send-whatsapp`),
  autopilotRules: () => get<AutopilotRule[]>('/api/autopilot'),
  createAutopilotRule: (b: { industry: string; country: string; city: string; limit: number; min_score: number; auto_send_email: boolean }) =>
    post<AutopilotRule>('/api/autopilot', b),
  toggleAutopilotRule: (id: string, patch: Partial<AutopilotRule>) =>
    fetch(`/api/autopilot/${id}`, { method: 'PATCH', headers: authHeaders({ 'content-type': 'application/json' }), body: JSON.stringify(patch) }).then(j<AutopilotRule>),
  deleteAutopilotRule: (id: string) => fetch(`/api/autopilot/${id}`, { method: 'DELETE', headers: authHeaders() }).then(j<{ deleted: boolean }>),
  runAutopilotRule: (id: string) => post<{ started: boolean }>(`/api/autopilot/${id}/run`),
  tracker: (stage = 'all') => get<TrackerData>(`/api/tracker?stage=${stage}`),
  activities: (leadId: string) => get<LeadActivity[]>(`/api/leads/${leadId}/activities`),
  logActivity: (leadId: string, body: { channel: string; event: string; detail: string; mark_contacted?: boolean }) =>
    post<LeadActivity>(`/api/leads/${leadId}/activity`, body),
}
