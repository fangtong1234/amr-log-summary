import argparse
import io
import subprocess
import sys
import unittest
from pathlib import Path

from amr_summary import parse_status_filter, summarize, timestamp

HEADER = "timestamp,robot_id,status\n"

class SummaryTests(unittest.TestCase):
    def test_sort_and_count_by_robot(self):
        with Path("example.csv").open() as f:
            report = summarize(f, timestamp("2026-12-01T09:30:00Z"))
        self.assertEqual(report["robot-a"], ({"online": 600, "offline": 600, "charging": 600, "error": 0}, "charging"))
        self.assertEqual(report["robot-b"][0]["offline"], 600)

    def test_unknown_last_interval_and_duplicate(self):
        line = "2026-12-01T09:00:00Z,r1,online\n"
        self.assertEqual(summarize(io.StringIO(HEADER + line * 2))["r1"][0]["online"], 0)

    def test_conflicting_same_instant(self):
        data = HEADER + "2026-12-01T09:00:00Z,r1,online\n2026-12-01T10:00:00+01:00,r1,error\n"
        with self.assertRaisesRegex(ValueError, "conflicting"):
            summarize(io.StringIO(data))

    def test_end_before_event(self):
        data = HEADER + "2026-12-01T09:00:00Z,r1,online\n"
        with self.assertRaisesRegex(ValueError, "later"):
            summarize(io.StringIO(data), timestamp("2026-12-01T08:00:00Z"))

    def test_missing_timezone(self):
        with self.assertRaisesRegex(ValueError, "time zone"):
            timestamp("2026-12-01T09:00:00")

    def test_filter_case_and_whitespace(self):
        self.assertEqual(parse_status_filter(" Error, ONLINE "), {"error", "online"})

    def test_filter_rejects_empty(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_status_filter("online,")

    def test_filter_rejects_unknown(self):
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_status_filter("idle")

    def test_filter_cli(self):
        output = subprocess.check_output(
            [sys.executable, "amr_summary.py", "example.csv", "--status", "charging"],
            text=True,
        )
        self.assertIn("robot-a,600,600,0,0,charging", output)
        self.assertNotIn("robot-b", output)

    def test_cli(self):
        output = subprocess.check_output([sys.executable, "amr_summary.py", "example.csv"], text=True)
        self.assertIn("robot-a,600,600,0,0,charging", output)
if __name__ == "__main__":
    unittest.main()
