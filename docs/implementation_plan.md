# Sanna AI Lead Generation & Sales Automation MVP — Implementation Plan

> **Sprint Window:** 9–15 December 2026 (7 Days)  
> **Target Market:** Bengaluru B2B businesses (Website, Custom Software, CRM/Automation, SEO/GEO, Digital Marketing, Branding, AI)  
> **Operating Budget Ceiling:** ₹5,000–₹9,000 / month (local-first, pay-as-you-go APIs, deterministic-first)

---

## 1. Product Vision & UI/UX Direction

To deliver a **fully modern, professional, intuitive, and elegant** internal tool (that can later evolve into a multi-tenant SaaS), we should build a **Linear / Attio / Clay-inspired B2B Lead Intelligence Workspace** rather than a basic form-and-table script.

### Architecture Upgrade Recommendation
While the developer brief suggests Streamlit as a fast fallback, **Streamlit is visually constrained** for modern slide-over drawers, crisp data tables, inline editing, and responsive workflows.  
Instead, this plan uses a **FastAPI (Python) + React/Vite (TypeScript + Tailwind CSS + shadcn/ui)** stack:
- **Zero compromise on elegance:** Smooth slide-over lead drawers, keyboard-friendly navigation, instant multi-facet filtering, clean typography, and dark/light theme support.
- **100% faithful to the Python agent architecture:** All 4 agents, scraping, scoring, and LLM orchestration stay in clean, testable Python modules behind FastAPI.
- **Same 7-day velocity:** `shadcn/ui` + `TanStack Table` provide production-grade components out of the box so **Yash** can focus on workflow polish instead of CSS hacks.

---

## 2. System Architecture & Tech Stack

| Layer | Technology | Rationale |
| :--- | :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite, Tailwind CSS, `shadcn/ui`, TanStack Table, Lucide Icons | Crisp SaaS-grade UI, accessible components, fast build, easy state management |
| **Backend API** | Python 3.11+, FastAPI, Pydantic v2, Uvicorn | Async-ready, auto-generated OpenAPI docs, strict input/output schemas |
| **Database** | SQLite (via SQLAlchemy 2.0 + Alembic) | Zero-ops local persistence; clean migration path to PostgreSQL later |
| **Discovery** | Pluggable `SourceAdapter` (Serper / Google Places / DuckDuckGo / OSM) | Replaceable providers, bounded queries, source URL + timestamp attribution |
| **Research** | `httpx` + `BeautifulSoup4` + `urllib.robotparser` | Async/bounded fetches, strict `robots.txt` & rate-limit compliance |
| **AI / LLM** | Pay-as-you-go LLM API (e.g., Gemini Flash / OpenAI mini) | Used *only* for website observation summaries & personalised outreach drafts |
| **Export** | `openpyxl` + Python `csv` | Clean XLSX (styled headers) and CSV exports preserving all key fields |

### High-Level Data Flow

```mermaid
flowchart LR
    UI["React + shadcn/ui Workspace"] <-->|REST / JSON| API["FastAPI Backend"]
    API --> Orch["Pipeline Orchestrator"]
    Orch --> A1["1. Lead Discovery Agent"]
    A1 --> A2["2. Research & Enrichment Agent"]
    A2 --> A3["3. Qualification & Scoring Agent"]
    A3 --> A4["4. Outreach Assistant Agent"]
    A1 & A2 & A3 & A4 <--> DB[("SQLite + Domain Cache")]
    Orch --> Spend["Budget & Usage Guardrail"]
```

---

## 3. UI/UX Design System & Screens

### Visual Aesthetic
- **Surface Hierarchy:** Clean neutral slate/zinc surfaces (`#FFFFFF` / `#F8FAFC` in light mode; `#09090B` / `#18181B` in dark mode) with subtle `1px` borders instead of heavy drop shadows.
- **Typography:** `Inter` / `Plus Jakarta Sans` for UI copy, `JetBrains Mono` for domains, scores, and timestamps.
- **Semantic Badges:** Restrained pill badges for Priority Bands (**Hot** Emerald, **Warm** Amber, **Cold** Slate) and Verification States (`Verified`, `Not Found`, `Not Checked`, `Blocked`).

### Core Workspace Views

