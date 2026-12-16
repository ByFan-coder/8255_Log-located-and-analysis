import importlib
from datetime import datetime
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "t18d-8255-debug/scripts"))
from log_coverage import timestamp, assess, check_display
from log_inventory import inventory
from log_extract import extract

class LogToolsTest(unittest.TestCase):
    def test_timestamp_parser(self):
        self.assertEqual(timestamp("2026-01-01 12:00:00+00:00"), datetime.fromisoformat("2026-01-01T12:00:00+00:00"))
        self.assertIsNone(timestamp("1970-99-99 12:00:00"))
        self.assertIsNone(timestamp("12:00:00"))
    def test_unknown_coverage(self):
        result = assess({"segments": []}, datetime(2026, 1, 1))
        self.assertEqual(result["coverage"], "unknown")
        self.assertEqual(result["candidate_segments"], [])
    def test_display_permission(self):
        with self.assertRaises(ValueError):
            check_display("display_log/file", False)
        check_display("display_log/file", True)
    def test_invalid_window(self):
        with self.assertRaises(ValueError):
            list(extract("unused", datetime(2026, 1, 2), datetime(2026, 1, 1)))
    def test_inventory_missing(self):
        with self.assertRaises(FileNotFoundError):
            inventory(ROOT / "nonexistent-directory-for-test")
