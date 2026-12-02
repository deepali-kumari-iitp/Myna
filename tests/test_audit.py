"""Automated data-quality, SQL, and deliverable verification suite for myntra/."""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "myna_bolo.db"
DELIV = ROOT / "deliverables"


def main() -> None:
    # 1. Verify SQLite integrity
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    fk_errors = conn.execute("PRAGMA foreign_key_check;").fetchall()
    assert fk_errors == [], f"FK violations found: {fk_errors}"

    u_cnt = conn.execute("SELECT COUNT(*), COUNT(DISTINCT user_id) FROM users").fetchone()
    assert u_cnt == (120, 120), f"Unexpected users count: {u_cnt}"

    e_cnt = conn.execute("SELECT COUNT(*), COUNT(DISTINCT event_id) FROM events").fetchone()
    assert e_cnt == (1379, 1379), f"Unexpected events count: {e_cnt}"

    c_cnt = conn.execute("SELECT COUNT(*), COUNT(DISTINCT interaction_id) FROM chatbot_interactions").fetchone()
    assert c_cnt == (450, 450), f"Unexpected chatbot count: {c_cnt}"

    neg_mc = conn.execute("SELECT COUNT(*) FROM chatbot_interactions WHERE message_count <= 0").fetchone()[0]
    assert neg_mc == 0, f"Found non-positive message_count: {neg_mc}"

    q_cnt = conn.execute("SELECT COUNT(*) FROM quarantine_events").fetchone()[0]
    assert q_cnt == 1, f"Expected 1 quarantined event, got {q_cnt}"
    conn.close()

    # 2. Verify SQL results JSON
    res = json.loads((DELIV / "sql_results.json").read_text(encoding="utf-8"))
    for q in ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7"]:
        assert q in res and res[q]["row_count"] > 0, f"Missing or empty {q}"
    assert sum(r["unique_users"] for r in res["Q1"]["rows"]) == 120
    assert res["Q3"]["rows"][0]["users_via_chatbot_start_event"] == 90
    assert res["Q3"]["rows"][0]["users_via_interaction_logs"] == 119
    assert res["Q5"]["row_count"] == 120
    assert res["Q7"]["row_count"] == 6

    # 3. Verify deliverables exist and are non-empty
    for fname in [
        "Myna_Cleaned_Workbook.xlsx",
        "Myna_Bolo_Dashboard.pdf",
        "Myna_Insight_Note.pdf",
        "Myna_Data_Governance.pdf",
    ]:
        p = DELIV / fname
        assert p.exists() and p.stat().st_size > 5000, f"Deliverable missing or too small: {p}"

    print("ALL AUDIT CHECKS PASSED: 120 users, 1379 events, 450 chats, 0 FK errors, Q1-Q7 verified, 4 deliverables ready.")


if __name__ == "__main__":
    main()

