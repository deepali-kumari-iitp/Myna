# Myna Bolo — Insight Note & Learning Agility (Tasks E & F)

## Task E: Executive Insight Note (1-Page Summary)

**Scope:** Cleaned synthetic dataset (`120` unique users, `1,379` valid events, `450` chatbot interactions; `Aug 2026 – Jan 2027`).

### Key Findings
1. **Critical Chatbot Telemetry Gap (`24.2 pp` undercount in event tracking):**  
   While **119 of 120 users (99.17%)** have logged conversations in `chatbot_interactions`, only **90 of 120 users (75.0%)** fired a `chatbot_start` event in `events` (29 users entered the bot without triggering `chatbot_start`). Any funnel relying solely on `chatbot_start` significantly understates true chatbot adoption.
2. **Menstrual Health & Nutrition Drive Unresolved Chatbot Volume (`25.6%` overall unresolved):**  
   Across `450` interactions, `335` (**74.4%**) were `Answered`, `60` (**13.3%**) `Escalated`, and `55` (**12.2%**) `Unanswered`. **Menstrual health** is both the #1 topic by volume (`85` interactions) and has the **highest unresolved rate (`31.8%` = 15 Escalated + 12 Unanswered)**, followed by **Nutrition (`28.6%` = 10 Escalated + 8 Unanswered out of 63)**.
3. **Community & Partner Channels Retain Better Than Referrals:**  
   Among users active in their signup month (`81` users), **75 (92.6%)** returned in Month+1 and only **6** dropped off. However, **Referral** — tied for #1 in signup volume (`32` users) — has the lowest Month+1 retention (**`81.8%`**, `18/22`) and accounts for **4 of the 6** Month+1 drop-offs (`U0038`, `U0039`, `U0075`, `U0089`), compared to **100.0% (`17/17`)** for **Community outreach** and **95.7% (`22/23`)** for **Partner organisation**.

### Recommended Actions (Product & Programme)
1. **Product — Fix `chatbot_start` Instrumentation & Audit Deep-Link Entrypoints:**  
   Emit a unified `chatbot_start` event server-side whenever a new `interaction_id` is created (across Web, Android, and WhatsApp), eliminating the 24.2 percentage-point gap between `events` and `chatbot_interactions`.
2. **Programme / Content — Prioritize Menstrual Health & Nutrition Knowledge Base Expansion:**  
   Audit the `27` unresolved Menstrual health and `18` unresolved Nutrition queries to add vernacular FAQ flows and clearer escalation routing, targeting a reduction in `Unanswered` + `Escalated` rates below `15%`.

### Dataset Limitation & Next Data Request
- **Limitation:** The dataset is small (`120` users), **future-dated (`2026-08` to `2027-01`)**, and lacks **post-escalation resolution outcomes** (whether `Escalated` chats were resolved by a human counsellor) as well as **raw query text/language** (`Hindi`/`Marathi`/`Telugu`).
- **Additional Data Requested:** Human counsellor resolution status/SLA timestamps for `Escalated` interactions, query language tags, and user-level opt-out/notification logs before reallocating programme outreach budgets.

---

## Task F: Learning Agility

- **What I Explored:** I had not previously built a **self-contained SQLite + pure-Python Excel/Dashboard verification pipeline** using **SQLite window functions (`DENSE_RANK()`, `SUM() OVER ()`)** paired with **calendar-month cohort self-joins (`date(signup_date, 'start of month', '+1 month')`)** and a zero-dependency interactive HTML/PDF dashboard.
- **What I Learned & Resources Used:** Using the official **SQLite Date & Time Functions** and **Window Functions** documentation, I learned how joining two 1:N child tables (`events` and `chatbot_interactions`) directly onto `users` causes silent row multiplication (fan-out), and why pre-aggregating each table inside separate CTEs before `LEFT JOIN`ing keeps user-level totals exact. I also practiced explicit **quarantine-table data cleaning** instead of deleting invalid rows.
- **What I Would Try Next:** In a larger production dataset, I would replace calendar-month retention with **rolling 7-day / 30-day cohort retention** (to remove end-of-month boundary bias) and add automated `dbt` / SQL schema tests in CI.

