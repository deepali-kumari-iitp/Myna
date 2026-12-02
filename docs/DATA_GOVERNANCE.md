# Task A & B — Data Understanding, Governance & Cleaning Log

## Task A: Data Understanding & Database Concepts

### 1. Table Representations
| Table | Grain | What It Represents |
|---|---|---|
| `users` | 1 row per registered user (`120` unique) | Demographic & onboarding profile (`signup_date`, `state`, `age_group`, `acquisition_channel`, `platform`). |
| `events` | 1 row per tracked product event (`1,379` valid) | Telemetry stream (`app_open`, `content_view`, `service_info_view`, `chatbot_start`, `chatbot_message_sent`, `return_visit`) with `session_id`, `platform`, and `event_timestamp`. |
| `chatbot_interactions` | 1 row per chatbot conversation (`450` unique) | Myna Bolo dialogue outcomes (`topic`, `response_status`: `Answered`/`Escalated`/`Unanswered`, `message_count`, `interaction_timestamp`). |

### 2. Primary Keys & Relationships (ERD)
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
    }
    EVENTS {
        TEXT event_id PK
        TEXT user_id FK
        TEXT event_name
        TEXT event_timestamp
        TEXT platform
        TEXT session_id
    }
    CHATBOT_INTERACTIONS {
        TEXT interaction_id PK
        TEXT user_id FK
        TEXT interaction_timestamp
        TEXT topic
        TEXT response_status
        INTEGER message_count
    }
```

### 3. Preventing Duplicates in a Production Database
1. **Primary Key & Unique Constraints:** Enforce `PRIMARY KEY` on `user_id`, `event_id`, and `interaction_id`.
2. **Idempotency Keys on Ingestion:** Require a deterministic client-generated `idempotency_key` (or `INSERT ... ON CONFLICT(event_id) DO NOTHING`) so mobile/WhatsApp webhook retries never create duplicate rows.
3. **Natural-Key Uniqueness:** Add a composite unique index on `(user_id, session_id, event_name, event_timestamp)` for events to catch duplicate emissions with different IDs.

### 4. Pre-Join Checks (Performed Before Joining Tables)
1. **Referential Integrity (Orphan Key) Check:** Verify every `events.user_id` and `chatbot_interactions.user_id` exists in `users.user_id` (`LEFT JOIN` anti-join). *Caught `E00011` referencing non-existent `U9999`.*
2. **Primary Key Uniqueness & Fan-Out Check:** Confirm `COUNT(*) == COUNT(DISTINCT pk)` on all tables, and **never join `events` and `chatbot_interactions` directly to each other** on `user_id` (causes $M \times N$ Cartesian row multiplication); pre-aggregate each child table in CTEs before joining to `users`.
3. **Null & Timestamp Alignment Check:** Verify join keys are non-null and confirm timestamp formats/ranges match across tables (`E00031` has a null `event_timestamp`).

---

## Task B: Data Cleaning, Quarantine & Quality Rules

### 1. Row Reconciliation (`Raw -> Cleaned`)
| Table | Raw Rows | Duplicates Removed | Quarantined | Cleaned Rows | Flagged / Imputed Rows |
|---|---:|---:|---:|---:|---|
| `users` | 121 | 1 (`U0015`) | 0 | **120** | 2 (`U0008` state -> `Unknown`, `U0020` channel -> `Unknown`) |
| `events` | 1,381 | 1 (`E00006`) | 1 (`E00011` / `U9999`) | **1,379** | 2 (`E00021` `unknown_event`, `E00031` NULL timestamp) |
| `chatbot_interactions` | 451 | 1 (`C00041`) | 0 | **450** | 2 (`C00013` topic -> `Unknown`, `C00026` `-1` -> NULL) |

### 2. Cleaning Log (No Silent Deletions)
| Log ID | Table | Issue | Count | Record ID(s) | Action Taken & Rationale |
|---|---|---|---:|---|---|
| `CL-01` | `users` | Exact duplicate PK | 1 | `U0015` | Removed 1 duplicate row (kept first) to prevent double-counting users/states. |
| `CL-02` | `users` | Missing `state` | 1 | `U0008` | Retained user; imputed `'Unknown'` (`MISSING_STATE_IMPUTED`) to preserve valid events. |
| `CL-03` | `users` | Missing `acquisition_channel` | 1 | `U0020` | Retained user; imputed `'Unknown'` (`MISSING_CHANNEL_IMPUTED`) to isolate unattributed traffic. |
| `CL-04` | `events` | Exact duplicate PK | 1 | `E00006` | Removed 1 duplicate row (kept first) to prevent inflating U0001 counts. |
| `CL-05` | `events` | Orphan FK `user_id` | 1 | `E00011` (`U9999`) | Moved to `quarantine_events` (`ORPHAN_USER_ID`) rather than silent delete; keeps FK integrity strict. |
| `CL-06` | `events` | Unrecognized `event_name` | 1 | `E00021` | Retained & flagged `INVALID_EVENT_NAME` (`unknown_event`) for engineering traceability. |
| `CL-07` | `events` | Missing `event_timestamp` | 1 | `E00031` | Retained with `NULL` timestamp (`MISSING_TIMESTAMP`); included in totals, excluded from monthly cohorts. |
| `CL-08` | `chatbot_interactions` | Exact duplicate PK | 1 | `C00041` | Removed 1 duplicate row (kept first) to prevent double-counting U0092 interaction. |
| `CL-09` | `chatbot_interactions` | Missing `topic` | 1 | `C00013` | Retained; imputed `'Unknown'` (`MISSING_TOPIC_IMPUTED`) to preserve valid `Answered` count. |
| `CL-10` | `chatbot_interactions` | Negative `message_count` (`-1`) | 1 | `C00026` | Retained interaction; set `message_count = NULL` (`INVALID_MESSAGE_COUNT_NULLIFIED`) so averages stay valid. |

### 3. Recommended Data-Quality Rules for Future Collection
1. **Strict Schema & Enum Validation at Ingestion:** Reject or tag `event_name` outside the 6-value allowlist and enforce `CHECK (message_count > 0)` plus `NOT NULL` on `event_timestamp`, `state`, and `topic`.
2. **Foreign-Key Enforcement with Dead-Letter Queue (DLQ):** Enforce `FOREIGN KEY (user_id) REFERENCES users(user_id)` in production; route orphan events (`U9999`) to a DLQ for backfill instead of dropping or corrupting analytics.
3. **Temporal Sanity Check:** Flag or reject future-dated timestamps (e.g., `> CURRENT_TIMESTAMP + 5 minutes`) and events occurring before `users.signup_date`.

