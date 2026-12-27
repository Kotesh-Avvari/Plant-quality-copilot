# Backend email service + real auth path

A static page cannot send email silently or hold secrets. This folder is the
small server that does it for real. Nothing here sends mail until SMTP is
configured — the API returns `503 SMTP not configured` instead of pretending.

## 1. Fill the org chart
Edit `config/org_chart.csv`: one row per line × role
(`line_owner`, `shift_quality_lead`, `quality_engineer`, `quality_manager`).
Rows route every role to Kotesh Avvari <avvari.kotesh@ranegroup.com> and Bharath K <k.bharath-contr@ranegroup.com>; replace names/emails with
the real owners. `ack_minutes` = time before the overdue escalation mails the
next person.

## 2. Configure SMTP (server-side only)
```bash
cp backend/.env.example .env   # fill SMTP_* + API_KEY; never commit .env
```
Preferred: plant SMTP relay or a dedicated `quality.alerts@…` mailbox with an
app password (Microsoft 365 / Gmail). Do not use a personal password, and do
not paste credentials into chat or the repo.

## 3. Run
```bash
pip install -r backend/requirements.txt
set -a; source .env; set +a
uvicorn backend.main:app --host 0.0.0.0 --port 8001
curl localhost:8001/health
curl "localhost:8001/routing?line=FS1&step=detected"
curl -X POST localhost:8001/alerts/test -H "X-API-Key: $API_KEY"
```

## 4. Escalation call (each completed step mails the next owner)
```bash
curl -X POST localhost:8001/alerts/escalation \
  -H "Content-Type: application/json" -H "X-API-Key: $API_KEY" \
  -d '{"incident_id":"INC-001","line":"FS1","defect":"scratch",
       "rate_percent":2.81,"limit_percent":2.0,"step_completed":"detected",
       "summary":"Scratch rejects rose 0.65% to 2.81% at OP12.",
       "failure_tree":{"title":"Failure tree — FS1 scratch rise",
         "branches":[{"name":"Fixture at OP12","check_first":true,
                      "causes":["Padding worn","Debris on locating face"]},
                     {"name":"Handling","causes":["Conveyor guides","Part-to-part contact"]}],
         "reading":"Check fixture padding first; it matches the step change."}}'
```
Mail is multipart: visual HTML tree + descriptive text + failure-tree `.txt`
attachment. Loop: detected→line owner, acknowledge→shift quality lead,
containment→quality engineer (8D), capa→quality manager (lesson),
lesson→closure.

## 5. Real login / roles (Supabase)
Run `supabase/schema.sql` in the Supabase SQL editor, enable email OTP/magic
link, sign up once as avvari.kotesh@ranegroup.com, then promote:
```sql
update public.profiles set role='admin' where email='avvari.kotesh@ranegroup.com';
```
Admin then adds people and sets view/edit/admin (admin can promote admins).
RLS enforces it server-side: view=read, edit=lines/checkpoints/incidents,
admin=people/org/thresholds. Self-host Supabase/Postgres on the plant network
if data must stay inside; the email service can run on the same plant PC.
