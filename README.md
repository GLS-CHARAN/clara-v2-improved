# Clara AI — Onboarding Automation Pipeline

**Zero-cost pipeline:** Demo Call → Structured Account Memo → Retell Agent v1 → Onboarding → Agent v2 + Changelog + Dashboard

> Uses **Groq API** (100% free: 14,400 req/day) with `llama-3.3-70b-versatile` for LLM extraction.  
> Falls back to enhanced rule-based extraction when no API key is set — runs offline.

---

## Architecture & Data Flow

```
data/transcripts/
  demo_001.txt … demo_005.txt            ─► Pipeline A ─► outputs/accounts/ACC-00X/v1/
                                                              account_memo_v1.json
                                                              agent_spec_v1.json
                                                              system_prompt_v1.txt

  onboarding_001.txt … onboarding_005.txt ─► Pipeline B ─► outputs/accounts/ACC-00X/v2/
                                                              account_memo_v2.json
                                                              agent_spec_v2.json
                                                              system_prompt_v2.txt
                                                              changelog.json
                                                              changelog.md

changelog/
  MASTER_CHANGELOG.md
  ACC-001_changelog.md … ACC-005_changelog.md

outputs/tasks.json           ← per-account task tracker log
outputs/batch_summary.json   ← batch run metrics

dashboard/index.html         ← visual dashboard with auth + Supabase (no server needed)
```

### Module Map

| File | Role |
|------|------|
| `scripts/extractor.py` | Calls Groq API (llama-3.3-70b) to extract structured memo. Enhanced rule-based fallback. Extracts: address, timeout, callback, integration constraints, CRM systems, caller verification, special rules, holidays. |
| `scripts/prompt_generator.py` | Builds full Retell Agent Spec + System Prompt. Follows exact prompt hygiene rules: 7-step office-hours flow, 6-step after-hours flow, 911 advisory, caller verification, rotating on-call, holiday blocks — all embedded in prompt where applicable. |
| `scripts/merger.py` | Merges onboarding into v1 → v2. Tracks resolved unknowns, conflict log, preserves v1 fields not overridden. |
| `scripts/versioning.py` | Diffs v1 vs v2 field-by-field. Generates changelog.json + changelog.md. |
| `scripts/storage.py` | Saves/loads JSON outputs. Idempotent. Optional Supabase upsert when SUPABASE_URL + SUPABASE_KEY are set. |
| `scripts/pipeline_a.py` | Orchestrates: transcript → extract memo → generate spec → save v1 → log task. |
| `scripts/pipeline_b.py` | Orchestrates: load v1 → extract onboarding → merge → generate v2 spec → changelog → save. |
| `run_all.py` | Single-command batch runner for all 10 files. Prints summary table. |
| `dashboard/index.html` | Visual dashboard with Supabase auth (create account / login), diff viewer, prompt viewer, batch metrics. Works in demo mode (no DB required). |
| `workflows/clara_n8n_workflow.json` | n8n workflow: 3 webhooks for Pipeline A, Pipeline B, and batch run. |
| `configs/supabase_schema.sql` | Supabase schema for clara_accounts, clara_pipeline_outputs, clara_tasks. |

---

## Setup

### Prerequisites
```bash
python --version   # 3.8+ required
# No pip installs needed. Zero external Python dependencies.
```

### Step 1 — Get free Groq API key (optional but recommended)
1. Go to https://console.groq.com
2. Sign up (free — no credit card)
3. API Keys → **Create API Key** → copy it

### Step 2 — Configure environment
```bash
cp .env.example .env
# Edit .env:
#   GROQ_API_KEY=gsk_your_key_here      ← enables LLM extraction (recommended)
#   SUPABASE_URL=https://xxx.supabase.co ← optional: enables DB sync
#   SUPABASE_KEY=eyJ...                  ← optional: Supabase anon key
```

### Step 3 — Run the pipeline
```bash
# Mac/Linux
export $(cat .env | grep -v '^#' | xargs)
python run_all.py

# Windows
set GROQ_API_KEY=gsk_your_key_here
python run_all.py
```

All 10 files processed in ~30 seconds. Outputs saved to `outputs/`.

---

## Running the Pipeline

### Full batch (recommended)
```bash
python run_all.py
python run_all.py data/transcripts    # explicit path
```

### Single file — Pipeline A (demo → v1)
```bash
python scripts/pipeline_a.py data/transcripts/demo_001.txt ACC-001
```

### Single file — Pipeline B (onboarding → v2)
```bash
python scripts/pipeline_b.py data/transcripts/onboarding_001.txt ACC-001
```

---

## Dashboard (with Auth + Supabase)

### Option A — Demo Mode (no database)
1. Open `dashboard/index.html` in your browser
2. Click **Demo Mode** — all pipeline data is embedded in the dashboard

### Option B — Full Mode with Supabase Auth
1. Create a free Supabase project at https://supabase.com
2. Run `configs/supabase_schema.sql` in your project SQL Editor
3. Get your Project URL and Anon key from Settings → API
4. Open dashboard → click **Configure DB** → enter your credentials
5. Create an account or login
6. Pipeline data syncs automatically on login

---

## Supabase Setup

```sql
-- In Supabase SQL Editor, run configs/supabase_schema.sql
-- This creates: clara_accounts, clara_pipeline_outputs, clara_tasks
-- Row-level security is enabled — authenticated users only
```

