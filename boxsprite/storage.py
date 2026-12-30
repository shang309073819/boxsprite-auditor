"""Durable Sprite disk SQLite audit ledger for BoxSprite Auditor."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from typing import Any, Dict, List


class AuditLedgerDB:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS audits (
                    audit_id TEXT PRIMARY KEY,
                    generated_at_utc TEXT NOT NULL,
                    spec_file_name TEXT NOT NULL,
                    repo_full_name TEXT NOT NULL,
                    verdict TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    box_report_file_id TEXT,
                    receipt_sha256 TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );
                """
            )

    def save(self, audit: Dict[str, Any]) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO audits (
                    audit_id, generated_at_utc, spec_file_name, repo_full_name,
                    verdict, score, box_report_file_id, receipt_sha256, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    audit["audit_id"],
                    audit["generated_at_utc"],
                    audit["box_spec"]["file_name"],
                    audit["github_repo"]["full_name"],
                    audit["verdict"],
                    int(audit["score"]),
                    (audit.get("box_report_upload") or {}).get("file_id") or "",
                    audit["receipt_sha256"],
                    json.dumps(audit, ensure_ascii=False),
                ),
            )

    def list_recent(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT audit_id, generated_at_utc, spec_file_name, repo_full_name,
                       verdict, score, box_report_file_id, receipt_sha256
                FROM audits
                ORDER BY generated_at_utc DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_latest(self) -> Dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM audits ORDER BY generated_at_utc DESC LIMIT 1"
            ).fetchone()
            return json.loads(row["payload_json"]) if row else None
