# Plant Quality Copilot v2
Hybrid RAG (BM25 + dense embeddings) + reranking + guardrail + citations over 6 SOPs, SQL route for quality data. Synthetic data. Run: python3 copilot_v2.py
Next: replace hashing embeddings with sentence-transformers, Chroma vector DB, LangGraph router, LLM generation, Ragas eval, FastAPI.

## Architecture
Question -> Router -> SQL route (quality_records) OR RAG route (chunk -> embed+BM25 hybrid -> rerank -> guardrail -> cited answer)
## Run UI/API
python3 app.py  # http://127.0.0.1:8000 , GET /ask?q=...
## Roadmap to big
Real embeddings (sentence-transformers) -> Chroma -> LangGraph -> LLM generation -> Ragas 50Q eval -> Docker -> auth -> IQMRS integration

## Status 2026-12-27
Phase1 Chroma embeddings, Phase2 LangGraph agent, Phase3 eval/guardrail, Phase4 Docker+manual, PLC simulator+ingestion. IQMRS integration: incident webhook -> agent run -> SOP+RCA draft -> owner routing.

## Access: demo now, real backend next
The GitHub Pages page has **demo auth only**: role (view/edit/admin) is selected by the email typed at sign-in, admins are Kotesh Avvari <avvari.kotesh@ranegroup.com> and Bharath K <k.bharath-contr@ranegroup.com>, and people/lines/checkpoints persist in that browser's localStorage. Anyone can type any email, so this is for rehearsal/pitch only — not security.
Real version: Supabase (or Firebase) Auth with email OTP/magic link + Postgres tables `profiles(email, role)`, `lines`, `stations/checkpoints`, `incidents`, with Row Level Security: view = SELECT only, edit = INSERT/UPDATE on lines/checkpoints/incidents, admin = full access incl. role changes. The page then calls Supabase instead of localStorage; PLC/OPC UA ingestion and email alerts run server-side (Edge Functions / plant PC), never from the browser. Plant deployment can self-host Supabase/Postgres on the plant network if data must stay inside.

## Dashboard (GitHub Pages rehearsal)
Live: https://kotesh-avvari.github.io/Plant-quality-copilot/ — single-file `index.html`, sample data, demo auth.
Includes: andon line strip, live per-line charts + layouts, rejection trend, Pareto, OP12 torque, SPC, OEE/downtime/COPQ, incidents with failure tree + containment + acknowledge, escalation routing (alerts to Kotesh Avvari <avvari.kotesh@ranegroup.com> + Bharath K <k.bharath-contr@ranegroup.com>), Copilot with SOP citations + refusal, lessons/8D, audit log, admin people/access (view/edit/admin, admin can promote another admin), add checkpoints/new lines, alert thresholds, CSV export + print/PDF, dark/light toggle, keyboard shortcuts (`1-4`, `D`, `T`, `P`, `/`, `?`), and a 6-step guided tour for the manager pitch.
Honest limit: front-end rehearsal only. Real login, live PLC/OPC UA, server email triggers and persistence need the backend above; pitch it as the exact flow on sample data, then a read-only parallel trial.

## Escalation loop + email trigger (2026-12-27)
Dashboard loop per incident: Detected & routed (line owner) → Acknowledge (line owner) → Containment checklist (shift quality lead) → 8D/CAPA (quality engineer) → Lesson to knowledge base (quality manager) → Closure & review. Completing a step rewrites the escalation email for the next owner and records it in the audit log/timeline; state persists in localStorage (`pqc_workflow`).
Failure tree is generated per incident type (scratch / torque / contamination), shown as an SVG tree with a plain-English reading, and embedded in the email body as an indented text tree (★ = check first).
Email: **Open mail app & send** / **Email next owner** are real `mailto:` triggers addressed to Kotesh Avvari <avvari.kotesh@ranegroup.com> and Bharath K <k.bharath-contr@ranegroup.com> with subject/body prefilled — the user presses Send in their mail app. Fully automatic sending with no click is impossible from a static browser page; it needs a backend mail service (SMTP relay or mail API such as Microsoft Graph / Gmail API) triggered server-side by the incident workflow, with the org chart (line owners, shift lead, quality manager) stored server-side. All routes currently point to both avvari.kotesh@ranegroup.com and k.bharath-contr@ranegroup.com.

## Backend email service + Supabase (2026-12-27 loop)
Real automatic email now has server code in-repo: `backend/main.py` (FastAPI)
resolves recipients from `config/org_chart.csv` (all routes to
Kotesh Avvari <avvari.kotesh@ranegroup.com> + Bharath K <k.bharath-contr@ranegroup.com>; replace with real line owners / shift lead /
quality engineer / quality manager), sends multipart mail via SMTP with the
generated failure tree as visual HTML + descriptive text + `.txt` attachment,
and advances the loop detected→acknowledge→containment→8D→lesson→closure,
mailing the next responsible person at each step. Without SMTP configured it
returns 503 — it never claims a mail was sent. Setup: `backend/README.md`.
Real login/roles: `supabase/schema.sql` (profiles/lines/stations/org_chart/
incidents/workflow_events/lessons/audit_log + RLS view/edit/admin; admins =
Kotesh Avvari <avvari.kotesh@ranegroup.com> + Bharath K <k.bharath-contr@ranegroup.com>, can promote other admins).

## Loop pass — weekly report, radar, mobile bottom nav (2026-12-27)
- **Weekly report generator** (Overview): 7/14/30-day report vs the previous
  period — headline, line-by-line rejects vs limit, open incidents, top
  defects, top downtime reason, next week's actions. Download `.txt`, copy,
  or email (mailto) to Kotesh Avvari + Bharath K. Auto-generated on sign-in.
- **Line comparison radar** (Lines): six axes (quality, reject control,
  availability, performance, OEE, stability), further out is better, plus a
  ranked overall-score table naming each line's strongest/weakest axis.
  New lines join the radar automatically.
- **Mobile bottom nav** (≤900px): fixed Overview / Lines / Incidents
  (badge) / Copilot / Admin bar with safe-area padding; top nav hides,
  toast/tour sit above it, Admin stays hidden for view access.
