# Security notes — Plant Quality Copilot

## Severity summary (audit 2026-12-27)
- **HIGH (by design, demo): localStorage auth.** The GitHub Pages page picks role
  (view/edit/admin) from the email typed; any password works. Anyone can type the
  admin email. This is NOT access control. Real login must use Supabase/plant
  backend auth (schema in supabase/schema.sql) with server-side RLS before any
  real plant data, SOPs, or personal data beyond demo routing emails is loaded.
- **MEDIUM fixed: stored XSS surface.** User-entered names, lessons, incidents,
  audit entries, notifications, search results, CSV import notes and line names
  were interpolated into innerHTML. Now escaped with escHtml(). Remaining
  innerHTML uses static/derived numeric data. Inline onclick handlers remain,
  so CSP allows 'unsafe-inline' scripts — removing inline handlers is the next
  hardening step before a strict CSP.
- **MEDIUM fixed: backend fail-open API key.** If API_KEY was unset, alert
  endpoints accepted anyone (email relay abuse). Now fail-closed (503),
  constant-time compare, 30 req/min rate limit, input length caps,
  dashboard_url allowlist, subject newline stripping, docs endpoints disabled.
- **LOW fixed:** CSP + referrer meta, CSV formula-injection guard on exports,
  2 MB CSV import cap.
- **Secrets scan:** no API keys/tokens/private keys in repo; .env gitignored;
  SMTP/API secrets only via server environment.
- **Dependencies:** backend pinned floors (fastapi/uvicorn/pydantic); root
  requirements (chromadb/sentence-transformers/langgraph) unpinned — pin and
  run pip-audit in CI before plant deployment. No JS dependencies/CDN.

## Rules
- Never commit .env, SMTP passwords, API keys, real SOPs, or org data beyond
  approved routing emails.
- Backend must run behind HTTPS with API_KEY set; CORS_ORIGINS restricted.
- Rotate API_KEY/SMTP app password if shared.
