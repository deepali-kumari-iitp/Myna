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
    events = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM events WHERE quality_flag NOT LIKE '%INVALID_EVENT_NAME%' ORDER BY event_id"
        ).fetchall()
    ]
    chats = [dict(r) for r in conn.execute("SELECT * FROM chatbot_interactions ORDER BY interaction_id").fetchall()]
    conn.close()

    payload = json.dumps({"users": users, "events": events, "chats": chats})

    html = f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Myna Bolo — Product &amp; Programme Analytics Dashboard</title>
<style>
  :root {{
    --bg: #f6f4f1;
    --bg-grad: radial-gradient(circle at 12% 0%, rgba(159, 18, 57, 0.06), transparent 42%), radial-gradient(circle at 88% 8%, rgba(15, 118, 110, 0.06), transparent 38%);
    --card: #ffffff;
    --ink: #181c25;
    --muted: #475569;
    --border: #e4ded8;
    --track: #efeae5;
    --accent: #9f1239;
    --teal: #0f766e;
    --amber: #b45309;
    --slate: #334155;
    --blue: #1d4ed8;
    --shadow: 0 1px 2px rgba(15, 23, 42, 0.04), 0 8px 24px -10px rgba(15, 23, 42, 0.08);
    --shadow-hover: 0 4px 12px rgba(15, 23, 42, 0.08), 0 16px 32px -12px rgba(159, 18, 57, 0.14);
  }}
  [data-theme="dark"] {{
    --bg: #0f172a;
    --bg-grad: radial-gradient(circle at 15% 0%, rgba(244, 63, 94, 0.12), transparent 45%), radial-gradient(circle at 85% 10%, rgba(20, 184, 166, 0.10), transparent 40%);
    --card: #1e293b;
    --ink: #f8fafc;
    --muted: #cbd5e1;
    --border: #334155;
    --track: #0f172a;
    --accent: #fb7185;
    --teal: #2dd4bf;
    --amber: #fbbf24;
    --slate: #e2e8f0;
    --blue: #60a5fa;
    --shadow: 0 2px 6px rgba(0, 0, 0, 0.35), 0 12px 28px -10px rgba(0, 0, 0, 0.55);
    --shadow-hover: 0 8px 20px rgba(0, 0, 0, 0.45), 0 18px 36px -12px rgba(251, 113, 133, 0.22);
  }}
  * {{ box-sizing: border-box; }}
  html, body {{ max-width: 100%; overflow-x: hidden; }}
  body {{
    margin: 0;
    padding: 20px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background-color: var(--bg);
    background-image: var(--bg-grad);
    color: var(--ink);
    line-height: 1.45;
    transition: background-color 0.2s ease, color 0.2s ease;
  }}
  .wrap {{ max-width: 1180px; margin: 0 auto; width: 100%; }}
  header {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-end;
    gap: 14px;
    padding-bottom: 14px;
    border-bottom: 2px solid var(--border);
    margin-bottom: 16px;
  }}
  h1 {{ margin: 0; font-size: 22px; color: var(--accent); letter-spacing: -0.015em; }}
  .sub {{ margin: 4px 0 0; font-size: 12.5px; color: var(--muted); }}
  .badge-warn {{
    display: inline-block;
    margin-top: 6px;
    padding: 3px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    background: rgba(180, 83, 9, 0.12);
    color: var(--amber);
    border: 1px solid rgba(180, 83, 9, 0.25);
  }}
  .filters {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: flex-end;
  }}
  .filter-group {{ display: flex; flex-direction: column; gap: 3px; }}
  .filter-group label {{ font-size: 10.5px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }}
  select, button.theme-btn {{
    padding: 6px 10px;
    border: 1px solid var(--border);
    border-radius: 7px;
    background: var(--card);
    color: var(--ink);
    font-size: 12.5px;
    font-weight: 500;
    cursor: pointer;
    box-shadow: 0 1px 2px rgba(0,0,0,0.04);
  }}
  button.theme-btn {{ font-weight: 600; }}
  .kpis {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
    gap: 12px;
    margin-bottom: 16px;
  }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 13px 15px;
    box-shadow: var(--shadow), inset 0 1px 0 rgba(255,255,255,0.6);
    transform-style: preserve-3d;
    transition: transform 0.16s ease, box-shadow 0.16s ease;
    position: relative;
  }}
  .kpi:hover {{ box-shadow: var(--shadow-hover); }}
  .kpi .val {{ transform: translateZ(14px); }}
  .kpi .label {{ font-size: 11px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }}
  .kpi .val {{ font-size: 25px; font-weight: 700; margin: 4px 0; color: var(--ink); font-variant-numeric: tabular-nums; }}
  .kpi .def {{ font-size: 11px; color: var(--muted); }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
  }}
  .card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 15px 17px;
    box-shadow: var(--shadow);
    break-inside: avoid;
    transition: transform 0.18s ease, box-shadow 0.18s ease;
    min-width: 0;
  }}
  .card:hover {{ transform: translateY(-2px); box-shadow: var(--shadow-hover); }}
  .card.wide {{ grid-column: 1 / -1; }}
  .card h2 {{ margin: 0 0 3px; font-size: 14.5px; color: var(--ink); }}
  .card .kpi-note {{ margin: 0 0 10px; font-size: 11.5px; color: var(--muted); }}
  .subhead {{ margin: 10px 0 4px; font-size: 10.5px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
  .bar-row {{
    display: grid;
    grid-template-columns: 140px minmax(0, 1fr) 108px;
    align-items: center;
    gap: 8px;
    margin: 5px 0;
    font-size: 12px;
  }}
  .funnel-row {{ grid-template-columns: 220px minmax(0, 1fr) 105px; }}
  .bar-label {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-weight: 500; }}
  .bar-track {{
    height: 16px;
    background: var(--track);
    border-radius: 5px;
    overflow: hidden;
    display: flex;
    box-shadow: inset 0 2px 4px rgba(15, 23, 42, 0.10);
  }}
  .bar-fill {{
    height: 100%;
    transition: width 0.25s ease;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.35), inset 0 -2px 0 rgba(0, 0, 0, 0.15);
  }}
  .bar-num {{ text-align: right; font-variant-numeric: tabular-nums; color: var(--slate); font-weight: 600; white-space: nowrap; }}
  .legend {{ display: flex; flex-wrap: wrap; gap: 12px; font-size: 11.5px; color: var(--muted); margin-bottom: 8px; }}
  .dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 5px; vertical-align: middle; }}
  .table-wrap {{ width: 100%; overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  th, td {{ padding: 6px 7px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ font-size: 10.5px; text-transform: uppercase; color: var(--muted); font-weight: 700; }}
  td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  footer {{
    margin-top: 14px;
    padding-top: 10px;
    border-top: 1px solid var(--border);
    font-size: 11.5px;
    color: var(--ink);
    opacity: 0.88;
  }}
  @media (max-width: 860px) {{
    .grid {{ grid-template-columns: 1fr; }}
  }}
  @media (max-width: 600px) {{
    body {{ padding: 12px; }}
    .bar-row {{ grid-template-columns: 105px minmax(0, 1fr) 84px; font-size: 11px; gap: 6px; }}
    .funnel-row {{ grid-template-columns: 130px minmax(0, 1fr) 82px; }}
  }}
  @media print {{
    body {{ padding: 4px; background: #fff !important; color: #181c25 !important; }}
    .kpi, .card {{ box-shadow: none !important; transform: none !important; }}
    header {{ padding-bottom: 8px; margin-bottom: 10px; }}
    .kpis {{ gap: 8px; margin-bottom: 10px; }}
    .kpi {{ padding: 9px 11px; }}
    .grid {{ gap: 10px; }}
    .card {{ padding: 11px 13px; }}
    button.theme-btn {{ display: none; }}
    .filters select {{ border: none; padding: 0; font-weight: 600; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Myna Bolo — Product &amp; Programme Analytics</h1>
      <p class="sub" id="scopeLine"></p>
      <span class="badge-warn" id="timelineBadge"></span>
    </div>
    <div class="filters">
      <div class="filter-group">
        <label for="fCutoff">Timeline Scope</label>
        <select id="fCutoff">
          <option value="ALL">Full Synthetic (Aug 26–Jan 27)</option>
          <option value="DEC02">As-of Dec 2, 2026 (No Future)</option>
        </select>
      </div>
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
      <button class="theme-btn" id="themeBtn" type="button">Dark Mode</button>
    </div>
  </header>

  <section class="kpis" id="kpiRow"></section>

  <section class="grid">
    <div class="card">
      <h2>1. Signups, MAU Trend &amp; State Mix</h2>
      <p class="kpi-note">KPI: Distinct user_ids by signup month, calendar-month MAU (valid-taxonomy events), and state.</p>
      <div id="chartSignups"></div>
    </div>

    <div class="card">
      <h2>2. Users &amp; Month+1 Retention by Channel</h2>
      <p class="kpi-note">KPI: Retained M+1 / Active M0 (directional; n=17–23 M0-active users per channel).</p>
      <div class="table-wrap" id="chartChannel"></div>
    </div>

    <div class="card">
      <h2>3. Event Mix by Platform (Valid-Taxonomy)</h2>
      <p class="kpi-note">KPI: Valid-taxonomy events by event_name &amp; platform (excludes orphan U9999 &amp; E00021 unknown_event).</p>
      <div class="legend">
        <span><i class="dot" style="background:var(--accent)"></i>Web</span>
        <span><i class="dot" style="background:var(--teal)"></i>Android</span>
        <span><i class="dot" style="background:var(--amber)"></i>WhatsApp</span>
      </div>
      <div id="chartEvents"></div>
    </div>

    <div class="card">
      <h2>4. Chatbot Interactions by Topic &amp; Status</h2>
      <p class="kpi-note">KPI: Answered vs Escalated vs Unanswered share per topic.</p>
      <div class="legend">
        <span><i class="dot" style="background:var(--teal)"></i>Answered</span>
        <span><i class="dot" style="background:var(--amber)"></i>Escalated</span>
        <span><i class="dot" style="background:var(--accent)"></i>Unanswered</span>
      </div>
      <div id="chartTopics"></div>
    </div>

    <div class="card wide">
      <h2>5. User Journey Funnel &amp; Telemetry Gap</h2>
      <p class="kpi-note">Denominator: Filtered Registered Users. Highlights the gap between chatbot_start event telemetry and chatbot_interactions logs.</p>
      <div id="chartFunnel"></div>
    </div>
  </section>

  <footer>
    Data Source: <code>myna_bolo.db</code> (SQLite). Valid-taxonomy scope excludes 3 exact PK duplicates (<code>U0015, E00006, C00041</code>), 1 orphan FK (<code>E00011/U9999</code>), and 1 invalid event name (<code>E00021 unknown_event</code>). Null dimensions (<code>U0008, U0020, C00013</code>) are labeled <code>Unknown</code>; <code>C00026</code> (-1) is nullified; <code>E00031</code> (NULL timestamp) is excluded from monthly bucketing.
  </footer>
</div>

<script>
const DATA = {payload};
const CUTOFF = '2026-12-02 23:59:59';

const fCutoff = document.getElementById('fCutoff');
const fPlatform = document.getElementById('fPlatform');
const fState = document.getElementById('fState');
const fMonth = document.getElementById('fMonth');
const themeBtn = document.getElementById('themeBtn');

themeBtn.addEventListener('click', () => {{
  const cur = document.documentElement.getAttribute('data-theme');
  const nxt = cur === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', nxt);
  themeBtn.textContent = nxt === 'dark' ? 'Light Mode' : 'Dark Mode';
}});

const uniq = (arr) => [...new Set(arr)].sort();
uniq(DATA.users.map(u => u.platform)).forEach(v => fPlatform.add(new Option(v, v)));
uniq(DATA.users.map(u => u.state)).forEach(v => fState.add(new Option(v, v)));
uniq(DATA.users.map(u => u.signup_date.slice(0, 7))).forEach(v => fMonth.add(new Option(v, v)));

function nextMonth(ym) {{
  const [y, m] = ym.split('-').map(Number);
  return m === 12 ? `${{y + 1}}-01` : `${{y}}-${{String(m + 1).padStart(2, '0')}}`;
}}

function render() {{
  const cVal = fCutoff.value;
  const pVal = fPlatform.value;
  const sVal = fState.value;
  const mVal = fMonth.value;

  const users = DATA.users.filter(u =>
    (pVal === 'ALL' || u.platform === pVal) &&
    (sVal === 'ALL' || u.state === sVal) &&
    (mVal === 'ALL' || u.signup_date.slice(0, 7) === mVal)
  );
  const userSet = new Set(users.map(u => u.user_id));
  const events = DATA.events.filter(e =>
    userSet.has(e.user_id) &&
    (cVal === 'ALL' || !e.event_timestamp || e.event_timestamp <= CUTOFF)
  );
  const chats = DATA.chats.filter(c =>
    userSet.has(c.user_id) &&
    (cVal === 'ALL' || c.interaction_timestamp <= CUTOFF)
  );

  document.getElementById('scopeLine').textContent = cVal === 'ALL'
    ? `Full Synthetic Timeline (Aug 2026–Jan 2027) · ${{users.length}} Users · ${{events.length.toLocaleString()}} Valid-Taxonomy Events · ${{chats.length}} Chatbot Interactions`
    : `As-of Dec 2, 2026 (Future-Dated Records Excluded) · ${{users.length}} Users · ${{events.length.toLocaleString()}} Valid-Taxonomy Events · ${{chats.length}} Chatbot Interactions`;

  document.getElementById('timelineBadge').textContent = cVal === 'ALL'
    ? 'Note: Dataset includes synthetic future timestamps past 2026-12-02 (221 events, 72 chats). Use Timeline Scope filter to isolate as-of Dec 2.'
    : 'Filtered to <= 2026-12-02: Dec 2026 is partial (2 days) and Jan 2027 is excluded.';

  const nUsers = users.length || 1;
  const chatStartUsers = new Set(events.filter(e => e.event_name === 'chatbot_start').map(e => e.user_id)).size;
  const chatLogUsers = new Set(chats.map(c => c.user_id)).size;
  const answered = chats.filter(c => c.response_status === 'Answered').length;
  const unresolved = chats.length - answered;
  const ansRate = chats.length ? ((answered / chats.length) * 100).toFixed(1) : '0.0';

  const userMonths = new Map();
  const mauMap = {{}};
  events.forEach(e => {{
    if (!e.event_timestamp) return;
    const ym = e.event_timestamp.slice(0, 7);
    if (!userMonths.has(e.user_id)) userMonths.set(e.user_id, new Set());
    userMonths.get(e.user_id).add(ym);
    if (!mauMap[ym]) mauMap[ym] = new Set();
    mauMap[ym].add(e.user_id);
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
    <div class="kpi"><div class="label">Registered Users</div><div class="val">${{users.length}}</div><div class="def">Unique user_ids in selected slice</div></div>
    <div class="kpi"><div class="label">Valid-Taxonomy Events</div><div class="val">${{events.length.toLocaleString()}}</div><div class="def">${{(events.length / nUsers).toFixed(1)}} / user (excl. orphan &amp; unknown_event)</div></div>
    <div class="kpi"><div class="label">Chatbot Reach (Logs)</div><div class="val">${{((chatLogUsers / nUsers) * 100).toFixed(1)}}%</div><div class="def">${{chatLogUsers}}/${{users.length}} in logs vs ${{chatStartUsers}}/${{users.length}} (${{((chatStartUsers / nUsers) * 100).toFixed(1)}}%) via chatbot_start</div></div>
    <div class="kpi"><div class="label">Chatbot Answer Rate</div><div class="val">${{ansRate}}%</div><div class="def">${{answered}}/${{chats.length}} answered (${{unresolved}} unresolved)</div></div>
    <div class="kpi"><div class="label">Month+1 Retention</div><div class="val">${{retRate}}%</div><div class="def">${{m1Retained}}/${{m0Active}} M0-active users active in M+1</div></div>
  `;

  // 1. Signups + MAU + State
  const mCounts = {{}};
  const stCounts = {{}};
  users.forEach(u => {{
    const ym = u.signup_date.slice(0, 7);
    mCounts[ym] = (mCounts[ym] || 0) + 1;
    stCounts[u.state] = (stCounts[u.state] || 0) + 1;
  }});
  const mKeys = Object.keys(mCounts).sort();
  const maxM = Math.max(1, ...Object.values(mCounts));
  const mauKeys = Object.keys(mauMap).sort();
  const maxMau = Math.max(1, ...mauKeys.map(k => mauMap[k].size));
  const stRows = Object.entries(stCounts).sort((a, b) => b[1] - a[1]);
  const maxSt = Math.max(1, ...stRows.map(r => r[1]));

  document.getElementById('chartSignups').innerHTML =
    `<div class="subhead" style="margin-top:0">Signups by Month</div>` +
    mKeys.map(k => `
      <div class="bar-row">
        <div class="bar-label">${{k}}</div>
        <div class="bar-track"><div class="bar-fill" style="width:${{(mCounts[k]/maxM)*100}}%;background:var(--blue)"></div></div>
        <div class="bar-num">${{mCounts[k]}} users</div>
      </div>
    `).join('') +
    `<div class="subhead">Monthly Active Users (MAU)</div>` +
    mauKeys.map(k => `
      <div class="bar-row">
        <div class="bar-label">${{k}}</div>
        <div class="bar-track"><div class="bar-fill" style="width:${{(mauMap[k].size/maxMau)*100}}%;background:var(--accent)"></div></div>
        <div class="bar-num">${{mauMap[k].size}} MAU</div>
      </div>
    `).join('') +
    `<div class="subhead">Users by State</div>` +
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
    ['2. Any Valid Platform Event', anyEvUsers, 'var(--blue)'],
    ['3a. Chatbot Logged (interactions)', chatLogUsers, 'var(--teal)'],
    ['3b. Chatbot Start Event (telemetry)', chatStartUsers, 'var(--amber)'],
    ['4. Received Answered Response', ansUsers, 'var(--teal)'],
    ['5. Recorded Return Visit Event', retUsers, 'var(--accent)'],
  ];
  document.getElementById('chartFunnel').innerHTML = stages.map(([lbl, cnt, col]) => `
    <div class="bar-row funnel-row">
      <div class="bar-label">${{lbl}}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${{(cnt/nUsers)*100}}%;background:${{col}}"></div></div>
      <div class="bar-num">${{cnt}} (${{((cnt/nUsers)*100).toFixed(1)}}%)</div>
    </div>
  `).join('');
}}

[fCutoff, fPlatform, fState, fMonth].forEach(el => el.addEventListener('change', render));
render();

// Subtle 3D perspective tilt on KPI cards (desktop pointer)
document.getElementById('kpiRow').addEventListener('mousemove', (ev) => {{
  const card = ev.target.closest('.kpi');
  if (!card) return;
  const r = card.getBoundingClientRect();
  const rx = ((ev.clientY - r.top) / r.height - 0.5) * -8;
  const ry = ((ev.clientX - r.left) / r.width - 0.5) * 8;
  card.style.transform = `perspective(700px) rotateX(${{rx.toFixed(2)}}deg) rotateY(${{ry.toFixed(2)}}deg) translateY(-2px)`;
}});
document.getElementById('kpiRow').addEventListener('mouseleave', () => {{
  document.querySelectorAll('.kpi').forEach(c => c.style.transform = '');
}}, true);
</script>
</body>
</html>
"""
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({len(html)} bytes)")


if __name__ == "__main__":
    main()
