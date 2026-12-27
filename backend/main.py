"""Plant Quality Copilot — backend email / escalation service.

Why this exists: a static GitHub Pages page cannot send email silently.
This FastAPI service runs on a plant PC / small server / cloud host, holds
the SMTP credentials server-side (never in the browser), resolves who gets
told from config/org_chart.csv, and sends a real email with the generated
failure tree (visual HTML + descriptive text + .txt attachment).

Run:
    pip install -r backend/requirements.txt
    cp backend/.env.example .env   # fill SMTP_* and API_KEY, never commit .env
    set -a; source .env; set +a
    uvicorn backend.main:app --host 0.0.0.0 --port 8001

Endpoints:
    GET  /health
    GET  /routing?line=FS1&step=acknowledge
    POST /alerts/escalation   (header X-API-Key: $API_KEY)
    POST /alerts/test         (header X-API-Key: $API_KEY) -> mail to admin

Escalation loop (each completed step mails the next responsible person):
    detected -> line_owner (acknowledge)
    acknowledge -> shift_quality_lead (containment)
    containment -> quality_engineer (8D/CAPA)
    capa -> quality_manager (lesson to knowledge base)
    lesson -> quality_manager + line_owner (closure & review)
    overdue (no ack in ack_minutes) -> next escalation_order person
"""
from __future__ import annotations

import csv
import html
import os
import re
import smtplib
import ssl
import secrets
import time
from collections import defaultdict, deque
from email.message import EmailMessage
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
ORG_CHART = Path(os.getenv("ORG_CHART_CSV", ROOT / "config" / "org_chart.csv"))
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "avvari.kotesh@ranegroup.com")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# step just completed -> (next step, responsible role)
NEXT_STEP = {
    "detected": ("acknowledge", "line_owner"),
    "acknowledge": ("containment", "shift_quality_lead"),
    "containment": ("capa", "quality_engineer"),
    "capa": ("lesson", "quality_manager"),
    "lesson": ("closure", "quality_manager"),
    "closure": ("closed", "line_owner"),
    "overdue": ("acknowledge", "shift_quality_lead"),
}

app = FastAPI(title="Plant Quality Copilot — email service", version="1.0.0", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("CORS_ORIGINS", "https://kotesh-avvari.github.io").split(",") if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)


class TreeBranch(BaseModel):
    name: str = Field(max_length=200)
    causes: list[str] = Field(default_factory=list, max_length=20)
    check_first: bool = False


class FailureTree(BaseModel):
    title: str = Field(max_length=300)
    branches: list[TreeBranch] = Field(default_factory=list, max_length=20)
    reading: str = Field(default="", max_length=4000)  # plain-English descriptive reading of the tree


class EscalationAlert(BaseModel):
    incident_id: str = Field(max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    line: str = Field(max_length=64)
    defect: str = Field(default="", max_length=200)
    rate_percent: Optional[float] = None
    limit_percent: float = 2.0
    step_completed: str = "detected"
    summary: str = Field(default="", max_length=4000)
    failure_tree: Optional[FailureTree] = None
    dashboard_url: str = "https://kotesh-avvari.github.io/Plant-quality-copilot/"
    extra_recipients: list[str] = Field(default_factory=list, max_length=5)


def load_org_chart() -> list[dict]:
    if not ORG_CHART.exists():
        return []
    with ORG_CHART.open(newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if str(r.get("active", "true")).lower() == "true"]


def resolve_recipients(line: str, role: str) -> list[str]:
    rows = load_org_chart()
    picked = [r["email"] for r in rows if r.get("line") in (line, "ALL") and r.get("role") == role]
    # Line-specific row wins over ALL row for the same role.
    specific = [r["email"] for r in rows if r.get("line") == line and r.get("role") == role]
    emails = specific or picked or [ADMIN_EMAIL]
    seen, out = set(), []
    for e in emails:
        e = e.strip()
        if EMAIL_RE.match(e) and e not in seen:
            seen.add(e); out.append(e)
    return out or [ADMIN_EMAIL]


def tree_text(tree: FailureTree) -> str:
    lines = [tree.title]
    for b in tree.branches:
        lines.append(f"{'★ ' if b.check_first else ''}├─ {b.name}")
        for c in b.causes:
            lines.append(f"│    └─ {c}")
    if tree.reading:
        lines += ["", "Reading the tree:", tree.reading]
    return "\n".join(lines)


def tree_html(tree: FailureTree) -> str:
    parts = [f"<h3 style='margin:16px 0 8px'>{html.escape(tree.title)}</h3>",
             "<table style='border-collapse:collapse;font-family:system-ui,sans-serif'>"]
    for b in tree.branches:
        star = "★ check first — " if b.check_first else ""
        causes = "<br>".join("• " + html.escape(c) for c in b.causes)
        bg = "#fff3e0" if b.check_first else "#f4f7fb"
        parts.append(
            f"<tr><td style='border:1px solid #ccd6e4;background:{bg};padding:8px 12px;"
            f"font-weight:600;vertical-align:top'>{star}{html.escape(b.name)}</td>"
            f"<td style='border:1px solid #ccd6e4;padding:8px 12px'>{causes}</td></tr>")
    parts.append("</table>")
    if tree.reading:
        parts.append(f"<p><b>Reading the tree:</b> {html.escape(tree.reading)}</p>")
    return "".join(parts)


_hits: dict = defaultdict(deque)
def rate_limit(bucket: str, limit: int = 30, window: int = 60) -> None:
    now = time.monotonic(); q = _hits[bucket]
    while q and q[0] < now - window: q.popleft()
    if len(q) >= limit: raise HTTPException(429, "Too many requests")
    q.append(now)

def require_api_key(x_api_key: Optional[str]) -> None:
    rate_limit("alerts")
    expected = os.getenv("API_KEY", "")
    if not expected:
        raise HTTPException(503, "API_KEY not configured on server")
    if not x_api_key or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(401, "Invalid or missing X-API-Key")


def send_email(to: list[str], subject: str, text: str, html_body: str,
               attachment_name: Optional[str] = None, attachment_text: Optional[str] = None) -> dict:
    host = os.getenv("SMTP_HOST", "")
    if not host:
        # Never pretend a mail was sent. Caller sees exactly what to configure.
        raise HTTPException(503, "SMTP not configured: set SMTP_HOST/SMTP_PORT/SMTP_USER/SMTP_PASSWORD/SMTP_FROM in .env (see backend/README.md)")
    port = int(os.getenv("SMTP_PORT", "587"))
    user, password = os.getenv("SMTP_USER", ""), os.getenv("SMTP_PASSWORD", "")
    sender = os.getenv("SMTP_FROM", user or ADMIN_EMAIL)
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = sender, ", ".join(to), subject
    msg.set_content(text)
    msg.add_alternative(html_body, subtype="html")
    if attachment_name and attachment_text:
        msg.add_attachment(attachment_text.encode(), maintype="text", subtype="plain", filename=attachment_name)
    context = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=context, timeout=30) as s:
            if user: s.login(user, password)
            s.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=30) as s:
            s.starttls(context=context)
            if user: s.login(user, password)
            s.send_message(msg)
    return {"sent": True, "to": to, "subject": subject, "smtp_host": host}


