'''SQLite persistence for probe summaries.'''

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Mapping

SCHEMA = '''
CREATE TABLE IF NOT EXISTS probes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    endpoint TEXT NOT NULL,
    method TEXT NOT NULL,
    sampled_at TEXT NOT NULL,
    ok INTEGER NOT NULL,
    p50_ms REAL,
    p95_ms REAL,
    block INTEGER,
    error TEXT
);
CREATE INDEX IF NOT EXISTS idx_probes_endpoint ON probes(endpoint);
'''


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.executescript(SCHEMA)
    return connection


def record_results(
    connection: sqlite3.Connection,
    method: str,
    results: Iterable[Mapping[str, object]],
) -> None:
    sampled_at = datetime.now(timezone.utc).isoformat(timespec='seconds')
    rows = [
        (
            item['endpoint'],
            method,
            sampled_at,
            item['ok'],
            item['p50_ms'],
            item['p95_ms'],
            item['block'],
            item['error'],
        )
        for item in results
    ]
    connection.executemany(
        'INSERT INTO probes (endpoint, method, sampled_at, ok, p50_ms, p95_ms, block, error)'
        ' VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
        rows,
    )
    connection.commit()


def recent_results(connection: sqlite3.Connection, limit: int = 20) -> list[dict[str, object]]:
    cursor = connection.execute(
        'SELECT endpoint, method, sampled_at, ok, p50_ms, p95_ms, block, error'
        ' FROM probes ORDER BY id DESC LIMIT ?',
        (limit,),
    )
    return [dict(row) for row in cursor.fetchall()]