**Environment variables for DB sync:**
```bash
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

When set, `storage.py` upserts every saved memo + spec to Supabase automatically.

---

## n8n Workflow

### Setup
```bash
docker-compose up -d    # starts n8n at http://localhost:5678
```

### Import workflow
1. Open http://localhost:5678
2. New Workflow → Import → paste `workflows/clara_n8n_workflow.json`
3. Set env vars: `GROQ_API_KEY`, `SUPABASE_URL`, `SUPABASE_KEY`

### Endpoints (after activation)
```
POST /webhook/pipeline-a  { "account_id": "ACC-001", "transcript_text": "..." }
POST /webhook/pipeline-b  { "account_id": "ACC-001", "transcript_text": "..." }
POST /webhook/batch       {}
```

---

## Output Format

### Account Memo JSON (per account)
All required schema fields are populated:
- `account_id`, `company_name`, `business_hours` (days, start, end, timezone, **holidays**)
- `office_address`, `services_supported`, `emergency_definition`
- `emergency_routing_rules` (primary/backup phone, timeout, callback_promise_minutes, special_instructions)
- `non_emergency_routing_rules` (collect fields, callback_promise)
- `call_transfer_rules`, `integration_constraints`, `crm_systems`
- **`caller_verification`** (describes verification procedure if required)
- `geographic_service_area`, `special_rules`, `after_hours_flow_summary`, `office_hours_flow_summary`
- `questions_or_unknowns` (only genuinely missing critical items)

### Retell Agent Draft Spec (per account)
- `agent_name`, `version`, `voice_style`, `system_prompt`
- `key_variables` (all routing + timing values)
- `tool_invocation_placeholders` (hidden from caller)
- `call_transfer_protocol`, `fallback_protocol`
- `integration_constraints`, `crm_systems`
- `prompt_version_notes`

### System Prompt Features
Each generated prompt includes (where applicable):
- ✅ 7-step office-hours flow + 6-step after-hours flow
- ✅ Emergency vs non-emergency routing with exact phone numbers
- ✅ Transfer timeout and fallback language
- ✅ 911 advisory (ACC-004: panic/intruder calls)
- ✅ Caller verification procedure (ACC-004)
- ✅ Weekly rotating on-call note (ACC-003)
- ✅ Holiday blackout note (ACC-002, ACC-003)
- ✅ Geographic service area handling (ACC-002, ACC-005)
- ✅ Escalation judgment flag (ACC-005)
- ✅ Internal constraint block (never mentioned to callers)

### Versioning (v1 → v2)
- `changelog.json` — structured diff with field, old_value, new_value, reason
- `changelog.md` — human-readable changelog
- `changelog/MASTER_CHANGELOG.md` — all accounts in one file
- `resolved_in_onboarding` — list of unknowns that were resolved
- `merge_conflicts` — any values that differed between demo and onboarding

---

## Task Tracker (tasks.json)
Each pipeline run logs a task entry with status:
- `v1_complete_pending_onboarding` — after Pipeline A
- `v2_complete_ready_for_review` — after Pipeline B

---

## Known Limitations

1. **Rule-based extraction is limited** — set `GROQ_API_KEY` for accurate extraction of complex fields (geo area, nuanced special rules, etc.)
2. **Retell API** — no direct API call on free tier; outputs are designed for manual import (copy system_prompt_v2.txt into Retell UI)
3. **Rotating on-call** — primary phone must be updated manually in Clara dashboard each Monday; pipeline cannot automate this without a live webhook
4. **HubSpot/ServiceTrade sync** — integration constraint is documented but actual API calls to external CRMs require paid plans

---

## What Would Improve This in Production

1. **LLM with fine-tuning** — fine-tune on 50+ real onboarding call pairs for near-perfect extraction
2. **Retell API integration** — direct agent creation/update via Retell API (requires paid plan)
3. **CRM webhooks** — live HubSpot lead creation, ServiceTrade/Jobber job creation via API
4. **Audio transcription** — Whisper (local, free) for audio input instead of text-only
5. **Real task management** — Asana or Linear API for task tracking (instead of local JSON)
6. **Validation layer** — post-extraction schema validation to catch garbled fields
7. **Multi-tenant auth** — per-account user roles (admin vs viewer) in Supabase
8. **Diff notification** — email/Slack notification when v2 is ready for review

---

## Retell Manual Import

Since Retell's programmatic agent creation requires a paid plan:

1. Log into Retell dashboard
2. Create New Agent
3. Open `outputs/accounts/<account_id>/v2/system_prompt_v2.txt`
4. Paste into the System Prompt field
5. Set the agent name from `agent_spec_v2.json` → `agent_name`
6. Configure phone number transfer using `call_transfer_protocol.primary_number`

---

## File Structure

```
clara-v2/
├── README.md
├── run_all.py
├── requirements.txt
├── .env.example
├── .gitignore
├── docker-compose.yml
├── scripts/
│   ├── extractor.py
│   ├── prompt_generator.py
│   ├── merger.py
│   ├── versioning.py
│   ├── storage.py
│   ├── pipeline_a.py
│   └── pipeline_b.py
├── data/transcripts/
│   ├── demo_001.txt … demo_005.txt
│   └── onboarding_001.txt … onboarding_005.txt
├── outputs/
│   ├── tasks.json
│   ├── batch_summary.json
│   └── accounts/
│       └── ACC-001/ … ACC-005/
│           ├── v1/ (memo, spec, prompt)
│           └── v2/ (memo, spec, prompt, changelog.json, changelog.md)
├── changelog/
│   ├── MASTER_CHANGELOG.md
│   └── ACC-001_changelog.md … ACC-005_changelog.md
├── dashboard/
│   └── index.html
├── workflows/
│   └── clara_n8n_workflow.json
└── configs/
    └── supabase_schema.sql
```
