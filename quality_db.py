"""Synthetic quality database + SOP set + SQL answering (vendored into this repo
so a clean clone runs without local paths). Synthetic data only."""
"""Plant Quality Copilot v0 - stdlib only, no API key, no installs.

Two routes, like the real GenAI version will have:
  1. Data question  -> parse intent -> generate SQL -> run on SQLite -> answer
  2. SOP question   -> TF-IDF retrieval over SOP docs -> return best match

Data is SYNTHETIC (seeded, labelled as such everywhere). Line C has an
injected scratch-defect drift in the last 10 days so trend questions have
a real signal to find. Nothing here goes on a resume until Kotesh can
explain and modify every function (see LESSONS.md).
"""
import math
import random
import re
import sqlite3
import time
from collections import Counter
from datetime import date, timedelta

LINES = ["A", "B", "C", "D"]
SHIFTS = ["morning", "afternoon", "night"]
DEFECTS = ["scratch", "dent", "misalignment", "contamination", "crack"]
END = date(2026, 12, 19)
DAYS = 45


def build_db():
    """Create synthetic quality_records: one row per line/shift/day/defect."""
    rng = random.Random(7)
    con = sqlite3.connect(":memory:")
    con.execute(
        "CREATE TABLE quality_records (day TEXT, line TEXT, shift TEXT,"
        " defect TEXT, units_produced INT, defects INT)"
    )
    rows = []
    for offset in range(DAYS):
        day = END - timedelta(days=DAYS - 1 - offset)
        for line in LINES:
            for shift in SHIFTS:
                units = rng.randint(380, 520)
                for defect in DEFECTS:
                    base = rng.uniform(0.002, 0.010)
                    # Injected signal: Line C scratch defects drift up late.
                    if line == "C" and defect == "scratch" and offset >= DAYS - 10:
                        base *= 1 + (offset - (DAYS - 10)) * 0.45
                    if shift == "night":
                        base *= 1.25
                    rows.append((str(day), line, shift, defect, units,
                                 max(0, round(units * base + rng.gauss(0, 0.6)))))
    con.executemany("INSERT INTO quality_records VALUES (?,?,?,?,?,?)", rows)
    return con


SOPS = {
    "SOP-01 scratch defects": "When scratch defects rise, stop and inspect "
        "fixture padding and conveyor guides for wear or trapped debris. "
        "Check the last tooling change, clean contact surfaces, run a "
        "first-piece inspection, and escalate to quality if the rate stays "
        "above the control limit for two consecutive shifts.",
    "SOP-02 control limits": "A process is out of control when a point falls "
        "outside the 3-sigma control limits, or seven consecutive points "
        "trend in one direction. Raise a quality alert, contain suspect "
        "stock since the last good check, and start root cause analysis.",
    "SOP-03 misalignment": "For misalignment, verify datum pins and clamp "
        "pressure, check torque sequence, and measure ten consecutive parts. "
        "If capability index Cpk is below 1.33, notify process engineering.",
    "SOP-04 contamination": "Contamination response: quarantine affected "
        "lots, check filter change dates and operator glove discipline, "
        "wipe-down schedule, and re-inspect before release.",
    "SOP-05 escalation": "Escalate to the shift quality lead when defect "
        "rate exceeds twice the baseline, any crack defect is found, or a "
        "customer-critical characteristic fails. Log the escalation number "
        "in the quality system within one hour.",
}


def tfidf_search(query, docs=SOPS):
    """Rank SOP docs by TF-IDF cosine similarity. Returns [(title, score)]."""
    def tokens(text):
        return re.findall(r"[a-z]+", text.lower())

    doc_tokens = {t: tokens(d) for t, d in docs.items()}
    df = Counter()
    for toks in doc_tokens.values():
        df.update(set(toks))
    n = len(docs)

    def vector(toks):
        tf = Counter(toks)
        return {w: (c / len(toks)) * math.log((n + 1) / (df[w] + 1) + 1)
                for w, c in tf.items() if w in df}

    qv = vector(tokens(query))
    scored = []
    for title, toks in doc_tokens.items():
        dv = vector(toks)
        dot = sum(qv[w] * dv.get(w, 0) for w in qv)
        norm = math.sqrt(sum(v * v for v in qv.values())) * \
            math.sqrt(sum(v * v for v in dv.values())) or 1
        scored.append((title, dot / norm))
    return sorted(scored, key=lambda x: -x[1])


