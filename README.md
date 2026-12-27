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
The GitHub Pages page has **demo auth only**: role (view/edit/admin) is selected by the email typed at sign-in, admin is avvari.kotesh@ranegroup.com, and people/lines/checkpoints persist in that browser's localStorage. Anyone can type any email, so this is for rehearsal/pitch only — not security.
Real version: Supabase (or Firebase) Auth with email OTP/magic link + Postgres tables `profiles(email, role)`, `lines`, `stations/checkpoints`, `incidents`, with Row Level Security: view = SELECT only, edit = INSERT/UPDATE on lines/checkpoints/incidents, admin = full access incl. role changes. The page then calls Supabase instead of localStorage; PLC/OPC UA ingestion and email alerts run server-side (Edge Functions / plant PC), never from the browser. Plant deployment can self-host Supabase/Postgres on the plant network if data must stay inside.
