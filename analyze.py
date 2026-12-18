"""Run two offline SQLite examples using only the Python standard library."""

import csv
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def timestamp(value: str) -> int:
    """Parse an ISO timestamp with an explicit UTC offset and second precision."""
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.utcoffset() is None or dt.microsecond:
        raise ValueError(f"Expected whole seconds and a UTC offset: {value}")
    return int(dt.timestamp())


def load(db: sqlite3.Connection, folder: Path) -> None:
    db.executescript("""
        CREATE TABLE events (
            event_id TEXT PRIMARY KEY NOT NULL,
            host TEXT NOT NULL,
            kind TEXT NOT NULL,
            occurred_at INTEGER NOT NULL,
            received_at INTEGER NOT NULL
        );
        CREATE INDEX by_host_time ON events(host, kind, occurred_at);
        CREATE TABLE packages (
            event_id TEXT PRIMARY KEY NOT NULL,
            host TEXT NOT NULL,
            package TEXT NOT NULL,
            version TEXT NOT NULL,
            observed_digest TEXT,
            approved_digest TEXT
        );
    """)
    with (folder / "events.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            db.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?)", (
                row["event_id"], row["host"], row["kind"],
                timestamp(row["occurred_at"]), timestamp(row["received_at"]),
            ))
    with (folder / "packages.csv").open(encoding="utf-8", newline="") as file:
        db.executemany("""
            INSERT INTO packages VALUES (
                :event_id, :host, :package, :version, :observed_digest, :approved_digest
            )
        """, csv.DictReader(file))


def analyze(db: sqlite3.Connection, window_s: int = 120) -> dict:
    if window_s < 0:
        raise ValueError("Window must be non-negative")
    results = {}
    for name in ("alerts", "packages"):
        sql = (ROOT / "sql" / (name + ".sql")).read_text(encoding="utf-8")
        cursor = db.execute(sql, {"window_s": window_s})
        fields = [column[0] for column in cursor.description]
        results[name] = [dict(zip(fields, row)) for row in cursor]
    return results


def main():
    with closing(sqlite3.connect(":memory:")) as db:
        load(db, ROOT / "examples")
        results = analyze(db)
    for name, rows in results.items():
        print(f"\n{name}")
        for row in rows:
            print("  ".join(f"{key}={value if value is not None else '-'}"
                            for key, value in row.items()))


if __name__ == "__main__":
    main()
