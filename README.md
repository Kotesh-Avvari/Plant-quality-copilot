# Plant Quality Copilot v2
Live dashboard: https://kotesh-avvari.github.io/Plant-quality-copilot/ (hard-refresh Ctrl+Shift+R after updates)
Hybrid RAG (BM25 + dense embeddings) + reranking + guardrail + citations over 10 synthetic SOPs, SQL route for quality data, LangGraph agent (runs without LangGraph installed), Chroma/sentence-transformers in `requirements-rag.txt`. Synthetic data only — no real ZF SOPs.
Run: `python3 copilot_v2.py` · API: `python3 app.py` (`/`, `/health`, `/ask?q=...`) · Tests: `python3 test_copilot.py`, backend: `pip install -r backend/requirements.txt && python3 backend/test_backend.py`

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

## Loop pass — predictive forecast + what-if simulator (2026-12-27)
- **Predictive alert forecast** (Overview): linear trend + EWMA on the last
  30 days per line, 7/14/30-day horizon, ±1σ band chart, forecast vs limit,
  days-to-limit, alert level (Act now / High / Watch / In control) and the
  action to take. Email (mailto) or copy the forecast to
  Kotesh Avvari + Bharath K. Copilot answers "forecast / predict / cross".
  Verified on current data: FS1 = Act now (2.81%, +5.9 bp/day), SPR4.1 /
  SPR8 / ESA4.0 = In control, no crossing in 90 days.
- **What-if simulator** (Lines): pick a line, move defect-reduction and
  downtime-reduction sliders (or presets: fix fixture padding −40%,
  calibrate tool + socket −25%, extra inspection + cleaning), set
  parts/day, cost/reject and working days. Shows new reject rate vs limit,
  first-pass yield, OEE, rejects avoided/day and ₹ saving/month + year.
  Example: FS1 −40% defects → 2.81% → 1.69% (back inside the 2% limit),
  ~20 rejects/day avoided at 1,800 parts/day. Save as target
  (`pqc_whatif`, audit-logged) or email the scenario to Kotesh + Bharath.
  Copilot answers "what if / simulate / saving".

## Final midnight summary — 2026-12-27 → 28 (loop till 12 AM)
What was built today, in order:
1. **Copilot v2 core** — hybrid RAG (BM25 + embeddings, Chroma,
   sentence-transformers), LangGraph agent (SQL + RAG + escalation),
   Ragas-style eval (precision@1 1.00), guardrail refusal, PLC simulator,
   SOP/CSV ingestion, IQMRS bridge, Docker + plant user manual.
   12,960 synthetic quality records, 10 synthetic SOPs.
2. **Manager-pitch dashboard** (GitHub Pages, single file) — IQMRS-style
   human wording, email/mobile + OTP + forgot-password login, andon strip,
   KPI rings, live per-line charts with line layout under each graph,
   rejection trend, Pareto, OP12 torque stream, failure tree (visual SVG +
   plain-English reading, generated per incident type).
3. **Pages, not one scroll** — Overview / Lines / Incidents / Copilot /
   Admin. Admin sub-pages: People & access (view/edit/admin, admin can
   promote another admin), Edit lines (create line, add checkpoint),
   Thresholds, Setup & audit. Mobile bottom nav, dark/light, tour,
   keyboard shortcuts, global search, notifications bell + SLA timers,
   create-incident, weekly report generator, line radar + ranking.
4. **Quality depth** — SPC p-chart with Western Electric run rules, OEE,
   shift comparison, downtime reasons, cost of poor quality (₹),
   lessons learnt (searchable), 8D/CAPA, audit log, CSV export, print/PDF,
   touch tooltips, predictive forecast, what-if simulator.
