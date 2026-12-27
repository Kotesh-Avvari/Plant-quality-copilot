# Plant Quality Copilot - User Manual (Plant Setup)
## 1. What it is
Plugin beside IQMRS/MES: PLC OK/NOK data + SOP documents -> English Q&A, alerts, escalation drafts. Read-only, never writes to PLC.
## 2. Prerequisites
Plant PC/server (4 CPU, 8GB RAM), Docker or Python 3.12, network access to OPC UA server (read-only user), SOP PDFs, quality DB/CSV export, LLM API key (optional, extractive mode without).
## 3. Install
git clone https://github.com/Kotesh-Avvari/Plant-quality-copilot
cd Plant-quality-copilot
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
## 4. Load SOPs
Place SOP PDFs/text in sops/, run ingestion (ingest.py), verify chunk count and citations on test questions.
## 5. Connect PLC (read-only)
OPC UA endpoint opc.tcp://<plc>:4840, subscribe station tags: part_id, ok_nok, torque, timestamp. Replace plc_simulator.stream() with asyncua subscription. Test with simulator first: python plc_simulator.py
## 6. Connect quality data
CSV/DB with day,line,shift,defect,units_produced,defects. Load via ingest.py, check totals against MES report.
## 7. Run
python app.py -> http://127.0.0.1:8000 ; Docker: docker build -t copilot . && docker run -p 8000:8000 copilot
## 8. Validate before go-live
Run eval_ragas.py, agent.py test questions, guardrail test, compare SQL answers with manual report for 7 days parallel run.
## 9. Safety & governance
Read-only PLC, human approves escalation/containment, audit log, role auth, no safety decisions by LLM, PPAC/confidential SOPs stay on plant network, backup chroma_db + plant.db.
## 10. Troubleshooting
Wrong SOP: check chunking/metadata. No data: OPC UA tags/network. Hallucination: lower threshold, check citations. Slow: cache embeddings, smaller model.
