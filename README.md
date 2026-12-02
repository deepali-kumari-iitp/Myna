<div align="center">

# Myna Bolo — Product & Programme Analytics Case Study

**End-to-end data governance, reproducible SQLite pipeline, interactive KPI dashboard, and executive insights for the Myna Mahila Foundation digital health platform.**

<p>
  <img src="https://img.shields.io/badge/SQLite-3.x%20Strict%20FKs-0f766e?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite 3" />
  <img src="https://img.shields.io/badge/Python-3.11%20Stdlib%20ETL-1d4ed8?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11" />
  <img src="https://img.shields.io/badge/Excel-7--Tab%20Audit%20Workbook-166534?style=for-the-badge&logo=microsoftexcel&logoColor=white" alt="Excel Workbook" />
  <img src="https://img.shields.io/badge/Audit%20Suite-All%20Checks%20Passed-9f1239?style=for-the-badge" alt="All Audit Checks Passed" />
</p>

<p>
  <a href="#executive-findings">Findings</a> ·
  <a href="#architecture--pipeline">Architecture</a> ·
  <a href="#data-model-erd">Data Model</a> ·
  <a href="#data-cleaning--reconciliation">Cleaning Log</a> ·
  <a href="#sql-assessment-highlights">SQL Highlights</a> ·
  <a href="#reproduce-locally">Reproduce</a>
</p>

</div>

---

## Live Dashboard Preview

<div align="center">
  <img src="docs/media/dashboard-overview.png" alt="Myna Bolo Product and Programme Analytics Dashboard" width="100%" />
</div>

- Interactive HTML Dashboard (offline-ready, Platform / State / Signup Month filters): [`dashboard/index.html`](dashboard/index.html)
- Printable Dashboard PDF: [`deliverables/Myna_Bolo_Dashboard.pdf`](deliverables/Myna_Bolo_Dashboard.pdf)
- 1-Page Executive Insight Note + Learning Agility: [`deliverables/Myna_Insight_Note.pdf`](deliverables/Myna_Insight_Note.pdf)
- Database Governance & 10-Rule Cleaning Log: [`deliverables/Myna_Data_Governance.pdf`](deliverables/Myna_Data_Governance.pdf)

---

## Executive Findings

| Metric | Verified Result | Decision Impact |
|---|---|---|
| **Chatbot Telemetry Gap** | **99.2%** (`119/120`) in `chatbot_interactions` vs **75.0%** (`90/120`) firing `chatbot_start` | **24.2 pp undercount** if teams measure adoption from event telemetry alone; emit `chatbot_start` server-side on `interaction_id` creation. |
| **Unresolved Chatbot Hotspots** | **25.6%** (`115/450`) Escalated or Unanswered; **Menstrual health = 31.8%**, **Nutrition = 28.6%** | Menstrual health is both #1 in volume (`85` chats) and #1 in unresolved rate (`27` unresolved) — priority target for vernacular FAQ expansion. |
| **Channel Retention (M0 -> M+1)** | **Community outreach: 100.0%** (`17/17`) · **Partner: 95.7%** (`22/23`) · **Referral: 81.8%** (`18/22`) | **4 of the 6** Month-0 -> Month+1 churned users (`U0038, U0039, U0075, U0089`) came from **Referral**; audit referral onboarding vs community/partner touchpoints. |

---

## Architecture & Pipeline

Zero silent deletions: every raw record is either validated into the relational SQLite store, imputed/flagged with an explicit `quality_flag`, or isolated into `quarantine_events`.

```mermaid
flowchart LR
    A["Raw CSVs<br/>users (121)<br/>events (1,381)<br/>chatbot (451)"] --> B["Cleaning & Audit Engine<br/>scripts/build_pipeline.py"]
    B --> C["Deduplication & Quarantine<br/>3 exact PK dups removed<br/>1 orphan FK (E00011/U9999) quarantined"]
    B --> D["Imputation & Flags<br/>U0008 state / U0020 channel / C00013 topic<br/>C00026 (-1 -> NULL), E00021, E00031"]
    C --> E["SQLite 3 Database<br/>data/myna_bolo.db<br/>PK + FK + CHECK constraints"]
    D --> E
    B --> F["7-Tab Excel Workbook<br/>deliverables/Myna_Cleaned_Workbook.xlsx"]
    E --> G["Task C SQL Suite<br/>sql/myna_bolo_analysis.sql (Q1-Q7)"]
    E --> H["Interactive Dashboard & PDFs<br/>dashboard/index.html + 3 PDFs"]
    G --> I["Automated Audit Suite<br/>tests/test_audit.py"]
    H --> I
```

---

## Data Model (ERD)

```mermaid
erDiagram
    USERS ||--o{ EVENTS : "triggers (1:N)"
    USERS ||--o{ CHATBOT_INTERACTIONS : "initiates (1:N)"
    USERS {
        TEXT user_id PK
        TEXT signup_date
        TEXT state
        TEXT age_group
        TEXT acquisition_channel
        TEXT platform
        TEXT quality_flag
    }
    EVENTS {
        TEXT event_id PK
        TEXT user_id FK
        TEXT event_name
        TEXT event_timestamp
        TEXT platform
        TEXT session_id
        TEXT quality_flag
    }
    CHATBOT_INTERACTIONS {
        TEXT interaction_id PK
        TEXT user_id FK
        TEXT interaction_timestamp
        TEXT topic
        TEXT response_status
        INTEGER message_count
        TEXT quality_flag
    }
```