1. **Workspace Header & KPI Strip**
   - Live metrics: *Total Qualified Leads*, *Hot Prospects*, *Valid Contact Coverage %*, *Drafts Pending Review*, and a *Daily API Spend vs. Cap* progress indicator.
   - Primary CTA: **`+ New Discovery Run`** button opening a sleek slide-over/modal with Bengaluru industry presets (e.g., Clinics, Real Estate, Manufacturing, D2C, Hospitality), keyword chips, result limit slider, and source selector.

2. **Lead Intelligence Table (Main View)**
   - **Instant Search & Multi-Facet Filter Bar:** Search by company/domain; filter by *Priority Band (Hot/Warm/Cold)*, *Record Status*, *Recommended Sanna Service*, *Contact Availability*, and *Outreach Status*.
   - **Scannable Columns:** Company + Domain (with favicon/external link), Industry & Location, Digital Gap Signals (compact tags), Score (0–100 with color bar + band), Recommended Service, Contact Status, Outreach Status, Owner.
   - **Bulk Actions:** Select rows → Export to CSV / XLSX, Update Owner, or Mark Status.
   - **Empty, Loading & Error States:** Skeleton table rows during runs, clear inline error badges for failed/blocked websites without halting the batch.

3. **Lead Detail Slide-Over Drawer**
   Clicking any lead opens a wide right-side drawer with three focused tabs:
   - **Tab 1 — Overview & Evidence:** Website title, meta description, public business email/phone, clickable `source_url` & `contact_page_url`, `contact_verification_status`, and bulleted `website_observations` (e.g., *No SSL*, *No mobile viewport*, *No contact form found*).
   - **Tab 2 — Score & Service Fit:** Visual 5-bar breakdown of the 100-point rubric (*Service Fit 30*, *Digital Gap 25*, *Legitimacy 20*, *Reachability 15*, *Timing 10*), explainable `score_reasons`, `recommended_sanna_service` badge, and a **Human Override** control with reason logging.
   - **Tab 3 — Outreach Studio:** Editable `outreach_subject` and `outreach_body` grounded in the lead's actual evidence, highlighted evidence citations, **Regenerate Draft** button, **Copy to Clipboard**, and human-approval workflow (`Not Drafted` → `Draft Ready` → `Approved` → `Sent Manually` / `Opt-out`) + `owner`, `next_follow_up_date`, and `notes`.

4. **Discovery Runs & Spend Monitor (`/runs`)**
   - Chronological log of every discovery batch: query parameters, leads fetched, researched, qualified, duplicates skipped, failed URLs (with exact failure reason), and estimated API/LLM cost.

---

## 4. Modular Backend & Four Coordinated Agents

Each agent lives in `backend/app/agents/` as an independent, unit-testable Python module with strict Pydantic input/output contracts.

### Agent 1: Lead Discovery (`discovery.py`)
- **Inputs:** `industry`, `city` (default: Bengaluru), `keywords`, `limit`, `source_adapter`.
- **Behaviour:** Calls pluggable `SourceAdapter` → normalises domain (`https://www.example.com/about` → `example.com`) → deduplicates against existing `leads` by normalised domain and fuzzy `(company_name, city)` match → saves new records with `source_name`, `source_url`, and `discovered_at`.
- **Guardrail:** Never fabricates companies; skips aggregators/directories if configured on a blocklist.

### Agent 2: Research & Enrichment (`research.py`)
- **Inputs:** `lead_id`, `company_website`.
- **Behaviour:** Checks `robots.txt` via `RobotFileParser` → fetches homepage and `/contact` or `/about` (bounded timeout, max 2–3 pages per domain, cached for 7 days) → extracts `<title>`, `<meta name="description">`, mobile viewport tag, SSL status, role-based emails (`info@`, `contact@`, `sales@`), public phone numbers, and public social links.
- **Honest State Tracking:** Explicitly distinguishes `not_found`, `not_checked`, `robots_blocked`, and `fetch_failed`. One failed site never stops the batch.

### Agent 3: Qualification & Scoring (`scoring.py`)
- **Inputs:** Enriched lead record + rubric weights.
- **Behaviour:** Deterministic Python rules compute the 0–100 score:
  - **Service Fit (0–30):** Industry & service-need alignment.
  - **Visible Digital Gap (0–25):** No website, missing HTTPS, missing viewport, thin content, or missing contact/conversion path.
  - **Business Legitimacy & Relevance (0–20):** Verified Bengaluru/Karnataka footprint, active domain, clear business identity.
  - **Reachability (0–15):** Verified public email, phone, or contact page URL.
  - **Timing / Trigger Signal (0–10):** Observable growth/hiring/expansion cues.
