"""Count and check four Cyber Polygon JSONL exports. Print aggregates only."""
import argparse
import json
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile

EXPORTS = {
    "Scenario_Free_Artifacts.zip": {
        "telemetry/data/cyberpolygon-ferrumfox-ids.json": ("IDS", "timestamp"),
        "telemetry/data/cyberpolygon-ferrumfox-win.json": ("Windows", "@timestamp"),
    },
    "Step01.zip": {
        "Step01/telemetry/data/cyberpolygon-2021-nsm-01.json": ("NSM", "event_utc_time"),
        "Step01/telemetry/data/cyberpolygon-2021-esm-01.json": ("ESM", "event_utc_time"),
    },
}


def time_status(value):
    """Distinguish an explicit offset from an undocumented local time."""
    if not isinstance(value, str) or not value.strip():
        return "missing"
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return "invalid"
    return "naive" if dt.utcoffset() is None else "aware"


def rows(stream, source, field):
    for line in stream:
        if not line.strip():
            continue
        try:
            event = json.loads(line)
            payload = event["_source"]
            if not isinstance(payload, dict):
                raise TypeError
        except (ValueError, KeyError, TypeError):
            yield source, None, "malformed"
            continue
        key = event.get("_id")
        yield source, key if isinstance(key, str) and key else None, time_status(payload.get(field))


def profile(folder: Path):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE stats (source TEXT, event_id TEXT, status TEXT)")
        for archive, members in EXPORTS.items():
            with ZipFile(folder / archive) as package:
                for path, (name, field) in members.items():
                    with package.open(path) as stream:
                        db.executemany("INSERT INTO stats VALUES (?, ?, ?)", rows(stream, name, field))
        return db.execute("""
            SELECT source, COUNT(*), COUNT(DISTINCT event_id),
                   SUM(status = 'aware'), SUM(status = 'naive'),
                   SUM(status IN ('missing', 'invalid', 'malformed'))
            FROM stats GROUP BY source ORDER BY source
        """).fetchall()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="directory with the two original ZIP archives")
    args = parser.parse_args()
    print("source,rows,distinct_ids,offset_explicit,offset_absent,unusable")
    for record in profile(args.folder):
        print(*record, sep=",")