- **Fan-Out Prevention:** `events` and `chatbot_interactions` are never joined directly to each other on `user_id` (which would cause $M \times N$ Cartesian multiplication); both are pre-aggregated in separate CTEs before `LEFT JOIN`ing onto `users` (`Q5`).

---

## Data Cleaning & Reconciliation

| Table | Raw Rows | Duplicates Removed | Quarantined | Cleaned Rows | Flagged / Imputed Decisions |
|---|---:|---:|---:|---:|---|
| `users` | 121 | 1 (`U0015`) | 0 | **120** | `U0008` missing state -> `'Unknown'`; `U0020` missing channel -> `'Unknown'` |
| `events` | 1,381 | 1 (`E00006`) | 1 (`E00011` -> `U9999`) | **1,379** | `E00021` (`unknown_event`) flagged; `E00031` missing timestamp -> `NULL` |
| `chatbot_interactions` | 451 | 1 (`C00041`) | 0 | **450** | `C00013` missing topic -> `'Unknown'`; `C00026` (`message_count = -1`) -> `NULL` |

Full 10-row audit log and production data-quality rules: [`docs/DATA_GOVERNANCE.md`](docs/DATA_GOVERNANCE.md) & [`data/cleaned/cleaning_log.csv`](data/cleaned/cleaning_log.csv).

---

## SQL Assessment Highlights

All 7 queries in [`sql/myna_bolo_analysis.sql`](sql/myna_bolo_analysis.sql) are written in **SQLite 3** using CTEs, pre-aggregated `LEFT JOIN`s, `strftime` cohort bucketing, and window functions (`DENSE_RANK()`, `SUM() OVER ()`):

- **Q1 & Q6 (Users by State + Window Rank):** `Maharashtra` (`56`, `46.67%`, Rank 1), `Andhra Pradesh` (`30`, `25.0%`, Rank 2), `Karnataka` (`22`, `18.33%`, Rank 3), `Haryana` (`11`, `9.17%`, Rank 4), `Unknown` (`1`, `0.83%`, Rank 5).
- **Q3 (Chatbot Adoption):** `90 / 120` (`75.0%`) via `chatbot_start` event vs `119 / 120` (`99.17%`) via `chatbot_interactions`.
- **Q4 (MAU):** `2026-08` (`33`), `2026-09` (`69`), `2026-10` (`102`), `2026-11` (`87`), `2026-12` (`52`), `2027-01` (`16`).
- **Q7 (Month+1 Churn from Signup Month):** `6` users active in signup month with `0` events in the following calendar month (`U0038`, `U0039`, `U0075`, `U0087`, `U0089`, `U0111`).

---

## Repository Structure

```text
.
├── dashboard/
│   └── index.html                        # Interactive 5-visual KPI dashboard (offline-ready)
├── data/
│   ├── raw/                              # Original unmodified CSVs + schema_dictionary.csv
│   ├── cleaned/                          # Cleaned CSVs, quarantine_events.csv, cleaning_log.csv
│   └── myna_bolo.db                      # SQLite 3 database with PK, FK, and CHECK constraints
├── deliverables/
│   ├── Myna_Bolo_Dashboard.pdf           # Printable 3-page dashboard report
│   ├── Myna_Cleaned_Workbook.xlsx        # 7-tab formatted Excel workbook
│   ├── Myna_Data_Governance.pdf          # Tasks A & B governance & cleaning log PDF
│   ├── Myna_Insight_Note.pdf             # 1-page Executive Insight Note + Learning Agility (Tasks E & F)
│   └── sql_results.json                  # Exact verified outputs for Q1-Q7 + funnel/topic/channel metrics
├── docs/
│   ├── DATA_GOVERNANCE.md                # Full Tasks A & B documentation
│   ├── INSIGHT_NOTE.md                   # Full Tasks E & F documentation
│   └── media/dashboard-overview.png      # Rendered dashboard visual
├── scripts/
│   ├── build_pipeline.py                 # Raw -> Cleaned CSVs + SQLite DB + 7-tab .xlsx
│   ├── run_sql_checks.py                 # Executes Q1-Q7 + extra cuts against myna_bolo.db
│   ├── build_dashboard.py                # Generates self-contained dashboard/index.html
│   └── export_pdfs.py                    # Exports all PDF deliverables
├── sql/
│   └── myna_bolo_analysis.sql            # Commented SQLite queries for Task C (Q1-Q7)
└── tests/
    └── test_audit.py                     # Automated integrity, FK, and reconciliation assertions
```

---

## Reproduce Locally

```bash
python scripts/build_pipeline.py
python scripts/run_sql_checks.py
python scripts/build_dashboard.py
python scripts/export_pdfs.py
python tests/test_audit.py
```

## Assumptions
- **Future-dated synthetic timestamps (`2026-08` to `2027-01`):** Treated as a self-consistent internal timeline for MAU and cohort retention, and documented as a dataset limitation.
- **Timestamp-null event (`E00031`):** Retained in total event counts (`1,379`) and excluded from calendar-month aggregations (`Q4`, `Q7`) via `WHERE event_timestamp IS NOT NULL`.
- **Single-user missing dimensions (`U0008`, `U0020`, `C00013`):** Retained with explicit `'Unknown'` labels rather than silently deleting valid activity.

---

**Author:** Ketan Arora
