export interface Lead {
  lead_id: string; company_name: string; industry: string; city: string
  company_website: string | null; domain: string | null
  source_name: string; source_url: string; discovered_at: string
  public_business_email: string | null; public_business_phone: string | null
  contact_verification_status: string; record_status: string
  score: number | null; priority_band: string | null
  recommended_sanna_service: string | null; outreach_status: string
  owner: string | null; notes: string | null
}
export interface Run {
  run_id: string; started_at: string; industry: string; city: string; status: string
  fetched: number; saved: number; duplicates: number; failed: number; error: string | null
}
async function j<T>(r: Response): Promise<T> {
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`)
  return r.json()
}
export const api = {
  leads: (p: Record<string, string> = {}) => fetch('/api/leads?' + new URLSearchParams(p)).then(j<Lead[]>),
  patch: (id: string, body: Partial<Lead>) =>
    fetch(`/api/leads/${id}`, { method: 'PATCH', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }).then(j<Lead>),
  industries: () => fetch('/api/runs/industries').then(j<string[]>),
  runs: () => fetch('/api/runs').then(j<Run[]>),
  startRun: (b: { industry: string; city: string; keywords: string[]; limit: number }) =>
    fetch('/api/runs', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(b) }).then(j<Run>),
}
