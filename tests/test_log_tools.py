from datetime import datetime
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "t18d-8255-debug/scripts"))
from log_coverage import timestamp, assess, check_display, survey
from log_inventory import inventory
from log_extract import extract
from log_coverage import survey
from editor_line_locator import locate, locate_many


class DisplayAccessTest(unittest.TestCase):
    def setUp(self):
        self.base = ROOT / 'tests' / ('.scratch-' + uuid.uuid4().hex)
        self.base.mkdir()
        self.addCleanup(shutil.rmtree, self.base)
        self.panel = self.base / 'Display_Log_01'
        self.child = self.panel / 'boot'
        self.child.mkdir(parents=True)
        self.log = self.child / 'panel.txt'
        self.log.write_bytes(b'2026-01-01 00:00:00 private')

    def test_direct_and_nested_root_never_walk_without_permission(self):
        with patch('log_inventory.os.walk') as walk, patch.object(Path, 'open') as opened:
            for root in (self.panel, self.child):
                self.assertEqual(inventory(root)['files'], [{'path': '.', 'status': 'awaiting_permission'}])
            walk.assert_not_called()
            opened.assert_not_called()

    def test_parent_hides_children(self):
        self.assertEqual(inventory(self.base)['files'],
                         [{'path': self.panel.name, 'status': 'awaiting_permission'}])

    def test_readers_require_consent(self):
        t = datetime(2026, 1, 1)
        for read in (lambda: locate(self.log, line=1), lambda: locate_many(self.log, ['private']),
                     lambda: survey(self.log), lambda: list(extract(self.log, t, t))):
            with self.assertRaisesRegex(ValueError, 'explicit permission'):
                read()

    def test_explicit_consent_allows_reading(self):
        t = datetime(2026, 1, 1)
        for root in (self.base, self.panel, self.child):
            self.assertEqual(inventory(root, True)['files'][0]['path'], self.log.relative_to(root).as_posix())
        self.assertEqual(survey(self.log, allow_display=True)['timestamp_count'], 1)
        self.assertEqual(list(extract(self.log, t, t, allow_display=True))[0]['editor_line'], 1)
        self.assertEqual(locate(self.log, line=1, allow_display=True)['matches'][0]['editor_line'], 1)
        self.assertTrue(locate_many(self.log, ['private'], allow_display=True)['queries']['private']['matches'])


class EvidenceTest(unittest.TestCase):
    def test_batch_and_window_use_same_physical_lines(self):
        base = ROOT / 'tests' / ('.scratch-' + uuid.uuid4().hex)
        base.mkdir()
        self.addCleanup(shutil.rmtree, base)
        log = base / 'mixed.log'
        log.write_bytes(b'2026-01-01 12:00:00 alpha\r\ncontinued\r'
                        b'2026-01-01 12:00:01 beta\n2026-01-01 12:05:00 alpha\n')
        report = survey(log)
        self.assertEqual(report['coverage'], 'unknown')
        self.assertEqual(report['segments'][1]['boundary_reason'], 'sparse_observations')
        rows = list(extract(log, datetime(2026, 1, 1, 12), datetime(2026, 1, 1, 12, 0, 1)))
        self.assertEqual([row['editor_line'] for row in rows], [1, 2, 3])
        self.assertTrue(rows[1]['continuation_candidate'])
        queries = locate_many(log, ['alpha', 'beta', 'absent'], max_hits=1)['queries']
        self.assertTrue(queries['alpha']['more_matches'])
        self.assertEqual(queries['beta']['matches'][0]['editor_line'], rows[-1]['editor_line'])
        self.assertEqual(queries['absent']['matches'], [])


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
