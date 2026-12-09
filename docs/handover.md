# Sanna AI Lead Generator — MVP Handover Package

## 1. Setup & Running
See [README.md](../README.md) for local dev and macOS always-on `launchd` setup.
- **Dashboard:** `http://127.0.0.1:8000`
- **API Docs (Swagger):** `http://127.0.0.1:8000/docs`
- **Environment:** Copy `.env.example` to `.env`. Optional `GEMINI_API_KEY` enables Gemini 2.0 Flash outreach drafting; without it, deterministic evidence-based templates are used.

## 2. Agent Input / Output Contracts
| Agent | Module | Input | Output |
| :--- | :--- | :--- | :--- |
| **1. Lead Discovery** | `backend/app/agents/discovery.py` | `DiscoveryRequest(industry, city, keywords, limit)` | `DiscoveryRun` counts + deduplicated `Lead` rows with `source_url`, `discovered_at` |
| **2. Research & Enrichment** | `backend/app/agents/research.py` | `Lead` (`company_website`) | `website_title`, `meta_description`, `website_observations`, role-based email, phone, `contact_page_url`, `social_links_if_public`, `contact_verification_status` |
| **3. Qualification & Scoring** | `backend/app/agents/scoring.py` | Researched `Lead` | `score` (0–100), `priority_band` (Hot ≥75, Warm 50–74, Cold <50), `score_reasons` (5 criteria), `recommended_sanna_service` |
| **4. Outreach Assistant** | `backend/app/agents/outreach.py` | Scored `Lead` + `spend_guard` | `outreach_subject`, `outreach_body`, `outreach_status = "draft_ready"` (human review required; zero auto-send) |

## 3. Provider & Source Inventory
- **Discovery:** OpenStreetMap via Overpass API (`OVERPASS_URL` + automatic fallback to `overpass.kumi.systems`). Open data (ODbL), ₹0 cost, pluggable via `SourceAdapter`.
- **Website Research:** Direct `httpx` + `BeautifulSoup4` with `urllib.robotparser` (`robots.txt` respected, 10s timeout, one failure never halts a batch).
- **AI Drafting:** Google Gemini 2.0 Flash (`GEMINI_API_KEY`, optional) gated by `spend_guard.py` (`MONTHLY_SPEND_CAP_INR=9000`, `DAILY_SPEND_ALERT_INR=300`).

## 4. Known Limitations
1. **Overpass API availability:** Public Overpass endpoints occasionally return `502 Bad Gateway` or rate-limit under heavy load; errors are logged cleanly on `DiscoveryRun.error` and retried against the mirror.
2. **Timing / trigger signal (0/10):** Currently fixed at 0 in `scoring.py` because hiring/expansion feeds are out of scope for the 7-day MVP.
3. **Directory coverage:** OpenStreetMap has strong coverage for clinics, restaurants, retail, and schools, and lighter coverage for B2B SaaS/industrial offices. Adding a Serper or Google Places `SourceAdapter` will broaden B2B coverage.
4. **No automated email sending:** Intentionally out of scope; sales reps copy or approve drafts for manual outreach.

## 5. Prioritised 14-Day Backlog
1. **Add Google Places / Serper `SourceAdapter`** for higher B2B website & phone coverage in Bengaluru.
2. **Add 7-day domain research cache** so re-discovered domains reuse recent website observations without re-fetching.
3. **Add timing/trigger signals** (e.g., new job postings or recent domain registration) to unlock the remaining 10 rubric points.
4. **Add bulk selection & multi-row actions** in the Leads table (bulk assign owner, bulk status update, bulk draft).
5. **Add team authentication & PostgreSQL migration** when moving from local internal tool to multi-user cloud hosting.
