"""Execute all Task C SQL queries against myna_bolo.db and compute dashboard metrics."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "myna_bolo.db"
SQL_PATH = ROOT / "sql" / "myna_bolo_analysis.sql"
OUT_JSON = ROOT / "deliverables" / "sql_results.json"


def split_sql_statements(sql_text: str) -> list[str]:
    stmts = []
    cur = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("--") or not stripped:
            continue
        cur.append(line)
        if stripped.endswith(";"):
            stmts.append("\n".join(cur).strip())
            cur = []
    return stmts


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    stmts = split_sql_statements(SQL_PATH.read_text(encoding="utf-8"))

    results: dict[str, object] = {}
    for idx, stmt in enumerate(stmts, start=1):
        cur = conn.execute(stmt)
        rows = [dict(r) for r in cur.fetchall()]
        results[f"Q{idx}"] = {"row_count": len(rows), "rows": rows}
        print(f"Q{idx}: {len(rows)} rows")
        for r in rows[:5]:
            print("  ", r)

    # Extra dashboard / insight metrics (channel retention, topic x status, funnel)
    channel_ret = [
        dict(r)
        for r in conn.execute(
            """
            WITH user_months AS (
                SELECT DISTINCT user_id, strftime('%Y-%m', event_timestamp) AS m
                FROM events WHERE event_timestamp IS NOT NULL
            ),
            cohorts AS (
                SELECT
                    u.user_id,
                    u.acquisition_channel,
                    strftime('%Y-%m', u.signup_date) AS m0,
                    strftime('%Y-%m', date(u.signup_date, 'start of month', '+1 month')) AS m1
                FROM users u
            )
            SELECT
                c.acquisition_channel,
                COUNT(*) AS registered_users,
                SUM(CASE WHEN um0.user_id IS NOT NULL THEN 1 ELSE 0 END) AS active_m0,
                SUM(CASE WHEN um0.user_id IS NOT NULL AND um1.user_id IS NOT NULL THEN 1 ELSE 0 END) AS retained_m1_from_m0,
                SUM(CASE WHEN um1.user_id IS NOT NULL THEN 1 ELSE 0 END) AS active_m1_any,
                ROUND(100.0 * SUM(CASE WHEN um0.user_id IS NOT NULL AND um1.user_id IS NOT NULL THEN 1 ELSE 0 END) /
                      NULLIF(SUM(CASE WHEN um0.user_id IS NOT NULL THEN 1 ELSE 0 END), 0), 1) AS m1_retention_of_m0_pct,
                ROUND(100.0 * SUM(CASE WHEN um1.user_id IS NOT NULL THEN 1 ELSE 0 END) / COUNT(*), 1) AS m1_active_of_reg_pct
            FROM cohorts c
            LEFT JOIN user_months um0 ON c.user_id = um0.user_id AND c.m0 = um0.m
            LEFT JOIN user_months um1 ON c.user_id = um1.user_id AND c.m1 = um1.m
            GROUP BY c.acquisition_channel
            ORDER BY registered_users DESC;
            """
        ).fetchall()
    ]

    topic_status = [
        dict(r)
        for r in conn.execute(
            """
            SELECT
                topic,
                COUNT(*) AS total,
                SUM(CASE WHEN response_status = 'Answered' THEN 1 ELSE 0 END) AS answered,
                SUM(CASE WHEN response_status = 'Escalated' THEN 1 ELSE 0 END) AS escalated,
                SUM(CASE WHEN response_status = 'Unanswered' THEN 1 ELSE 0 END) AS unanswered,
                ROUND(100.0 * SUM(CASE WHEN response_status IN ('Escalated', 'Unanswered') THEN 1 ELSE 0 END) / COUNT(*), 1) AS unresolved_pct
            FROM chatbot_interactions
            GROUP BY topic
            ORDER BY total DESC;
            """
        ).fetchall()
    ]

    funnel = dict(
        conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM users) AS registered,
                (SELECT COUNT(DISTINCT user_id) FROM events) AS any_event,
                (SELECT COUNT(DISTINCT user_id) FROM events WHERE event_name = 'chatbot_start') AS chatbot_start_event,
                (SELECT COUNT(DISTINCT user_id) FROM chatbot_interactions) AS chatbot_logged,
                (SELECT COUNT(DISTINCT user_id) FROM chatbot_interactions WHERE response_status = 'Answered') AS chatbot_answered,
                (SELECT COUNT(DISTINCT user_id) FROM events WHERE event_name = 'return_visit') AS return_visit_event
            """
        ).fetchone()
    )

    sensitivity = {
        "as_of_cutoff": "2026-12-02 23:59:59",
        "events_all": conn.execute("SELECT COUNT(*) FROM events WHERE quality_flag NOT LIKE '%INVALID_EVENT_NAME%'").fetchone()[0],
        "events_as_of_dec02": conn.execute("SELECT COUNT(*) FROM events WHERE quality_flag NOT LIKE '%INVALID_EVENT_NAME%' AND (event_timestamp IS NULL OR event_timestamp <= '2026-12-02 23:59:59')").fetchone()[0],
        "chats_all": conn.execute("SELECT COUNT(*) FROM chatbot_interactions").fetchone()[0],
        "chats_as_of_dec02": conn.execute("SELECT COUNT(*) FROM chatbot_interactions WHERE interaction_timestamp <= '2026-12-02 23:59:59'").fetchone()[0],
        "dec_mau_all": conn.execute("SELECT COUNT(DISTINCT user_id) FROM events WHERE strftime('%Y-%m', event_timestamp) = '2026-12' AND quality_flag NOT LIKE '%INVALID_EVENT_NAME%'").fetchone()[0],
        "dec_mau_as_of_dec02": conn.execute("SELECT COUNT(DISTINCT user_id) FROM events WHERE event_timestamp >= '2026-12-01' AND event_timestamp <= '2026-12-02 23:59:59' AND quality_flag NOT LIKE '%INVALID_EVENT_NAME%'").fetchone()[0],
        "jan_mau_all": conn.execute("SELECT COUNT(DISTINCT user_id) FROM events WHERE strftime('%Y-%m', event_timestamp) = '2027-01' AND quality_flag NOT LIKE '%INVALID_EVENT_NAME%'").fetchone()[0],
        "jan_mau_as_of_dec02": 0,
    }

    results["channel_retention"] = channel_ret
    results["topic_status"] = topic_status
    results["funnel"] = funnel
    results["sensitivity"] = sensitivity

    OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    conn.close()
    print("\nChannel retention:", json.dumps(channel_ret, indent=2))
    print("\nTopic x status:", json.dumps(topic_status, indent=2))
    print("\nFunnel:", json.dumps(funnel, indent=2))
    print("\nSensitivity:", json.dumps(sensitivity, indent=2))


if __name__ == "__main__":
    main()

