from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional


@dataclass(frozen=True)
class MemoryRule:
    id: int
    rule_type: str          # "sender" | "contains" | "domain"
    pattern: str            # e.g. "staffing@example.com" or "westwing"
    category: str           # "action" | "info" | "ignore"
    priority: str           # "P0" | "P1" | "P2"
    note: str               # explanation
    enabled: bool


@dataclass(frozen=True)
class Episode:
    id: int
    email_id: str
    from_email: str
    subject: str
    decided_category: str
    decided_priority: str
    decision_note: str
    created_at: datetime


class MemoryStore:
    def __init__(self, db_path: str = "data/memory.sqlite") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rule_type TEXT NOT NULL,
                    pattern TEXT NOT NULL,
                    category TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    note TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1
                );
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS episodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email_id TEXT NOT NULL,
                    from_email TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    decided_category TEXT NOT NULL,
                    decided_priority TEXT NOT NULL,
                    decision_note TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    # ---------- Rules ----------
    def add_rule(
        self,
        rule_type: str,
        pattern: str,
        category: str,
        priority: str,
        note: str,
        enabled: bool = True,
    ) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO memory_rules (rule_type, pattern, category, priority, note, enabled)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (rule_type, pattern, category, priority, note, 1 if enabled else 0),
            )
            return int(cur.lastrowid)

    def list_rules(self, enabled_only: bool = True) -> List[MemoryRule]:
        q = "SELECT * FROM memory_rules"
        params: tuple = ()
        if enabled_only:
            q += " WHERE enabled = 1"
        q += " ORDER BY id ASC"
        with self._connect() as conn:
            rows = conn.execute(q, params).fetchall()
        return [
            MemoryRule(
                id=row["id"],
                rule_type=row["rule_type"],
                pattern=row["pattern"],
                category=row["category"],
                priority=row["priority"],
                note=row["note"],
                enabled=bool(row["enabled"]),
            )
            for row in rows
        ]

    def match_rules(self, from_email: str, subject: str, body: str) -> List[MemoryRule]:
        """
        Simple retrieval: match by sender/domain/contains.
        This is deterministic and easy to reason about (great for learning).
        """
        text = f"{subject}\n{body}".lower()
        from_email_l = from_email.lower()
        domain = from_email_l.split("@")[-1] if "@" in from_email_l else from_email_l

        rules = self.list_rules(enabled_only=True)
        matched: List[MemoryRule] = []
        for r in rules:
            p = r.pattern.lower()
            if r.rule_type == "sender" and p == from_email_l:
                matched.append(r)
            elif r.rule_type == "domain" and p == domain:
                matched.append(r)
            elif r.rule_type == "contains" and p in text:
                matched.append(r)
        return matched

    # ---------- Episodes ----------
    def record_episode(
        self,
        email_id: str,
        from_email: str,
        subject: str,
        decided_category: str,
        decided_priority: str,
        decision_note: str,
    ) -> int:
        now = datetime.now().isoformat(timespec="seconds")
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO episodes (email_id, from_email, subject, decided_category, decided_priority, decision_note, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (email_id, from_email, subject, decided_category, decided_priority, decision_note, now),
            )
            return int(cur.lastrowid)

    def find_recent_episodes(self, from_email: str, limit: int = 5) -> List[Episode]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM episodes
                WHERE from_email = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (from_email, limit),
            ).fetchall()

        eps: List[Episode] = []
        for row in rows:
            eps.append(
                Episode(
                    id=row["id"],
                    email_id=row["email_id"],
                    from_email=row["from_email"],
                    subject=row["subject"],
                    decided_category=row["decided_category"],
                    decided_priority=row["decided_priority"],
                    decision_note=row["decision_note"],
                    created_at=datetime.fromisoformat(row["created_at"]),
                )
            )
        return eps