def parse_intent(q):
    """Map a natural-language question to (intent, params). Rule-based v0;
    the LLM version later replaces this function, keeping the same intents."""
    q = q.lower()
    line = re.search(r"line\s+([abcd])\b", q)
    line = line.group(1).upper() if line else None
    defect = next((d for d in DEFECTS if d in q), None)
    # "last 3 days" -> take the number from the question (Kotesh, 22 Dec:
    # input the last-days number into the if-else, don't default to 30).
    last_n = re.search(r"last\s+(\d+)\s+days?\b", q)
    if last_n:
        days = int(last_n.group(1))
    elif "week" in q or "7 days" in q:
        days = 7
    elif "yesterday" in q:
        days = 1
    else:
        days = 30
    if any(w in q for w in ["what to do", "sop", "procedure", "escalate",
                            "control limit", "response", "when"]):
        return "sop", {}
    if "trend" in q or "rising" in q or "increasing" in q:
        return "trend", {"line": line, "defect": defect}
    if "shift" in q:
        return "by_shift", {"days": days, "line": line}
    if "top defect" in q or "most common defect" in q:
        return "top_defect", {"line": line, "days": days}
    return "by_line", {"days": days, "defect": defect}


def answer(con, question):
    intent, p = parse_intent(question)
    if intent == "sop":
        title, score = tfidf_search(question)[0]
        return intent, None, f"[{title} · match {score:.2f}] {SOPS[title]}"
    since = str(END - timedelta(days=p.get("days", 30) - 1))
    if intent == "by_line":
        units = "SUM(units_produced)" if p["defect"] else "SUM(units_produced)/5"
        sql = (f"SELECT line, SUM(defects), {units} FROM "  # /5: units repeat per defect row
               "quality_records WHERE day >= ? " +
               ("AND defect = ? " if p["defect"] else "") +
               "GROUP BY line ORDER BY SUM(defects) DESC")
        args = (since, p["defect"]) if p["defect"] else (since,)
    elif intent == "by_shift":
        # Kotesh, 22 Dec: "Just put AND line = C" — filter when a line is named.
        sql = ("SELECT shift, SUM(defects), SUM(units_produced)/5 FROM "
               "quality_records WHERE day >= ? " +
               ("AND line = ? " if p.get("line") else "") +
               "GROUP BY shift ORDER BY SUM(defects) DESC")
        args = (since, p["line"]) if p.get("line") else (since,)
    elif intent == "top_defect":
        sql = ("SELECT defect, SUM(defects), SUM(units_produced) FROM "
               "quality_records WHERE day >= ? " +
               ("AND line = ? " if p["line"] else "") +
               "GROUP BY defect ORDER BY SUM(defects) DESC")
        args = (since, p["line"]) if p["line"] else (since,)
    else:  # trend: weekly totals for one line/defect
        sql = ("SELECT substr(day,1,7) || ' w' || "
               "((cast(substr(day,9,2) as int)-1)/7+1), SUM(defects), "
               "SUM(units_produced) FROM quality_records WHERE line = ? "
               "AND defect = ? GROUP BY 1 ORDER BY 1")
        args = (p["line"] or "C", p["defect"] or "scratch")
    rows = con.execute(sql, args).fetchall()
    lines = [f"{name}: {d} defects / {u} units ({100*d/max(u,1):.2f}%)"
             for name, d, u in rows]
    return intent, sql, "\n".join(lines)


EVAL = [
    ("Which line had the most defects yesterday?", "by_line"),
    ("Which line had the most defects this week?", "by_line"),
    ("Show scratch defects by line", "by_line"),
    ("Which shift has the most defects?", "by_shift"),
    ("Which shift on line C has the most defects this week?", "by_shift"),
    ("Which shift on line C last 3 days?", "by_shift"),
    ("Show defects by line last 3 days", "by_line"),
    ("Top defect on line C this week", "top_defect"),
    ("Most common defect overall", "top_defect"),
    ("Trend of scratch defects on line C", "trend"),
    ("Are crack defects increasing on line B?", "trend"),
    ("What to do when scratch defects rise?", "sop"),
    ("When should we escalate a quality issue?", "sop"),
    ("What is the SOP for contamination response?", "sop"),
    ("Explain control limits procedure", "sop"),
]


def run_eval(con):
    start = time.time()
    correct = 0
    for question, expected in EVAL:
        intent, _, _ = answer(con, question)
        correct += intent == expected
    ms = (time.time() - start) * 1000 / len(EVAL)
    return correct, len(EVAL), ms


if __name__ == "__main__":
    con = build_db()
    for q in ["Which line had the most defects this week?",
              "Trend of scratch defects on line C",
              "What to do when scratch defects rise?"]:
        intent, sql, ans = answer(con, q)
        print(f"\nQ: {q}\nroute={intent}" + (f"\nSQL: {sql}" if sql else ""))
        print(ans)
    c, n, ms = run_eval(con)
    print(f"\nEval: route accuracy {c}/{n} = {100*c/n:.0f}% · {ms:.1f} ms/question")
