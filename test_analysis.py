import io
import sqlite3
import unittest

from analyze import ROOT, analyze, load, timestamp
from profile_exports import rows, time_status


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        load(self.db, ROOT / "examples")

    def test_offsets(self):
        self.assertEqual(timestamp("2026-03-12T12:00:00+03:00"),
                         timestamp("2026-03-12T09:00:00Z"))
        with self.assertRaises(ValueError):
            timestamp("2026-03-12T09:00:00")

    def test_time_quality(self):
        self.assertEqual(time_status(None), "missing")
        self.assertEqual(time_status("2026-03-12T09:00:00"), "naive")
        self.assertEqual(time_status("2026-03-12T09:00:00.123+0000"), "aware")
        self.assertEqual(time_status("not a date"), "invalid")

    def test_bad_rows_do_not_stop_the_import(self):
        source = io.BytesIO(b'bad\n{"_source": {}, "_id": "one"}\n')
        self.assertEqual(list(rows(source, "demo", "time")),
                         [("demo", None, "malformed"), ("demo", "one", "missing")])

    def test_event_time_and_delivery_delay(self):
        first, second = analyze(self.db)["alerts"]
        self.assertEqual((first["login_id"], first["gap_s"], first["delay_s"]),
                         ("W01", 45, 135))
        self.assertIsNone(second["login_id"])

    def test_window_boundaries(self):
        self.assertIsNone(analyze(self.db, 44)["alerts"][0]["login_id"])
        self.assertEqual(analyze(self.db, 45)["alerts"][0]["login_id"], "W01")

    def test_nearest_login_same_host(self):
        self.db.execute("""INSERT INTO events
            SELECT 'W05', 'lab-a', 'login', occurred_at - 7, received_at
            FROM events WHERE event_id = 'I01'""")
        self.assertEqual(analyze(self.db)["alerts"][0]["login_id"], "W05")

    def test_no_reference_is_not_a_match(self):
        result = analyze(self.db)["packages"]
        self.assertEqual([r["status"] for r in result], ["match", "mismatch", "no_reference"])


if __name__ == "__main__":
    unittest.main()
