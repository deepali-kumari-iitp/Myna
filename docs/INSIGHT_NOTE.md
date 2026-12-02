# Myna Bolo — Insight Note & Learning Agility (Tasks E & F)

## Task E: Executive Insight Note (1-Page Summary)

**Scope:** Cleaned synthetic dataset (`120` unique users, `1,378` valid-taxonomy events [`1,379` FK-valid minus `E00021 unknown_event`], `450` chatbot interactions; `Aug 2026 – Jan 2027`).

### Key Findings
1. **Critical Chatbot Telemetry Gap (`24.2 pp` undercount in event tracking):**  
   While **119 of 120 users (99.17%)** have logged conversations in `chatbot_interactions`, only **90 of 120 users (75.0%)** fired a `chatbot_start` event in `events` (29 users entered the bot without triggering `chatbot_start`). Any funnel relying solely on `chatbot_start` significantly understates chatbot adoption.
2. **Menstrual Health & Nutrition Lead Unresolved Chatbot Volume (`25.6%` overall unresolved):**  
   Across `450` interactions, `335` (**74.4%**) were `Answered`, `60` (**13.3%**) `Escalated`, and `55` (**12.2%**) `Unanswered`. **Menstrual health** is the highest-volume topic (`85` chats) with a **31.8% unresolved rate** (`15` Escalated, `12` Unanswered), followed by **Nutrition** (`28.6%`: `10` Escalated, `8` Unanswered of `63`). *(Directional — per-topic counts are `63–85`.)*
3. **Community & Partner Channels Show Higher Directional Retention Than Referrals:**  
   Of `81` users active in their signup month, `75` (**92.6%**) returned in Month+1. **Referral** (`32` users) had **81.8%** Month+1 retention (`18/22`, accounting for `4` of the `6` drop-offs: `U0038, U0039, U0075, U0089`), compared to **100.0% (`17/17`)** for **Community outreach** and **95.7% (`22/23`)** for **Partner organisation**. *(Directional only: `n = 17–23` active M0 users per channel, a ~4-user difference.)*

### Recommended Actions (Product & Programme)
1. **Product — Fix `chatbot_start` Instrumentation:**  
   Emit a unified `chatbot_start` event server-side whenever a new `interaction_id` is created across Web, Android, and WhatsApp to close the `24.2 pp` tracking gap.
2. **Programme / Content — Audit Unresolved Menstrual Health & Nutrition Queries:**  
   Review the `27` unresolved Menstrual health and `18` unresolved Nutrition interactions to expand vernacular FAQ coverage and tighten counsellor escalation routing.

### Dataset Limitation, Future-Date Sensitivity & Next Data Request
- **Limitation & Sensitivity:** The sample is small (`120` users), lacks post-escalation resolution outcomes, and contains **future-dated records** past `2026-12-02` (`221` events and `72` chats). Filtering to `<= 2026-12-02` reduces Dec MAU (`52 -> 10`) and Jan MAU (`13 -> 0`), though Aug–Oct Month+1 retention (`Sep–Nov`) is unaffected.
- **Next Request:** Counsellor resolution status/timestamps for `Escalated` chats and query language metadata before reallocating outreach budgets.

---

## Task F: Learning Agility

- **What I Explored:** In SQLite, I practiced **pre-aggregating two child tables in separate CTEs before joining to `users`** (for `Q5`) and using **`DENSE_RANK()` window functions** (for `Q6`), which I had mostly seen in theory rather than applied to a multi-table dataset.
- **What I Learned:** When I first thought about joining `users`, `events`, and `chatbot_interactions` directly, I realized a 1:N join across two child tables multiplies rows (`events × chats`) and inflates totals. Splitting them into two CTEs (`user_events` and `user_chats`) and `LEFT JOIN`ing onto `users` fixed that cleanly. Checking the official SQLite window-function and date docs also helped me write the `start of month` `+1 month` logic in `Q7`.
- **What I Would Try Next:** On a larger dataset, I would test rolling 30-day retention windows instead of calendar months to avoid end-of-month boundary effects.

*AI Disclosure: Used an AI coding assistant to write the Python ETL, dashboard, and PDF scripts and draft documentation; the author defined the cleaning rules, reviewed every SQL query, and independently cross-checked all metrics against the raw CSVs.*
