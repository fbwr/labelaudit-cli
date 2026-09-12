"""SQLite-backed aggregation for label audits."""
from __future__ import annotations

import sqlite3
from typing import Iterable

_SCHEMA = """
CREATE TABLE IF NOT EXISTS records (
    id INTEGER PRIMARY KEY,
    text_key TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    label TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_records_text_key ON records(text_key);
"""


class SqliteStore:
    def __init__(self, path: str = ":memory:") -> None:
        self._conn = sqlite3.connect(path)
        self._conn.executescript(_SCHEMA)

    def reset(self) -> None:
        self._conn.execute("DELETE FROM records")
        self._conn.commit()

    def add_many(self, records: Iterable[object]) -> None:
        rows = [(r.text_key, r.raw_text, r.label) for r in records]
        self._conn.executemany(
            "INSERT INTO records (text_key, raw_text, label) VALUES (?, ?, ?)",
            rows,
        )
        self._conn.commit()

    def record_count(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) FROM records").fetchone()
        return int(row[0])

    def label_counts(self) -> list[tuple[str, int]]:
        rows = self._conn.execute(
            "SELECT label, COUNT(*) FROM records GROUP BY label "
            "ORDER BY COUNT(*) DESC, label ASC"
        )
        return [(str(label), int(count)) for label, count in rows]

    def rare_labels(self, min_count: int) -> list[tuple[str, int]]:
        rows = self._conn.execute(
            "SELECT label, COUNT(*) FROM records GROUP BY label "
            "HAVING COUNT(*) < ? ORDER BY COUNT(*) ASC, label ASC",
            (min_count,),
        )
        return [(str(label), int(count)) for label, count in rows]

    def conflicts(self) -> list[tuple[str, str, int]]:
        rows = self._conn.execute(
            "SELECT text_key, GROUP_CONCAT(label, char(31)), SUM(c) FROM ("
            "SELECT text_key, label, COUNT(*) AS c FROM records "
            "GROUP BY text_key, label) GROUP BY text_key HAVING COUNT(*) > 1 "
            "ORDER BY SUM(c) DESC, text_key ASC"
        )
        return [(str(key), str(labels), int(count)) for key, labels, count in rows]

    def close(self) -> None:
        self._conn.close()