- **Output:** `score`, `priority_band` (`Hot` 75–100, `Warm` 50–74, `Cold` <50), `score_reasons`, `recommended_sanna_service`, and an optional concise LLM summary.

### Agent 4: Outreach Assistant (`outreach.py`)
- **Inputs:** Qualified lead record + Sanna service mapping.
- **Behaviour:** Generates a concise, personalised B2B email draft referencing *only* verified observations from `website_observations` and `score_reasons` (strict prompt instruction: never invent facts).
- **Guardrail:** Saves as `Draft Ready`; **no autonomous sending** in MVP.

---

## 5. Database Schema (SQLite)

### `leads` Table (Full Section 8 Data Model)
- **Identity & Source:** `lead_id` (UUID/PK), `company_name`, `industry`, `city`, `state`, `company_website`, `domain` (indexed, unique when non-null), `source_name`, `source_url`, `discovered_at`, `last_checked_at`, `record_status`.
- **Contact & Enrichment:** `public_business_email`, `public_business_phone`, `contact_page_url`, `contact_verification_status`, `website_title`, `meta_description`, `website_observations` (JSON), `social_links_if_public` (JSON).
- **Qualification:** `service_fit_tags` (JSON), `score`, `priority_band`, `score_reasons` (JSON), `recommended_sanna_service`, `score_overridden_by_human` (bool).
- **Outreach & CRM-lite:** `outreach_subject`, `outreach_body`, `outreach_status`, `owner`, `next_follow_up_date`, `notes`.

### `discovery_runs` & `api_usage_logs` Tables
- Tracks per-run counts (`fetched`, `researched`, `qualified`, `duplicates_skipped`, `failed_count`), error logs, and token/search-call cost estimates against the configurable daily/monthly cap.

---

## 6. Proposed Repository Structure

```text
Sanna_AI_Lead_Generator/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app & CORS
│   │   ├── config.py               # Env vars, budget caps, rubric weights
│   │   ├── database.py             # SQLite engine & session
│   │   ├── models.py               # SQLAlchemy models (Lead, DiscoveryRun, ApiUsageLog)
│   │   ├── schemas.py              # Pydantic request/response & agent contracts
│   │   ├── agents/
│   │   │   ├── discovery.py        # Agent 1 + SourceAdapter interface
│   │   │   ├── research.py         # Agent 2 (robots-compliant fetcher & parser)
│   │   │   ├── scoring.py          # Agent 3 (deterministic rubric + service matcher)
│   │   │   └── outreach.py         # Agent 4 (evidence-grounded email drafter)
│   │   ├── routers/
│   │   │   ├── leads.py            # CRUD, filter, override, status, export
│   │   │   ├── runs.py             # Trigger discovery/pipeline, run summaries
│   │   │   └── analytics.py        # KPIs & daily spend stats
│   │   └── services/
│   │       ├── deduplication.py    # Domain & fuzzy name normalisation
│   │       ├── exporter.py         # CSV / XLSX generation
│   │       └── spend_guard.py      # Usage tracking & hard cap enforcement
│   ├── tests/                      # pytest unit & integration tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ui/                 # shadcn/ui primitives
│   │   │   ├── DiscoveryDrawer.tsx # New search run modal/drawer
│   │   │   ├── LeadsTable.tsx      # TanStack Table + filters + bulk export
│   │   │   ├── LeadDetailDrawer.tsx# 3-tab slide-over (Evidence, Score, Outreach)
│   │   │   └── KpiStrip.tsx        # Top summary & spend meter
│   │   ├── pages/
│   │   │   ├── WorkspacePage.tsx   # Main lead intelligence dashboard
│   │   │   └── RunsPage.tsx        # Run history, failure logs & cost monitor
│   │   ├── lib/api.ts              # Typed FastAPI client
│   │   └── App.tsx
│   ├── package.json
│   └── tailwind.config.js
├── .env.example
└── README.md
```

---

## 7. 7-Day Execution Plan (9–15 Dec 2026)

