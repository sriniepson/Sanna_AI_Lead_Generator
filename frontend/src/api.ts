export interface Lead {
  lead_id: string; company_name: string; industry: string; city: string
  company_website: string | null; domain: string | null
  source_name: string; source_url: string; discovered_at: string
  public_business_email: string | null; public_business_phone: string | null
  contact_verification_status: string; record_status: string
  score: number | null; priority_band: string | null
  recommended_sanna_service: string | null; outreach_status: string
  owner: string | null; next_follow_up_date: string | null; notes: string | null
  website_title: string | null; meta_description: string | null; contact_page_url: string | null
  website_observations: { signal: string; text: string; evidence: string }[]
  score_reasons: { criterion: string; points: number; max: number; why: string }[]
  outreach_subject: string | null; outreach_body: string | null
  score_overridden_by_human: boolean; social_links_if_public: string[]; last_checked_at: string | null
}
export interface Summary {
  total: number; researched: number; failed_research: number; qualified: number; hot: number; warm: number; cold: number
  with_contact: number; drafts: number
  spend: { today_inr: number; month_inr: number; monthly_cap_inr: number; daily_alert_inr: number; cap_reached: boolean; daily_alert_triggered: boolean }
  today: { runs: number; fetched: number; saved: number; duplicates: number; failed: number; est_cost_inr: number }
}
export interface Run {
  run_id: string; source_name: string; started_at: string; industry: string; city: string; status: string
  fetched: number; saved: number; duplicates: number; failed: number; error: string | null
}
async function j<T>(r: Response): Promise<T> {
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`)
  return r.json()
}
const post = <T,>(u: string, body?: unknown) =>
  fetch(u, { method: 'POST', headers: { 'content-type': 'application/json' }, body: body ? JSON.stringify(body) : undefined }).then(j<T>)
export const api = {
  summary: () => fetch('/api/summary').then(j<Summary>),
  one: (id: string) => fetch(`/api/leads/${id}`).then(j<Lead>),
  research: (id: string) => post<Lead>(`/api/leads/${id}/research`),
  score: (id: string) => post<Lead>(`/api/leads/${id}/score`),
  draft: (id: string) => post<Lead>(`/api/leads/${id}/draft`),
  override: (id: string, score: number, reason: string) => post<Lead>(`/api/leads/${id}/override`, { score, reason }),
  researchBatch: () => post<{ attempted: number; ok: number; failed: number }>('/api/research/batch?limit=50'),
  scoreBatch: () => post<{ scored: number }>('/api/score/batch'),
  draftBatch: () => post<{ drafted: number }>('/api/draft/batch?limit=20'),
  leads: (p: Record<string, string> = {}) => fetch('/api/leads?' + new URLSearchParams(p)).then(j<Lead[]>),
  patch: (id: string, body: Partial<Lead>) =>
    fetch(`/api/leads/${id}`, { method: 'PATCH', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }).then(j<Lead>),
  industries: () => fetch('/api/runs/industries').then(j<string[]>),
  runs: () => fetch('/api/runs').then(j<Run[]>),
  startRun: (b: { industry: string; city: string; keywords: string[]; limit: number }) =>
    fetch('/api/runs', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(b) }).then(j<Run>),
}
