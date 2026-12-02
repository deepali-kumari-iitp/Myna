"""Render executive-ready PDFs for Dashboard, 1-Page Insight Note, and Data Governance."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DELIV = ROOT / "deliverables"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

INSIGHT_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Myna Bolo — Insight Note &amp; Learning Agility</title>
<style>
  @page { size: A4; margin: 14mm 15mm; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #1f2430; margin: 0; font-size: 11px; line-height: 1.42; }
  h1 { margin: 0 0 2px; font-size: 18px; color: #9f1239; }
  .meta { font-size: 10px; color: #5e6675; margin-bottom: 10px; padding-bottom: 6px; border-bottom: 1.5px solid #e5e0dc; }
  h2 { margin: 10px 0 4px; font-size: 12.5px; color: #9f1239; text-transform: uppercase; letter-spacing: 0.03em; }
  ul, ol { margin: 3px 0 6px; padding-left: 16px; }
  li { margin-bottom: 4px; }
  .box { background: #faf8f6; border-left: 3px solid #9f1239; padding: 7px 10px; margin: 6px 0; border-radius: 0 4px 4px 0; }
  .kpi-strip { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 8px 0; }
  .kpi { border: 1px solid #e5e0dc; border-radius: 5px; padding: 6px 8px; background: #fff; }
  .kpi .v { font-size: 15px; font-weight: 700; color: #1f2430; }
  .kpi .l { font-size: 9.5px; color: #5e6675; }
  .divider { border-top: 1px dashed #d6d0cb; margin: 10px 0 6px; }
</style>
</head>
<body>
  <h1>Myna Bolo — Executive Insight Note (Task E)</h1>
  <div class="meta">Scope: Cleaned synthetic dataset (Aug 2026 – Jan 2027) · 120 unique users · 1,378 valid-taxonomy events (1,379 FK-valid minus E00021 unknown_event) · 450 chatbot interactions</div>

  <div class="kpi-strip">
    <div class="kpi"><div class="v">99.2% vs 75.0%</div><div class="l">Chatbot Logs vs Start Event (24.2 pp gap)</div></div>
    <div class="kpi"><div class="v">25.6%</div><div class="l">Unresolved Chats (60 Escalated, 55 Unanswered)</div></div>
    <div class="kpi"><div class="v">31.8%</div><div class="l">Menstrual Health Unresolved Rate (#1 Volume)</div></div>
    <div class="kpi"><div class="v">81.8% vs 100%</div><div class="l">M+1 Retention: Referral vs Community</div></div>
  </div>

  <h2>Three Key Findings</h2>
  <ol>
    <li><strong>Critical Chatbot Telemetry Gap (24.2 pp undercount):</strong> <strong>119 of 120 users (99.17%)</strong> have logged conversations in <code>chatbot_interactions</code>, yet only <strong>90 of 120 (75.0%)</strong> fired a <code>chatbot_start</code> event in <code>events</code>. Relying on <code>chatbot_start</code> understates adoption by 29 users.</li>
    <li><strong>Menstrual Health &amp; Nutrition Lead Unresolved Volume:</strong> Overall, 335/450 (74.4%) chats are <code>Answered</code>, 60 (13.3%) <code>Escalated</code>, and 55 (12.2%) <code>Unanswered</code>. <strong>Menstrual health</strong> is #1 in volume (85 chats) with a <strong>31.8%</strong> unresolved rate (15 Escalated, 12 Unanswered), followed by <strong>Nutrition</strong> (<strong>28.6%</strong>: 10 Escalated, 8 Unanswered of 63). <em>(Directional; n=63–85 per topic.)</em></li>
    <li><strong>Community &amp; Partner Channels Show Higher Directional Retention:</strong> Of 81 M0-active users, 75 (92.6%) returned in Month+1. <strong>Referral</strong> had <strong>81.8%</strong> retention (18/22; 4 of 6 drop-offs: <code>U0038, U0039, U0075, U0089</code>), vs <strong>100.0% (17/17)</strong> for <strong>Community outreach</strong> and <strong>95.7% (22/23)</strong> for <strong>Partner organisation</strong>. <em>(Directional only: n=17–23 per channel, ~4-user difference.)</em></li>
  </ol>

  <h2>Two Practical Recommendations</h2>
  <ul>
    <li><strong>Product — Server-Side <code>chatbot_start</code> Instrumentation:</strong> Emit a unified <code>chatbot_start</code> event whenever a new <code>interaction_id</code> is created across Web, Android, and WhatsApp to close the 24.2 pp tracking gap.</li>
    <li><strong>Programme — Audit Unresolved Menstrual Health &amp; Nutrition Queries:</strong> Review the 27 unresolved Menstrual health and 18 unresolved Nutrition queries to expand vernacular FAQ flows and tighten counsellor escalation routing.</li>
  </ul>

  <h2>Dataset Limitation, Future-Date Sensitivity &amp; Next Request</h2>
  <div class="box">
    <strong>Limitation &amp; Sensitivity:</strong> Small sample (120 users), no post-escalation resolution outcomes, and future-dated records past 2026-12-02 (221 events, 72 chats). As of 2026-12-02, Dec MAU drops 52 &rarr; 10 and Jan MAU 13 &rarr; 0, while Aug–Oct M+1 retention is unaffected.<br/>
    <strong>Next Request:</strong> Counsellor resolution timestamps/outcomes for <code>Escalated</code> chats and query language metadata before reallocating outreach budgets.
  </div>

  <div class="divider"></div>
  <h1>Learning Agility Note (Task F)</h1>
  <ul>
    <li><strong>What I Explored:</strong> Pre-aggregating two 1:N child tables in separate SQLite CTEs before joining to <code>users</code> (Q5), plus <code>DENSE_RANK()</code> window functions (Q6) and calendar-month cohort logic (Q7).</li>
    <li><strong>What I Learned:</strong> Joining <code>events</code> and <code>chatbot_interactions</code> directly on <code>user_id</code> causes row multiplication (fan-out); pre-aggregating each table in CTEs keeps user totals exact. Official SQLite date/window docs also clarified why <code>NULL</code> timestamps (<code>E00031</code>) must be filtered before monthly cohort joins.</li>
    <li><strong>Next Step:</strong> Test rolling 30-day retention windows on larger production logs to avoid end-of-month boundary bias.</li>
  </ul>
  <div style="margin-top:8px;font-size:9.5px;color:#5e6675;"><em>AI Disclosure: Used an AI coding assistant to write the Python ETL, dashboard, and PDF scripts and draft docs; the author defined the cleaning rules, reviewed every SQL query, and independently cross-checked all metrics against the raw CSVs.</em></div>
</body>
</html>
"""