| Day | Focus & Milestone | Team Ownership |
| :--- | :--- | :--- |
| **Day 1 (Wed, 9 Dec)** | **Foundation & First Real Fetch**<br>*Milestone:* Save ≥10 genuine Bengaluru company records with source URLs. | **Sowmya:** Repo, schemas, agent contracts, env setup.<br>**Smitesh:** SQLite models + first `SourceAdapter`.<br>**Yash:** React/Vite + Tailwind + `shadcn/ui` shell + Discovery form.<br>**Anirudh:** Bengaluru target segments, keywords & rubric spec. |
| **Day 2 (Thu, 10 Dec)** | **Discovery Pipeline & Table UI**<br>*Milestone:* Repeatable run with 25+ candidate records & zero duplicates. | **Sowmya:** Integration contract & API keys.<br>**Smitesh:** Pagination, domain normalisation, deduplication, retry logs.<br>**Yash:** TanStack Lead Table + search/basic filters.<br>**Anirudh:** Relevance audit & query refinement. |
| **Day 3 (Fri, 11 Dec)** | **Website Research & Evidence Drawer**<br>*Milestone:* Research ≥20 companies; record `not_found` vs `not_checked` honestly. | **Sowmya:** Integrate research output & failure isolation.<br>**Smitesh:** `robots.txt`-compliant fetcher + contact/meta extractor.<br>**Yash:** Lead Detail Slide-Over Drawer (Overview & Evidence tab).<br>**Anirudh:** Audit signals & accuracy verification. |
| **Day 4 (Sat, 12 Dec)** | **Qualification & Service Matching**<br>*Milestone:* ≥20 researched records scored with explainable reasons & Sanna service. | **Sowmya:** Approve scoring interface & end-to-end flow.<br>**Smitesh:** Persist scores, reasons, human override endpoint.<br>**Yash:** Score badges, Hot/Warm/Cold filters & Score Breakdown tab.<br>**Anirudh:** Implement 100-pt rubric & QA sample records. |
| **Day 5 (Sun, 13 Dec)** | **Personalised Outreach Studio**<br>*Milestone:* Generate ≥10 evidence-backed drafts; manual-only sending enforced. | **Sowmya:** Prompt safety & structured output review.<br>**Smitesh:** Outreach generation endpoint + draft persistence.<br>**Yash:** Outreach Studio tab (editable draft, copy, approval status).<br>**Anirudh:** Service-specific email prompts (Web, SEO/GEO, Software, Marketing). |
| **Day 6 (Mon, 14 Dec)** | **QA, Export & Spend Reporting**<br>*Milestone:* Complete test checklist; CSV/XLSX export + daily run report working. | **Sowmya:** Full regression testing & P0/P1 fixes.<br>**Smitesh:** Harden dedup, error handling, CSV/XLSX exporter.<br>**Yash:** Polish empty/error states, bulk export & `/runs` monitor page.<br>**Anirudh:** Audit lead relevance, score consistency & factual accuracy. |
| **Day 7 (Tue, 15 Dec)** | **End-to-End Demo & Handover**<br>*Milestone:* Live demo (`search → research → score → draft → export`) + sales-team sign-off. | **Sowmya:** Acceptance demo, README, known limitations, 14-day backlog.<br>**Smitesh:** Backend/DB handover notes.<br>**Yash:** UI usage notes & final polish.<br>**Anirudh:** Lead-quality findings & next target segments. |

---

## 8. Verification & Acceptance Criteria

Before Day-7 sign-off, we will verify:
1. **Automated Tests:** `pytest` suite covering domain deduplication, `robots.txt` compliance, deterministic scoring rubric math, and CSV/XLSX export integrity; `npm run build` + basic frontend component/smoke tests.
2. **Brief Definition of Done (Section 9):**
   - Search form accepts industry, Bengaluru location, and keywords and starts a discovery run.
   - Target 50 qualified real records by demo (minimum 10 on Day 1), all with `source_url` and `discovered_at`.
   - Zero duplicate active domains; `not_found` vs `not_checked` clearly distinguished.
   - Scores are explainable, human-overridable, and paired with a `recommended_sanna_service`.
   - Email drafts cite real company evidence, are editable, and never auto-send.
   - Failed websites are logged without crashing the batch, and API spend stays within the configured cap.