5. **Escalation loop + real email path** — Detected → Acknowledge
   (line owner) → Containment (shift quality lead) → 8D/CAPA (quality
   engineer) → Lesson to knowledge base (quality manager) → Closure, each
   step triggering the next responsible person. All roles currently route
   to **Kotesh Avvari <avvari.kotesh@ranegroup.com> + Bharath K
   <k.bharath-contr@ranegroup.com>** everywhere (dashboard, org chart,
   routing, backend). Failure tree is embedded in the email body.
   Real alert emails were sent to the work mail today from Gmail.
   In-page buttons are real `mailto:` triggers; silent auto-send has
   server code ready (`backend/main.py` FastAPI + SMTP, org chart CSV,
   Supabase schema + RLS) and returns 503 until SMTP is configured —
   it never claims a mail was sent.

Honest gaps (say these plainly in the pitch):
- Dashboard is a front-end rehearsal: sample data, demo auth in
  localStorage (anyone can type the admin email), simulated OTP,
  mailto needs the sender's tap. Real login/roles/persistence need the
  Supabase/plant backend in `supabase/schema.sql`.
- No live PLC/OPC UA feed yet — read-only counters + current SOPs are
  loaded in a supervised parallel trial, never PLC writes/material release.
- Silent automatic email needs, from IT/user: real org chart (replace
  Kotesh + Bharath demo routing), an SMTP relay or alerts mailbox
  (secret entered server-side in `.env`, never in chat/repo), and a host
  (plant PC/server/cloud) for the backend + database.
- Forecast/what-if are decision aids on sample data (trend + EWMA,
  slider arithmetic), not guarantees; confirm at the checkpoint.

Tomorrow's pitch (2 minutes): Overview andon (FS1 red) → forecast
(FS1 Act now, others in control) → Lines FS1 chart/layout + SPC →
Incidents failure tree + containment → Copilot SOP answer → Admin
access → ask: read-only parallel trial on one line.
Live: https://kotesh-avvari.github.io/Plant-quality-copilot/
Repo: https://github.com/Kotesh-Avvari/Plant-quality-copilot

## Loop pass — responsive QA + PWA installable (2026-12-27, till midnight)
- **One page, both screens:** desktop window (1440/1920, top nav, 2–4 column
  grids) and mobile (bottom nav, single column, 44px tap targets, 16px inputs
  so iOS does not zoom, safe-area insets, `100dvh` login) — layout follows
  the screen it is opened on. Tables are real tables on desktop and
  swipe-scroll on mobile; notifications panel, search, user rows, workflow
  steps and KPI/andon grids reflow at 900/600/380px.
- **Installable PWA:** `manifest.webmanifest` (standalone, theme #0a1d39,
  SVG icon + 192/512 PNG icons embedded as data URIs because the snapshot
  push is UTF-8-only) + `icon.svg`. Install via browser menu → Install app /
  Add to Home Screen; an Install button appears in the footer when the
  browser offers it.
- **Offline cache:** `sw.js` precaches the console shell (index, manifest,
  icon). Navigation is network-first so an online open always gets the fresh
  dashboard, with the cached shell as offline fallback; static assets are
  cache-first. Footer states it plainly: offline = cached shell only, alerts /
  email / fresh data need a connection, cached numbers can be stale.

## Loop pass — shift handover + calibration tracker (2026-12-27, till midnight)
- **Shift handover log** (Overview): outgoing lead records shift, line,
  what happened and what to watch (one-click draft from open incidents);
  incoming lead acknowledges in the console. Unacknowledged handovers stay
  flagged amber, ring the notifications bell, persist in localStorage
  (`pqc_handover`), are audit-logged, and the latest can be emailed
  (mailto) to Kotesh Avvari + Bharath K. View access is read-only.
- **Calibration due tracker** (Lines): torque tools, gauges and testers
  with last-calibrated date, interval, due date and owner. Overdue is red,
  due within 14 days amber, otherwise green; summary pills count each.
  Edit/admin can add instruments, mark calibrated today (due date rolls
  forward by interval) or remove; the due/overdue list emails (mailto) to
  Kotesh + Bharath. Persists in localStorage (`pqc_calibration`), included
  in backup/restore and reset. Copilot answers "handover" and
  "calibration due" questions; both tools are in global search.
