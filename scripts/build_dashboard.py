"""Generate a self-contained, offline-ready interactive HTML dashboard from myna_bolo.db."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "myna_bolo.db"
OUT_HTML = ROOT / "dashboard" / "index.html"


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    users = [dict(r) for r in conn.execute("SELECT * FROM users ORDER BY user_id").fetchall()]
    events = [dict(r) for r in conn.execute("SELECT * FROM events ORDER BY event_id").fetchall()]
    chats = [dict(r) for r in conn.execute("SELECT * FROM chatbot_interactions ORDER BY interaction_id").fetchall()]
    conn.close()

    payload = json.dumps({"users": users, "events": events, "chats": chats})

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Myna Bolo — Product &amp; Programme Analytics Dashboard</title>
<style>
  :root {{
    --bg: #faf8f6;
    --card: #ffffff;
    --ink: #1f2430;
    --muted: #5e6675;
    --border: #e5e0dc;
    --accent: #9f1239;
    --teal: #0f766e;
    --amber: #b45309;
    --slate: #334155;
    --blue: #1d4ed8;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 24px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--ink);
    line-height: 1.45;
  }}
  .wrap {{ max-width: 1180px; margin: 0 auto; }}
  header {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-end;
    gap: 16px;
    padding-bottom: 16px;
    border-bottom: 2px solid var(--border);
    margin-bottom: 18px;
  }}
  h1 {{ margin: 0; font-size: 22px; color: var(--accent); letter-spacing: -0.01em; }}
  .sub {{ margin: 4px 0 0; font-size: 13px; color: var(--muted); }}
  .filters {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
  }}
  .filter-group {{ display: flex; flex-direction: column; gap: 3px; }}
  .filter-group label {{ font-size: 11px; font-weight: 600; color: var(--muted); text-transform: uppercase; }}
  select {{
    padding: 6px 10px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--card);
    color: var(--ink);
    font-size: 13px;
  }}
  .kpis {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 12px;
    margin-bottom: 18px;
  }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 14px 16px;
  }}
  .kpi .label {{ font-size: 12px; font-weight: 600; color: var(--muted); text-transform: uppercase; }}
  .kpi .val {{ font-size: 26px; font-weight: 700; margin: 4px 0; color: var(--ink); }}
  .kpi .def {{ font-size: 11px; color: var(--muted); }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
  }}
  .card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 16px 18px;
    break-inside: avoid;
  }}
  .card.wide {{ grid-column: 1 / -1; }}
  .card h2 {{ margin: 0 0 4px; font-size: 15px; color: var(--ink); }}
  .card .kpi-note {{ margin: 0 0 12px; font-size: 11.5px; color: var(--muted); }}
  .bar-row {{
    display: grid;
    grid-template-columns: 145px 1fr 112px;
    align-items: center;
    gap: 10px;
    margin: 6px 0;
    font-size: 12.5px;
  }}
  .bar-label {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-weight: 500; }}
  .bar-track {{
    height: 18px;
    background: #f1edea;
    border-radius: 4px;
    overflow: hidden;
    display: flex;
  }}
  .bar-fill {{ height: 100%; }}
  .bar-num {{ text-align: right; font-variant-numeric: tabular-nums; color: var(--slate); font-weight: 600; }}
  .legend {{ display: flex; flex-wrap: wrap; gap: 14px; font-size: 11.5px; color: var(--muted); margin-bottom: 10px; }}
  .dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 5px; vertical-align: middle; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
  th, td {{ padding: 7px 8px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ font-size: 11px; text-transform: uppercase; color: var(--muted); font-weight: 600; }}
  td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  footer {{
    margin-top: 18px;
    padding-top: 10px;
    border-top: 1px solid var(--border);
    font-size: 11.5px;
    color: var(--muted);
  }}
  @media (max-width: 860px) {{ .grid {{ grid-template-columns: 1fr; }} }}
  @media print {{
    body {{ padding: 4px; background: #fff; }}
    header {{ padding-bottom: 10px; margin-bottom: 12px; }}
    .kpis {{ gap: 8px; margin-bottom: 12px; }}
    .kpi {{ padding: 10px 12px; }}
    .grid {{ gap: 10px; }}
    .card {{ padding: 12px 14px; }}
    footer {{ margin-top: 10px; padding-top: 8px; }}
    .filters select {{ border: none; padding: 0; font-weight: 600; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Myna Bolo — Product &amp; Programme Analytics</h1>
      <p class="sub">Cleaned Dataset Scope: Aug 2026 – Jan 2027 · 120 Users · 1,379 Events · 450 Chatbot Interactions (1 orphan &amp; 3 duplicates excluded)</p>
    </div>
    <div class="filters">
      <div class="filter-group">
        <label for="fPlatform">Platform</label>
        <select id="fPlatform"><option value="ALL">All Platforms</option></select>
      </div>
      <div class="filter-group">
        <label for="fState">State</label>
        <select id="fState"><option value="ALL">All States</option></select>
      </div>
      <div class="filter-group">
        <label for="fMonth">Signup Month</label>
        <select id="fMonth"><option value="ALL">All Months</option></select>
      </div>
    </div>
  </header>

  <section class="kpis" id="kpiRow"></section>

  <section class="grid">
    <div class="card">
      <h2>1. Registered Users Over Time &amp; by State</h2>
      <p class="kpi-note">KPI: Distinct cleaned user_ids by signup_date month (Aug–Oct 2026) and by state.</p>
      <div id="chartSignups"></div>
    </div>

    <div class="card">
      <h2>2. Users &amp; Month+1 Retention by Acquisition Channel</h2>
      <p class="kpi-note">KPI: Retained M+1 / Active M0 (users with &ge;1 event in signup month AND following calendar month).</p>
      <div id="chartChannel"></div>
    </div>

    <div class="card">
      <h2>3. Event Mix by Platform (Cleaned Events)</h2>
      <p class="kpi-note">KPI: Total valid events grouped by event_name &amp; platform (excludes orphan U9999).</p>
      <div class="legend">
        <span><i class="dot" style="background:var(--accent)"></i>Web</span>
        <span><i class="dot" style="background:var(--teal)"></i>Android</span>
        <span><i class="dot" style="background:var(--amber)"></i>WhatsApp</span>
      </div>
      <div id="chartEvents"></div>
    </div>

    <div class="card">
      <h2>4. Chatbot Interactions by Topic &amp; Response Status</h2>
      <p class="kpi-note">KPI: Share of Answered vs Escalated vs Unanswered per topic (Aug 2026–Jan 2027).</p>
      <div class="legend">
        <span><i class="dot" style="background:var(--teal)"></i>Answered</span>
        <span><i class="dot" style="background:var(--amber)"></i>Escalated</span>
        <span><i class="dot" style="background:var(--accent)"></i>Unanswered</span>
      </div>
      <div id="chartTopics"></div>
    </div>

    <div class="card wide">
      <h2>5. User Journey Funnel &amp; Telemetry Gap</h2>
      <p class="kpi-note">Denominator: Filtered Registered Users. Highlights the gap between chatbot_start event instrumentation and actual chatbot_interactions logs.</p>
      <div id="chartFunnel"></div>
    </div>
  </section>

  <footer>
    Data Source: <code>myna_bolo.db</code> (SQLite). Quality guardrails applied: exact PK deduplication (U0015, E00006, C00041), orphan FK quarantine (E00011/U9999), null imputation for U0008 state &amp; U0020 channel &amp; C00013 topic, negative message_count nullified (C00026), and missing timestamp (E00031) excluded from monthly bucketing.
  </footer>
</div>

<script>
const DATA = {payload};

const fPlatform = document.getElementById('fPlatform');
const fState = document.getElementById('fState');
const fMonth = document.getElementById('fMonth');

const uniq = (arr) => [...new Set(arr)].sort();
uniq(DATA.users.map(u => u.platform)).forEach(v => fPlatform.add(new Option(v, v)));
uniq(DATA.users.map(u => u.state)).forEach(v => fState.add(new Option(v, v)));
uniq(DATA.users.map(u => u.signup_date.slice(0, 7))).forEach(v => fMonth.add(new Option(v, v)));

function nextMonth(ym) {{
  const [y, m] = ym.split('-').map(Number);
  return m === 12 ? `${{y + 1}}-01` : `${{y}}-${{String(m + 1).padStart(2, '0')}}`;
}}

function render() {{
  const pVal = fPlatform.value;
  const sVal = fState.value;
  const mVal = fMonth.value;

  const users = DATA.users.filter(u =>
    (pVal === 'ALL' || u.platform === pVal) &&
    (sVal === 'ALL' || u.state === sVal) &&
    (mVal === 'ALL' || u.signup_date.slice(0, 7) === mVal)
  );
  const userSet = new Set(users.map(u => u.user_id));
  const events = DATA.events.filter(e => userSet.has(e.user_id));
  const chats = DATA.chats.filter(c => userSet.has(c.user_id));

  // KPIs
  const nUsers = users.length || 1;
  const chatStartUsers = new Set(events.filter(e => e.event_name === 'chatbot_start').map(e => e.user_id)).size;
  const chatLogUsers = new Set(chats.map(c => c.user_id)).size;
  const answered = chats.filter(c => c.response_status === 'Answered').length;
  const unresolved = chats.length - answered;
  const ansRate = chats.length ? ((answered / chats.length) * 100).toFixed(1) : '0.0';

  // M+1 retention
  const userMonths = new Map();
  events.forEach(e => {{
    if (!e.event_timestamp) return;
    if (!userMonths.has(e.user_id)) userMonths.set(e.user_id, new Set());
    userMonths.get(e.user_id).add(e.event_timestamp.slice(0, 7));
  }});
  let m0Active = 0, m1Retained = 0;
  users.forEach(u => {{
    const m0 = u.signup_date.slice(0, 7);
    const m1 = nextMonth(m0);
    const ms = userMonths.get(u.user_id);
    if (ms && ms.has(m0)) {{
      m0Active++;
      if (ms.has(m1)) m1Retained++;
    }}
  }});
  const retRate = m0Active ? ((m1Retained / m0Active) * 100).toFixed(1) : '0.0';

  document.getElementById('kpiRow').innerHTML = `
    <div class="kpi"><div class="label">Registered Users</div><div class="val">${{users.length}}</div><div class="def">Distinct user_ids in selected slice</div></div>
    <div class="kpi"><div class="label">Valid Events</div><div class="val">${{events.length}}</div><div class="def">${{(events.length / nUsers).toFixed(1)}} events / user (Aug 26–Jan 27)</div></div>
    <div class="kpi"><div class="label">Chatbot Reach (Logs)</div><div class="val">${{((chatLogUsers / nUsers) * 100).toFixed(1)}}%</div><div class="def">${{chatLogUsers}}/${{users.length}} in logs vs ${{chatStartUsers}}/${{users.length}} (${{((chatStartUsers / nUsers) * 100).toFixed(1)}}%) via chatbot_start</div></div>
    <div class="kpi"><div class="label">Chatbot Answer Rate</div><div class="val">${{ansRate}}%</div><div class="def">${{answered}}/${{chats.length}} answered (${{unresolved}} escalated/unanswered)</div></div>
    <div class="kpi"><div class="label">Month+1 Retention</div><div class="val">${{retRate}}%</div><div class="def">${{m1Retained}}/${{m0Active}} M0-active users active in M+1</div></div>
  `;

  // 1. Signups by month + State breakdown
  const mCounts = {{}};
  const stCounts = {{}};
  users.forEach(u => {{
    const ym = u.signup_date.slice(0, 7);
    mCounts[ym] = (mCounts[ym] || 0) + 1;
    stCounts[u.state] = (stCounts[u.state] || 0) + 1;
  }});
  const mKeys = Object.keys(mCounts).sort();
  const maxM = Math.max(1, ...Object.values(mCounts));
  const stRows = Object.entries(stCounts).sort((a, b) => b[1] - a[1]);
  const maxSt = Math.max(1, ...stRows.map(r => r[1]));
  document.getElementById('chartSignups').innerHTML =
    mKeys.map(k => `
      <div class="bar-row">
        <div class="bar-label">${{k}}</div>
        <div class="bar-track"><div class="bar-fill" style="width:${{(mCounts[k]/maxM)*100}}%;background:var(--blue)"></div></div>
        <div class="bar-num">${{mCounts[k]}} users</div>
      </div>
    `).join('') +
    `<div style="margin:10px 0 4px;font-size:11px;font-weight:600;color:var(--muted);text-transform:uppercase;">By State</div>` +
    stRows.map(([st, cnt]) => `
      <div class="bar-row">
        <div class="bar-label">${{st}}</div>
        <div class="bar-track"><div class="bar-fill" style="width:${{(cnt/maxSt)*100}}%;background:var(--teal)"></div></div>
        <div class="bar-num">${{cnt}} (${{((cnt/nUsers)*100).toFixed(1)}}%)</div>
      </div>
    `).join('');

  // 2. Channel retention table
  const chMap = {{}};
  users.forEach(u => {{
    const ch = u.acquisition_channel;
    if (!chMap[ch]) chMap[ch] = {{ reg: 0, m0: 0, m1: 0 }};
    chMap[ch].reg++;
    const m0 = u.signup_date.slice(0, 7);
    const ms = userMonths.get(u.user_id);
    if (ms && ms.has(m0)) {{
      chMap[ch].m0++;
      if (ms.has(nextMonth(m0))) chMap[ch].m1++;
    }}
  }});
  const chRows = Object.entries(chMap).sort((a, b) => b[1].reg - a[1].reg);
  document.getElementById('chartChannel').innerHTML = `
    <table>
      <thead><tr><th>Channel</th><th class="num">Users</th><th class="num">Active M0</th><th class="num">Retained M+1</th><th class="num">M+1 %</th></tr></thead>
      <tbody>
        ${{chRows.map(([ch, d]) => `<tr>
          <td>${{ch}}</td>
          <td class="num">${{d.reg}}</td>
          <td class="num">${{d.m0}}</td>
          <td class="num">${{d.m1}}</td>
          <td class="num"><strong>${{d.m0 ? ((d.m1 / d.m0) * 100).toFixed(1) : '0.0'}}%</strong></td>
        </tr>`).join('')}}
      </tbody>
    </table>
  `;

  // 3. Event mix by platform
  const evMap = {{}};
  events.forEach(e => {{
    if (!evMap[e.event_name]) evMap[e.event_name] = {{ Web: 0, Android: 0, WhatsApp: 0, total: 0 }};
    evMap[e.event_name][e.platform] = (evMap[e.event_name][e.platform] || 0) + 1;
    evMap[e.event_name].total++;
  }});
  const evRows = Object.entries(evMap).sort((a, b) => b[1].total - a[1].total);
  const maxEv = Math.max(1, ...evRows.map(r => r[1].total));
  document.getElementById('chartEvents').innerHTML = evRows.map(([name, d]) => `
    <div class="bar-row">
      <div class="bar-label" title="${{name}}">${{name}}</div>
      <div class="bar-track">
        <div class="bar-fill" style="width:${{(d.Web/maxEv)*100}}%;background:var(--accent)" title="Web: ${{d.Web}}"></div>
        <div class="bar-fill" style="width:${{(d.Android/maxEv)*100}}%;background:var(--teal)" title="Android: ${{d.Android}}"></div>
        <div class="bar-fill" style="width:${{(d.WhatsApp/maxEv)*100}}%;background:var(--amber)" title="WhatsApp: ${{d.WhatsApp}}"></div>
      </div>
      <div class="bar-num">${{d.total}}</div>
    </div>
  `).join('');

  // 4. Topics x Status
  const tMap = {{}};
  chats.forEach(c => {{
    if (!tMap[c.topic]) tMap[c.topic] = {{ Answered: 0, Escalated: 0, Unanswered: 0, total: 0 }};
    tMap[c.topic][c.response_status]++;
    tMap[c.topic].total++;
  }});
  const tRows = Object.entries(tMap).sort((a, b) => b[1].total - a[1].total);
  const maxT = Math.max(1, ...tRows.map(r => r[1].total));
  document.getElementById('chartTopics').innerHTML = tRows.map(([t, d]) => {{
    const unres = (((d.Escalated + d.Unanswered) / d.total) * 100).toFixed(0);
    return `
    <div class="bar-row">
      <div class="bar-label" title="${{t}}">${{t}}</div>
      <div class="bar-track">
        <div class="bar-fill" style="width:${{(d.Answered/maxT)*100}}%;background:var(--teal)" title="Answered: ${{d.Answered}}"></div>
        <div class="bar-fill" style="width:${{(d.Escalated/maxT)*100}}%;background:var(--amber)" title="Escalated: ${{d.Escalated}}"></div>
        <div class="bar-fill" style="width:${{(d.Unanswered/maxT)*100}}%;background:var(--accent)" title="Unanswered: ${{d.Unanswered}}"></div>
      </div>
      <div class="bar-num">${{d.total}} (${{unres}}% unres)</div>
    </div>`;
  }}).join('');

  // 5. Funnel
  const anyEvUsers = new Set(events.map(e => e.user_id)).size;
  const ansUsers = new Set(chats.filter(c => c.response_status === 'Answered').map(c => c.user_id)).size;
  const retUsers = new Set(events.filter(e => e.event_name === 'return_visit').map(e => e.user_id)).size;
  const stages = [
    ['1. Registered Users', users.length, 'var(--slate)'],
    ['2. Any Platform Event', anyEvUsers, 'var(--blue)'],
    ['3a. Chatbot Logged (interactions)', chatLogUsers, 'var(--teal)'],
    ['3b. Chatbot Start Event (telemetry)', chatStartUsers, 'var(--amber)'],
    ['4. Received Answered Response', ansUsers, 'var(--teal)'],
    ['5. Recorded Return Visit Event', retUsers, 'var(--accent)'],
  ];
  document.getElementById('chartFunnel').innerHTML = stages.map(([lbl, cnt, col]) => `
    <div class="bar-row" style="grid-template-columns: 240px 1fr 110px;">
      <div class="bar-label">${{lbl}}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${{(cnt/nUsers)*100}}%;background:${{col}}"></div></div>
      <div class="bar-num">${{cnt}} (${{((cnt/nUsers)*100).toFixed(1)}}%)</div>
    </div>
  `).join('');
}}

[fPlatform, fState, fMonth].forEach(el => el.addEventListener('change', render));
render();
</script>
</body>
</html>
"""
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({len(html)} bytes)")


if __name__ == "__main__":
    main()