@app.get("/health")
def health():
    return {"ok": True, "smtp_configured": bool(os.getenv("SMTP_HOST")),
            "org_chart": str(ORG_CHART), "org_rows": len(load_org_chart())}


@app.get("/routing")
def routing(line: str = "FS1", step: str = "detected"):
    next_step, role = NEXT_STEP.get(step, NEXT_STEP["detected"])
    return {"line": line, "step_completed": step, "next_step": next_step,
            "responsible_role": role, "recipients": resolve_recipients(line, role)}


@app.post("/alerts/escalation")
def escalation(alert: EscalationAlert, x_api_key: Optional[str] = Header(default=None)):
    require_api_key(x_api_key)
    next_step, role = NEXT_STEP.get(alert.step_completed, NEXT_STEP["detected"])
    to = resolve_recipients(alert.line, role)
    for e in alert.extra_recipients:
        if EMAIL_RE.match(e) and e not in to:
            to.append(e)
    rate = f"{alert.rate_percent:.2f}% (limit {alert.limit_percent:.2f}%)" if alert.rate_percent is not None else "above limit"
    if not alert.dashboard_url.startswith("https://kotesh-avvari.github.io/"):
        alert.dashboard_url = "https://kotesh-avvari.github.io/Plant-quality-copilot/"
    alert.defect = alert.defect.replace("\r", " ").replace("\n", " ")
    subject = f"[{alert.incident_id}] {alert.line} {alert.defect} — next: {next_step} ({role.replace('_', ' ')})"
    tree = alert.failure_tree
    text = "\n".join(filter(None, [
        f"Incident {alert.incident_id} on line {alert.line}: {alert.defect} at {rate}.",
        alert.summary,
        f"Step completed: {alert.step_completed}. Next step: {next_step}, responsible: {role.replace('_', ' ')}.",
        "", tree_text(tree) if tree else "",
        "", f"Open the case: {alert.dashboard_url}",
        "Read-only monitoring: this mail does not stop the line or release material.",
    ]))
    html_body = (
        f"<div style='font-family:system-ui,sans-serif;color:#16283f'>"
        f"<h2 style='margin:0 0 8px'>{html.escape(alert.incident_id)} — {html.escape(alert.line)} {html.escape(alert.defect)}</h2>"
        f"<p>Reject rate <b>{html.escape(rate)}</b>. {html.escape(alert.summary)}</p>"
        f"<p>Step completed: <b>{html.escape(alert.step_completed)}</b> → next: <b>{html.escape(next_step)}</b> "
        f"({html.escape(role.replace('_', ' '))}).</p>"
        + (tree_html(tree) if tree else "")
        + f"<p><a href='{html.escape(alert.dashboard_url)}'>Open the case</a></p>"
        "<p style='color:#5a6b80'>Read-only monitoring: this mail does not stop the line or release material.</p></div>")
    result = send_email(to, subject, text, html_body,
                        f"{alert.incident_id}-failure-tree.txt", tree_text(tree) if tree else None)
    return {**result, "next_step": next_step, "responsible_role": role}


@app.post("/alerts/test")
def test_alert(x_api_key: Optional[str] = Header(default=None)):
    require_api_key(x_api_key)
    return send_email([ADMIN_EMAIL], "[Plant Quality Copilot] Email service test",
                      "Email service is configured and sending. Escalation mails will route by config/org_chart.csv.",
                      "<p>Email service is configured and sending. Escalation mails will route by <b>config/org_chart.csv</b>.</p>")