- New user-entered text in both tools is HTML-escaped before rendering.

## Training matrix & document control (Admin)

- **Training matrix** (Admin → Training matrix): people × skills/SOPs, levels
  not trained / supervised / unsupervised / can train others. Click a cell to
  change level (edit/admin); unsupervised+ stamps a 12-month refresher.
  Overdue refreshers, due-within-60-days and coverage gaps (fewer than two
  people current unsupervised) are flagged, exportable as CSV and emailable
  to Kotesh Avvari + Bharath K. Stored in `localStorage` (`pqc_training`).
- **Document control** (Admin → Document control): SOP-01…SOP-10 register with
  version, effective/review dates, owner and status. Issuing a new version
  archives the superseded one to version history; admin can mark obsolete.
  Reviews overdue / due within 30 days are flagged, exportable and emailable.
  Stored in `localStorage` (`pqc_docs`). Both are included in backup/restore
  and cleared by Reset saved data. Server deployment should hold these with
  people & access so there is one controlled copy.


## Supplier quality & LPA (Admin)

- **Supplier quality**: scorecard (quality/delivery/responsiveness, A–D grade), PPM vs target, lots rejected/received, status (Approved / Watch / Controlled shipping), open SCARs with raise/close, next supplier audit, watchlist email to Kotesh + Bharath, CSV export. Seed rows use SUP codes — replace with the approved vendor list.
- **LPA audit schedule**: layered process audits (operator daily / team leader weekly / manager monthly), due/overdue states, complete (auto-schedules next layer), reschedule, plan-next-7-days, CSV export, due/overdue email.

## Functionality fix loop (2026-12-28)
- Sidebar mode grid fixed (header full width, sidebar left, main right — main no longer squeezed into the sidebar column); header no longer clips Sign out.
- Failure tree: dynamic width per branch count, wrapped labels (no clipped branches), tap a branch to select the check; tree, SLA timers, timeline, workflow, containment labels, 8D form (now stored per incident) and escalation email all follow the selected/new incident — nothing stays stuck on INC-001. "Now viewing" banner states the active case.
- Email: mailto recipients keep the comma between Kotesh + Bharath (some mail apps rejected the encoded form); added Open in Gmail compose alongside mail app + copy. Silent auto-send still needs backend SMTP.
- Dark mode: kbd/modal/pills/tree/search/notifications/SLA surfaces themed; toggle shows current mode; charts redraw with dark axes.
- Data explorer on Overview: the full 180-day, 12,960-row dataset (4 lines × 3 shifts × 6 defects) with line/defect/shift/date filters, summary stats, daily-defects chart, paginated table (25/page) and filtered/full CSV download; repo CSV at `data/quality_records.csv`.
- Service worker cache bumped to pqc-shell-v2 so browsers pick up the fixed shell.

## Functionality loops 13–17 (2026-12-28)
- 13: `demo.py` runs on a core install (agent falls back without LangGraph); PLC ingest idempotent (re-runs do not duplicate parts).
- 14–15: Copilot Pareto/OEE/shift/downtime/scratch/radar/SPC/acknowledgement answers are computed from the live dataset, thresholds and workflow state — no static numbers.
- 16: `test_copilot.py` actually executes its tests when run directly; backend test prints the exact install command when FastAPI is missing.
- 17: `app.py` API precision — `/health`, 404 for unknown paths, 400 for empty/over-long questions, threaded server with a fresh DB connection per request.
Honest limits unchanged: demo/localStorage auth, email is mailto/Gmail press-Send until backend SMTP + org chart + hosting, in-page Copilot is keyword-matched (RAG engine in repo), data/PLC are synthetic/simulated.