GOV_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Myna Bolo — Data Governance &amp; Cleaning Log (Tasks A &amp; B)</title>
<style>
  @page { size: A4; margin: 14mm 15mm; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #1f2430; margin: 0; font-size: 11px; line-height: 1.42; }
  h1 { margin: 0 0 2px; font-size: 18px; color: #9f1239; }
  .meta { font-size: 10px; color: #5e6675; margin-bottom: 10px; padding-bottom: 6px; border-bottom: 1.5px solid #e5e0dc; }
  h2 { margin: 12px 0 5px; font-size: 13px; color: #9f1239; }
  table { width: 100%; border-collapse: collapse; margin: 6px 0 10px; font-size: 10px; }
  th, td { border: 1px solid #e5e0dc; padding: 5px 6px; text-align: left; vertical-align: top; }
  th { background: #881337; color: #fff; font-weight: 600; }
  ul, ol { margin: 4px 0 8px; padding-left: 16px; }
  li { margin-bottom: 3px; }
  code { background: #f3efec; padding: 1px 3px; border-radius: 3px; font-size: 9.5px; }
</style>
</head>
<body>
  <h1>Tasks A &amp; B — Database Governance &amp; Data Cleaning Log</h1>
  <div class="meta">Myna Mahila Foundation · Myna Bolo Digital Platform · Reproducible SQLite Audit</div>

  <h2>Task A: Tables, Primary Keys, Duplicate Prevention &amp; Pre-Join Checks</h2>
  <table>
    <thead><tr><th>Table</th><th>Primary Key</th><th>Foreign Key</th><th>Grain &amp; Purpose</th></tr></thead>
    <tbody>
      <tr><td><code>users</code></td><td><code>user_id</code></td><td>—</td><td>1 row per registered user (120 unique); onboarding date, state, age_group, channel, platform.</td></tr>
      <tr><td><code>events</code></td><td><code>event_id</code></td><td><code>user_id &rarr; users.user_id</code></td><td>1 row per telemetry event (1,379 valid); session_id, event_name, timestamp, platform.</td></tr>
      <tr><td><code>chatbot_interactions</code></td><td><code>interaction_id</code></td><td><code>user_id &rarr; users.user_id</code></td><td>1 row per chatbot dialogue (450 unique); topic, response_status, message_count.</td></tr>
    </tbody>
  </table>
  <ul>
    <li><strong>Duplicate Prevention in Production:</strong> (1) Enforce <code>PRIMARY KEY</code> constraints; (2) Require client-generated <code>idempotency_key</code> / <code>ON CONFLICT DO NOTHING</code> for webhook retries; (3) Add composite <code>UNIQUE(user_id, session_id, event_name, event_timestamp)</code> on events.</li>
    <li><strong>Pre-Join Checks:</strong> (1) <em>Orphan FK Anti-Join</em> (caught <code>E00011 &rarr; U9999</code>); (2) <em>PK Uniqueness &amp; Fan-Out Guard</em> (pre-aggregate <code>events</code> and <code>chatbot_interactions</code> in separate CTEs before joining to <code>users</code>); (3) <em>Null/Format Alignment</em> (caught <code>E00031</code> NULL timestamp).</li>
  </ul>

  <h2>Task B: Row Reconciliation &amp; Audit Cleaning Log (No Silent Deletions)</h2>
  <table>
    <thead><tr><th>Log ID</th><th>Table</th><th>Issue</th><th>Count</th><th>Record(s)</th><th>Action Taken &amp; Rationale</th></tr></thead>
    <tbody>
      <tr><td>CL-01</td><td>users</td><td>Duplicate PK</td><td>1</td><td><code>U0015</code></td><td>Deduplicated (kept first); prevents double-counting user &amp; state totals.</td></tr>
      <tr><td>CL-02</td><td>users</td><td>Missing state</td><td>1</td><td><code>U0008</code></td><td>Retained; imputed <code>'Unknown'</code> (<code>MISSING_STATE_IMPUTED</code>).</td></tr>
      <tr><td>CL-03</td><td>users</td><td>Missing channel</td><td>1</td><td><code>U0020</code></td><td>Retained; imputed <code>'Unknown'</code> (<code>MISSING_CHANNEL_IMPUTED</code>).</td></tr>
      <tr><td>CL-04</td><td>events</td><td>Duplicate PK</td><td>1</td><td><code>E00006</code></td><td>Deduplicated (kept first); prevents inflating U0001 event counts.</td></tr>
      <tr><td>CL-05</td><td>events</td><td>Orphan FK</td><td>1</td><td><code>E00011 (U9999)</code></td><td>Quarantined in <code>quarantine_events</code> (<code>ORPHAN_USER_ID</code>); preserves strict FK integrity.</td></tr>
      <tr><td>CL-06</td><td>events</td><td>Invalid event_name</td><td>1</td><td><code>E00021</code></td><td>Retained &amp; flagged <code>INVALID_EVENT_NAME</code> (<code>unknown_event</code>) for engineering audit.</td></tr>
      <tr><td>CL-07</td><td>events</td><td>Missing timestamp</td><td>1</td><td><code>E00031</code></td><td>Retained with <code>NULL</code> timestamp; excluded from monthly cohort bucketing.</td></tr>
      <tr><td>CL-08</td><td>chatbot</td><td>Duplicate PK</td><td>1</td><td><code>C00041</code></td><td>Deduplicated (kept first); prevents double-counting U0092 interaction.</td></tr>
      <tr><td>CL-09</td><td>chatbot</td><td>Missing topic</td><td>1</td><td><code>C00013</code></td><td>Retained; imputed <code>'Unknown'</code> (<code>MISSING_TOPIC_IMPUTED</code>).</td></tr>
      <tr><td>CL-10</td><td>chatbot</td><td>Negative count (-1)</td><td>1</td><td><code>C00026</code></td><td>Retained interaction; set <code>message_count = NULL</code> so averages stay valid.</td></tr>
    </tbody>
  </table>

  <h2>Recommended Future Data-Quality Rules</h2>
  <ol>
    <li><strong>Schema &amp; Enum Validation:</strong> Enforce <code>CHECK (message_count &gt; 0)</code>, <code>NOT NULL</code> on timestamps/state/topic, and an allowlist enum on <code>event_name</code>.</li>
    <li><strong>FK + Dead-Letter Queue (DLQ):</strong> Enforce <code>FOREIGN KEY (user_id)</code> and route unmatched events (<code>U9999</code>) to a DLQ for backfill.</li>
    <li><strong>Temporal Sanity Guardrail:</strong> Reject/alert on future-dated timestamps (all current data is <code>2026-08</code>–<code>2027-01</code>) and activity before <code>signup_date</code>.</li>
  </ol>
</body>
</html>
"""


def print_pdf(html_path: Path, pdf_path: Path) -> None:
    url = "file:///" + str(html_path.resolve()).replace("\\", "/")
    subprocess.run(
        [
            str(EDGE),
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            "--virtual-time-budget=3000",
            f"--print-to-pdf={pdf_path.resolve()}",
            url,
        ],
        check=True,
    )
    print(f"Exported {pdf_path.name} ({pdf_path.stat().st_size} bytes)")


def main() -> None:
    tmp_dir = ROOT / "deliverables" / "_tmp_html"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    insight_html = tmp_dir / "insight.html"
    gov_html = tmp_dir / "gov.html"
    insight_html.write_text(INSIGHT_HTML, encoding="utf-8")
    gov_html.write_text(GOV_HTML, encoding="utf-8")

    print_pdf(ROOT / "dashboard" / "index.html", DELIV / "Myna_Bolo_Dashboard.pdf")
    print_pdf(insight_html, DELIV / "Myna_Insight_Note.pdf")
    print_pdf(gov_html, DELIV / "Myna_Data_Governance.pdf")

    insight_html.unlink()
    gov_html.unlink()
    tmp_dir.rmdir()


if __name__ == "__main__":
    main()

