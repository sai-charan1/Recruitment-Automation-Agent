"""SQLite storage for candidates, answers and rubrics (stdlib only)."""

from __future__ import annotations

import json
import sqlite3
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS candidates (
    token TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    q_limit INTEGER NOT NULL DEFAULT 5,
    resume_filename TEXT,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS answers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL REFERENCES candidates(token) ON DELETE CASCADE,
    q_text TEXT NOT NULL,
    transcript TEXT NOT NULL DEFAULT '',
    media_filename TEXT,
    transcription_error TEXT,
    source TEXT NOT NULL DEFAULT 'video',
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS answers_token ON answers(token);
CREATE TABLE IF NOT EXISTS rubrics (
    token TEXT PRIMARY KEY REFERENCES candidates(token) ON DELETE CASCADE,
    criteria TEXT NOT NULL
);
"""


class Store:
    def __init__(self, path: Path | str) -> None:
        self.path = str(path)
        with self.connect() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    # candidates
    def add_candidate(self, token: str, name: str, role: str, limit: int, resume: str | None) -> dict[str, Any]:
        with self.connect() as c:
            c.execute(
                "INSERT INTO candidates (token, name, role, q_limit, resume_filename, created_at) VALUES (?,?,?,?,?,?)",
                (token, name, role, limit, resume, time.time()),
            )
        return self.get_candidate(token)  # type: ignore[return-value]

    def get_candidate(self, token: str) -> dict[str, Any] | None:
        with self.connect() as c:
            row = c.execute("SELECT * FROM candidates WHERE token = ?", (token,)).fetchone()
        return dict(row) if row else None

    def list_candidates(self) -> list[dict[str, Any]]:
        with self.connect() as c:
            rows = c.execute(
                "SELECT c.*, (SELECT COUNT(*) FROM answers a WHERE a.token = c.token) AS answer_count "
                "FROM candidates c ORDER BY created_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    # answers
    def add_answer(self, token: str, q_text: str, transcript: str, media: str | None, error: str | None, source: str) -> None:
        with self.connect() as c:
            c.execute(
                "INSERT INTO answers (token, q_text, transcript, media_filename, transcription_error, source, created_at) "
                "VALUES (?,?,?,?,?,?,?)",
                (token, q_text, transcript, media, error, source, time.time()),
            )

    def latest_answers(self, token: str) -> list[dict[str, Any]]:
        """One answer per question (the most recent), in the order first answered."""
        with self.connect() as c:
            rows = c.execute("SELECT * FROM answers WHERE token = ? ORDER BY id", (token,)).fetchall()
        latest: dict[str, dict[str, Any]] = {}
        for r in rows:
            latest[r["q_text"]] = dict(r)
        return list(latest.values())

    # rubrics
    def get_rubric(self, token: str) -> list[dict[str, Any]] | None:
        with self.connect() as c:
            row = c.execute("SELECT criteria FROM rubrics WHERE token = ?", (token,)).fetchone()
        return json.loads(row["criteria"]) if row else None

    def set_rubric(self, token: str, criteria: list[dict[str, Any]]) -> None:
        with self.connect() as c:
            c.execute(
                "INSERT INTO rubrics (token, criteria) VALUES (?, ?) "
                "ON CONFLICT(token) DO UPDATE SET criteria = excluded.criteria",
                (token, json.dumps(criteria)),
            )
