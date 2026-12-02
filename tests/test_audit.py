"""Automated data-quality, independent Python-vs-SQL cross-verification, and deliverable checks."""

from __future__ import annotations

import csv
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "myna_bolo.db"
DELIV = ROOT / "deliverables"

VALID_EVENTS = {
    "app_open",
    "content_view",
    "service_info_view",
    "chatbot_start",
    "chatbot_message_sent",
    "return_visit",
}


def next_month(ym: str) -> str:
    y, m = map(int, ym.split("-"))
    return f"{y + 1}-01" if m == 12 else f"{y}-{m + 1:02d}"


def main() -> None:
    # 1. SQLite constraint & count checks
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    assert conn.execute("PRAGMA foreign_key_check;").fetchall() == []
    assert conn.execute("SELECT COUNT(*), COUNT(DISTINCT user_id) FROM users").fetchone() == (120, 120)
    assert conn.execute("SELECT COUNT(*), COUNT(DISTINCT event_id) FROM events").fetchone() == (1379, 1379)
    assert conn.execute("SELECT COUNT(*), COUNT(DISTINCT interaction_id) FROM chatbot_interactions").fetchone() == (450, 450)
    assert conn.execute("SELECT COUNT(*) FROM chatbot_interactions WHERE message_count <= 0").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM quarantine_events").fetchone()[0] == 1
    conn.close()

    # 2. Independent raw-CSV Python recomputation (zero SQL) vs sql_results.json
    res = json.loads((DELIV / "sql_results.json").read_text(encoding="utf-8"))

    raw_users = {}
    with (RAW_DIR / "users.csv").open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            uid = r["user_id"].strip()
            if uid not in raw_users:
                raw_users[uid] = {
                    "signup_date": r["signup_date"].strip(),
                    "state": r["state"].strip() or "Unknown",
                }
    assert len(raw_users) == 120

    # Cross-check Q1 (state counts)
    py_states = Counter(u["state"] for u in raw_users.values())
    sql_states = {r["state"]: r["unique_users"] for r in res["Q1"]["rows"]}
    assert dict(py_states) == sql_states, f"Q1 mismatch: {py_states} vs {sql_states}"

    # Cross-check Q4 (MAU) & Q7 (M+1 churn from signup month) & Sensitivity
    seen_e = set()
    user_months: dict[str, set[str]] = defaultdict(set)
    chatbot_start_users = set()
    valid_events_all = 0
    valid_events_dec02 = 0
    mau_by_month: dict[str, set[str]] = defaultdict(set)

    with (RAW_DIR / "events.csv").open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            eid = r["event_id"].strip()
            if eid in seen_e:
                continue
            seen_e.add(eid)
            uid = r["user_id"].strip()
            if uid not in raw_users:
                continue
            ename = r["event_name"].strip()
            if ename not in VALID_EVENTS:
                continue
            valid_events_all += 1
            ts = r["event_timestamp"].strip()
            if not ts or ts <= "2026-12-02 23:59:59":
                valid_events_dec02 += 1
            if ename == "chatbot_start":
                chatbot_start_users.add(uid)
            if ts:
                ym = ts[:7]
                user_months[uid].add(ym)
                mau_by_month[ym].add(uid)

    sql_mau = {r["calendar_month"]: r["monthly_active_users"] for r in res["Q4"]["rows"]}
    py_mau = {m: len(us) for m, us in mau_by_month.items()}
    assert py_mau == sql_mau, f"Q4 MAU mismatch: {py_mau} vs {sql_mau}"

    py_churned = sorted(
        uid
        for uid, u in raw_users.items()
        if u["signup_date"][:7] in user_months[uid]
        and next_month(u["signup_date"][:7]) not in user_months[uid]
    )
    sql_churned = sorted(r["user_id"] for r in res["Q7"]["rows"])
    assert py_churned == sql_churned, f"Q7 mismatch: {py_churned} vs {sql_churned}"

    assert res["Q3"]["rows"][0]["users_via_chatbot_start_event"] == len(chatbot_start_users) == 90
    assert res["sensitivity"]["events_all"] == valid_events_all == 1378
    assert res["sensitivity"]["events_as_of_dec02"] == valid_events_dec02 == 1157

    # 3. Verify deliverables exist
    for fname in [
        "Myna_Cleaned_Workbook.xlsx",
        "Myna_Bolo_Dashboard.pdf",
        "Myna_Insight_Note.pdf",
        "Myna_Data_Governance.pdf",
    ]:
        p = DELIV / fname
        assert p.exists() and p.stat().st_size > 5000, f"Deliverable missing or too small: {p}"

    print(
        "ALL AUDIT CHECKS PASSED: SQLite matches independent raw-CSV Python recomputation "
        "(120 users, 1378 valid-taxonomy events, 1157 as-of Dec 2, 6 M+1 churned, 4 deliverables ready)."
    )


if __name__ == "__main__":
    main()
