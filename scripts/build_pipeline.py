"""Reproducible cleaning, SQLite loading, and Excel workbook generation for Myna Bolo."""

from __future__ import annotations

import csv
import json
import sqlite3
import zipfile
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "cleaned"
DELIV_DIR = ROOT / "deliverables"
DB_PATH = ROOT / "data" / "myna_bolo.db"

VALID_EVENTS = {
    "app_open",
    "content_view",
    "service_info_view",
    "chatbot_start",
    "chatbot_message_sent",
    "return_visit",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fieldnames})


def col_letter(idx: int) -> str:
    res = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        res = chr(65 + rem) + res
    return res


def export_xlsx(path: Path, sheets: list[tuple[str, list[str], list[list[object]]]]) -> None:
    """Write a clean, multi-sheet .xlsx workbook using Python stdlib only."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        content_types = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
            '<Default Extension="xml" ContentType="application/xml"/>',
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
        ]
        for i in range(1, len(sheets) + 1):
            content_types.append(
                f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
                'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            )
        content_types.append("</Types>")
        zf.writestr("[Content_Types].xml", "\n".join(content_types))

        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>\n'
            "</Relationships>",
        )

        wb_rels = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
        ]
        wb_sheets = []
        for i, (name, _, _) in enumerate(sheets, start=1):
            wb_rels.append(
                f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
            )
            wb_sheets.append(f'<sheet name="{escape(name[:31])}" sheetId="{i}" r:id="rId{i}"/>')
        wb_rels.append(
            f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        )
        wb_rels.append("</Relationships>")
        zf.writestr("xl/_rels/workbook.xml.rels", "\n".join(wb_rels))

        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">\n'
            f"<sheets>{''.join(wb_sheets)}</sheets>\n"
            "</workbook>",
        )

        # Minimal styles: 0 = default, 1 = bold header with soft rose-plum fill
        zf.writestr(
            "xl/styles.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">\n'
            '<fonts count="2">'
            '<font><sz val="10"/><name val="Calibri"/></font>'
            '<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
            '</fonts>\n'
            '<fills count="3">'
            '<fill><patternFill patternType="none"/></fill>'
            '<fill><patternFill patternType="gray125"/></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FF881337"/></patternFill></fill>'
            '</fills>\n'
            '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>\n'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>\n'
            '<cellXfs count="2">'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
            '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
            '</cellXfs>\n'
            "</styleSheet>",
        )

        for i, (_, headers, rows) in enumerate(sheets, start=1):
            all_rows = [headers] + rows
            widths = [len(str(h)) for h in headers]
            for r in rows[:200]:
                for c_idx, val in enumerate(r):
                    widths[c_idx] = min(48, max(widths[c_idx], len(str(val or ""))))

            cols_xml = "".join(
                f'<col min="{c}" max="{c}" width="{w + 3}" customWidth="1"/>'
                for c, w in enumerate(widths, start=1)
            )
            lines = [
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
                '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>',
                f"<cols>{cols_xml}</cols>",
                "<sheetData>",
            ]
            for r_idx, row in enumerate(all_rows, start=1):
                cells = []
                style_attr = ' s="1"' if r_idx == 1 else ""
                for c_idx, val in enumerate(row, start=1):
                    ref = f"{col_letter(c_idx)}{r_idx}"
                    if val is None or val == "":
                        continue
                    if isinstance(val, (int, float)) and not isinstance(val, bool) and r_idx > 1:
                        cells.append(f'<c r="{ref}"{style_attr}><v>{val}</v></c>')
                    else:
                        cells.append(
                            f'<c r="{ref}" t="inlineStr"{style_attr}><is><t>{escape(str(val))}</t></is></c>'
                        )
                lines.append(f'<row r="{r_idx}">{"".join(cells)}</row>')
            lines.append("</sheetData></worksheet>")
            zf.writestr(f"xl/worksheets/sheet{i}.xml", "\n".join(lines))


def run_pipeline() -> dict[str, object]:
    raw_users = read_csv(RAW_DIR / "users.csv")
    raw_events = read_csv(RAW_DIR / "events.csv")
    raw_chat = read_csv(RAW_DIR / "chatbot_interactions.csv")

    cleaning_log: list[dict[str, object]] = []

    # 1. Clean users
    seen_users: set[str] = set()
    cleaned_users: list[dict[str, object]] = []
    dup_users = 0
    missing_state_users = []
    missing_channel_users = []

    for row in raw_users:
        uid = row["user_id"].strip()
        if uid in seen_users:
            dup_users += 1
            continue
        seen_users.add(uid)
        flags = []
        state = row["state"].strip()
        if not state:
            state = "Unknown"
            flags.append("MISSING_STATE_IMPUTED")
            missing_state_users.append(uid)
        channel = row["acquisition_channel"].strip()
        if not channel:
            channel = "Unknown"
            flags.append("MISSING_CHANNEL_IMPUTED")
            missing_channel_users.append(uid)

        cleaned_users.append({
            "user_id": uid,
            "signup_date": row["signup_date"].strip(),
            "state": state,
            "age_group": row["age_group"].strip(),
            "acquisition_channel": channel,
            "platform": row["platform"].strip(),
            "quality_flag": ";".join(flags) if flags else "CLEAN",
        })

    cleaning_log.append({
        "log_id": "CL-01",
        "table_name": "users",
        "issue_type": "Exact duplicate primary key",
        "affected_records": dup_users,
        "record_ids": "U0015",
        "action_taken": "Removed 1 exact duplicate row; retained first occurrence",
        "rationale": "Prevents double-counting in registered user totals, state ranks, and join fan-out.",
    })
    cleaning_log.append({
        "log_id": "CL-02",
        "table_name": "users",
        "issue_type": "Missing state",
        "affected_records": len(missing_state_users),
        "record_ids": ",".join(missing_state_users),
        "action_taken": "Retained user and imputed state = 'Unknown' (flagged MISSING_STATE_IMPUTED)",
        "rationale": "Preserves valid user U0008 and their 9 events without distorting state-level rankings.",
    })
    cleaning_log.append({
        "log_id": "CL-03",
        "table_name": "users",
        "issue_type": "Missing acquisition_channel",
        "affected_records": len(missing_channel_users),
        "record_ids": ",".join(missing_channel_users),
        "action_taken": "Retained user and imputed acquisition_channel = 'Unknown' (flagged MISSING_CHANNEL_IMPUTED)",
        "rationale": "Preserves valid user U0020 and their 19 events while isolating unattributed traffic.",
    })

    # 2. Clean events
    seen_events: set[str] = set()
    cleaned_events: list[dict[str, object]] = []
    quarantine_events: list[dict[str, object]] = []
    dup_events = 0
    orphan_events = []
    invalid_event_names = []
    missing_ts_events = []

    for row in raw_events:
        eid = row["event_id"].strip()
        if eid in seen_events:
            dup_events += 1
            continue
        seen_events.add(eid)

        uid = row["user_id"].strip()
        if uid not in seen_users:
            orphan_events.append(eid)
            quarantine_events.append({**row, "quarantine_reason": "ORPHAN_USER_ID"})
            continue

        flags = []
        ename = row["event_name"].strip()
        if ename not in VALID_EVENTS:
            flags.append("INVALID_EVENT_NAME")
            invalid_event_names.append(eid)

        ts = row["event_timestamp"].strip()
        if not ts:
            ts_val: object = None
            flags.append("MISSING_TIMESTAMP")
            missing_ts_events.append(eid)
        else:
            ts_val = ts

        cleaned_events.append({
            "event_id": eid,
            "user_id": uid,
            "event_name": ename,
            "event_timestamp": ts_val,
            "platform": row["platform"].strip(),
            "session_id": row["session_id"].strip(),
            "quality_flag": ";".join(flags) if flags else "CLEAN",
        })

    cleaning_log.append({
        "log_id": "CL-04",
        "table_name": "events",
        "issue_type": "Exact duplicate primary key",
        "affected_records": dup_events,
        "record_ids": "E00006",
        "action_taken": "Removed 1 exact duplicate row; retained first occurrence",
        "rationale": "Prevents inflating U0001 event counts and monthly activity.",
    })
    cleaning_log.append({
        "log_id": "CL-05",
        "table_name": "events",
        "issue_type": "Orphan foreign key (user_id not in users)",
        "affected_records": len(orphan_events),
        "record_ids": ",".join(orphan_events),
        "action_taken": "Moved to quarantine_events (reason: ORPHAN_USER_ID); excluded from cleaned_events",
        "rationale": "U9999 does not exist in users; preserves strict referential integrity without silent deletion.",
    })
    cleaning_log.append({
        "log_id": "CL-06",
        "table_name": "events",
        "issue_type": "Unrecognized event_name ('unknown_event')",
        "affected_records": len(invalid_event_names),
        "record_ids": ",".join(invalid_event_names),
        "action_taken": "Retained and flagged INVALID_EVENT_NAME",
        "rationale": "Keeps telemetry traceable for engineering; excluded from valid funnel steps where appropriate.",
    })
    cleaning_log.append({
        "log_id": "CL-07",
        "table_name": "events",
        "issue_type": "Missing event_timestamp",
        "affected_records": len(missing_ts_events),
        "record_ids": ",".join(missing_ts_events),
        "action_taken": "Retained with event_timestamp = NULL and flagged MISSING_TIMESTAMP",
        "rationale": "Valid user/event count for totals; monthly queries filter event_timestamp IS NOT NULL.",
    })

    # 3. Clean chatbot_interactions
    seen_chats: set[str] = set()
    cleaned_chat: list[dict[str, object]] = []
    dup_chats = 0
    missing_topics = []
    neg_counts = []

    for row in raw_chat:
        cid = row["interaction_id"].strip()
        if cid in seen_chats:
            dup_chats += 1
            continue
        seen_chats.add(cid)

        flags = []
        topic = row["topic"].strip()
        if not topic:
            topic = "Unknown"
            flags.append("MISSING_TOPIC_IMPUTED")
            missing_topics.append(cid)

        mc_raw = int(row["message_count"].strip())
        mc_val: object = mc_raw
        if mc_raw <= 0:
            mc_val = None
            flags.append("INVALID_MESSAGE_COUNT_NULLIFIED")
            neg_counts.append(cid)

        cleaned_chat.append({
            "interaction_id": cid,
            "user_id": row["user_id"].strip(),
            "interaction_timestamp": row["interaction_timestamp"].strip(),
            "topic": topic,
            "response_status": row["response_status"].strip(),
            "message_count": mc_val,
            "quality_flag": ";".join(flags) if flags else "CLEAN",
        })

    cleaning_log.append({
        "log_id": "CL-08",
        "table_name": "chatbot_interactions",
        "issue_type": "Exact duplicate primary key",
        "affected_records": dup_chats,
        "record_ids": "C00041",
        "action_taken": "Removed 1 exact duplicate row; retained first occurrence",
        "rationale": "Prevents double-counting U0092 Menstrual health interaction.",
    })
    cleaning_log.append({
        "log_id": "CL-09",
        "table_name": "chatbot_interactions",
        "issue_type": "Missing topic",
        "affected_records": len(missing_topics),
        "record_ids": ",".join(missing_topics),
        "action_taken": "Retained interaction and imputed topic = 'Unknown' (flagged MISSING_TOPIC_IMPUTED)",
        "rationale": "Preserves valid Answered interaction for U0120 while tracking taxonomy gaps.",
    })
    cleaning_log.append({
        "log_id": "CL-10",
        "table_name": "chatbot_interactions",
        "issue_type": "Invalid negative message_count (-1)",
        "affected_records": len(neg_counts),
        "record_ids": ",".join(neg_counts),
        "action_taken": "Retained interaction, set message_count = NULL (flagged INVALID_MESSAGE_COUNT_NULLIFIED)",
        "rationale": "Prevents -1 from corrupting average message depth while keeping topic/status counts intact.",
    })

    # Write cleaned CSVs
    write_csv(
        CLEAN_DIR / "users_cleaned.csv",
        ["user_id", "signup_date", "state", "age_group", "acquisition_channel", "platform", "quality_flag"],
        cleaned_users,
    )
    write_csv(
        CLEAN_DIR / "events_cleaned.csv",
        ["event_id", "user_id", "event_name", "event_timestamp", "platform", "session_id", "quality_flag"],
        cleaned_events,
    )
    write_csv(
        CLEAN_DIR / "chatbot_interactions_cleaned.csv",
        ["interaction_id", "user_id", "interaction_timestamp", "topic", "response_status", "message_count", "quality_flag"],
        cleaned_chat,
    )
    write_csv(
        CLEAN_DIR / "quarantine_events.csv",
        ["event_id", "user_id", "event_name", "event_timestamp", "platform", "session_id", "quarantine_reason"],
        quarantine_events,
    )
    write_csv(
        CLEAN_DIR / "cleaning_log.csv",
        ["log_id", "table_name", "issue_type", "affected_records", "record_ids", "action_taken", "rationale"],
        cleaning_log,
    )

    # Build SQLite DB with strict constraints
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(
        """
        CREATE TABLE users (
            user_id TEXT PRIMARY KEY,
            signup_date TEXT NOT NULL,
            state TEXT NOT NULL,
            age_group TEXT NOT NULL,
            acquisition_channel TEXT NOT NULL,
            platform TEXT NOT NULL CHECK (platform IN ('Android', 'Web', 'WhatsApp')),
            quality_flag TEXT NOT NULL
        );

        CREATE TABLE events (
            event_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(user_id),
            event_name TEXT NOT NULL,
            event_timestamp TEXT,
            platform TEXT NOT NULL CHECK (platform IN ('Android', 'Web', 'WhatsApp')),
            session_id TEXT NOT NULL,
            quality_flag TEXT NOT NULL
        );

        CREATE TABLE chatbot_interactions (
            interaction_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(user_id),
            interaction_timestamp TEXT NOT NULL,
            topic TEXT NOT NULL,
            response_status TEXT NOT NULL CHECK (response_status IN ('Answered', 'Escalated', 'Unanswered')),
            message_count INTEGER CHECK (message_count IS NULL OR message_count > 0),
            quality_flag TEXT NOT NULL
        );

        CREATE TABLE quarantine_events (
            event_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            event_name TEXT NOT NULL,
            event_timestamp TEXT,
            platform TEXT NOT NULL,
            session_id TEXT NOT NULL,
            quarantine_reason TEXT NOT NULL
        );
        """
    )

    conn.executemany(
        "INSERT INTO users VALUES (:user_id, :signup_date, :state, :age_group, :acquisition_channel, :platform, :quality_flag)",
        cleaned_users,
    )
    conn.executemany(
        "INSERT INTO events VALUES (:event_id, :user_id, :event_name, :event_timestamp, :platform, :session_id, :quality_flag)",
        cleaned_events,
    )
    conn.executemany(
        "INSERT INTO chatbot_interactions VALUES (:interaction_id, :user_id, :interaction_timestamp, :topic, :response_status, :message_count, :quality_flag)",
        cleaned_chat,
    )
    conn.executemany(
        "INSERT INTO quarantine_events VALUES (:event_id, :user_id, :event_name, :event_timestamp, :platform, :session_id, :quarantine_reason)",
        quarantine_events,
    )
    conn.commit()
    conn.close()

    # Export Excel Workbook
    reconciliation_rows = [
        ["users", len(raw_users), len(cleaned_users), dup_users, 0, "1 duplicate (U0015) removed; 2 missing fields imputed"],
        ["events", len(raw_events), len(cleaned_events), dup_events, len(quarantine_events), "1 duplicate (E00006) removed; 1 orphan (E00011) quarantined; E00021 & E00031 flagged"],
        ["chatbot_interactions", len(raw_chat), len(cleaned_chat), dup_chats, 0, "1 duplicate (C00041) removed; C00013 topic imputed; C00026 message_count nullified"],
    ]
    rules_rows = [
        ["R1", "Primary Key & Idempotency", "Enforce UNIQUE/PRIMARY KEY on user_id, event_id, interaction_id with idempotent upsert keys."],
        ["R2", "Referential Integrity & DLQ", "Enforce FOREIGN KEY (user_id) REFERENCES users(user_id); route unmatched events to a dead-letter quarantine table."],
        ["R3", "Event & Numeric Constraints", "Enforce CHECK (message_count > 0), NOT NULL on event_timestamp/state/topic, and ENUM validation on event_name."],
        ["R4", "Temporal Sanity Guardrail", "Reject or alert on future-dated timestamps (e.g., > CURRENT_TIMESTAMP + 5 min) or activity prior to signup_date."],
    ]

    export_xlsx(
        DELIV_DIR / "Myna_Cleaned_Workbook.xlsx",
        [
            ("Reconciliation", ["table_name", "raw_rows", "cleaned_rows", "duplicates_removed", "quarantined_rows", "summary"], reconciliation_rows),
            ("cleaned_users", ["user_id", "signup_date", "state", "age_group", "acquisition_channel", "platform", "quality_flag"], [[r[k] for k in ["user_id", "signup_date", "state", "age_group", "acquisition_channel", "platform", "quality_flag"]] for r in cleaned_users]),
            ("cleaned_events", ["event_id", "user_id", "event_name", "event_timestamp", "platform", "session_id", "quality_flag"], [[r[k] for k in ["event_id", "user_id", "event_name", "event_timestamp", "platform", "session_id", "quality_flag"]] for r in cleaned_events]),
            ("cleaned_chatbot", ["interaction_id", "user_id", "interaction_timestamp", "topic", "response_status", "message_count", "quality_flag"], [[r[k] for k in ["interaction_id", "user_id", "interaction_timestamp", "topic", "response_status", "message_count", "quality_flag"]] for r in cleaned_chat]),
            ("quarantine_events", ["event_id", "user_id", "event_name", "event_timestamp", "platform", "session_id", "quarantine_reason"], [[r[k] for k in ["event_id", "user_id", "event_name", "event_timestamp", "platform", "session_id", "quarantine_reason"]] for r in quarantine_events]),
            ("cleaning_log", ["log_id", "table_name", "issue_type", "affected_records", "record_ids", "action_taken", "rationale"], [[r[k] for k in ["log_id", "table_name", "issue_type", "affected_records", "record_ids", "action_taken", "rationale"]] for r in cleaning_log]),
            ("data_quality_rules", ["rule_id", "rule_name", "production_enforcement"], rules_rows),
        ],
    )

    summary = {
        "raw_counts": {"users": len(raw_users), "events": len(raw_events), "chatbot_interactions": len(raw_chat)},
        "cleaned_counts": {"users": len(cleaned_users), "events": len(cleaned_events), "chatbot_interactions": len(cleaned_chat)},
        "quarantined_events": len(quarantine_events),
    }
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    run_pipeline()

