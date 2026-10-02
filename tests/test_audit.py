import unittest
from pathlib import Path

from labelaudit.audit import RecordError, build_report, format_text, normalize_text, parse_record
from labelaudit.store import SqliteStore


class NormalizeTextTest(unittest.TestCase):
    def test_collapses_case_and_spaces(self):
        self.assertEqual(normalize_text("  Reset   Password "), "reset password")


class ParseRecordTest(unittest.TestCase):
    def test_rejects_missing_label(self):
        with self.assertRaises(RecordError):
            parse_record({"text": "hello"}, 3)


class StoreAuditTest(unittest.TestCase):
    def setUp(self):
        self.store = SqliteStore()
        self.store.add_many([
            parse_record({"text": "Reset password", "label": "account"}, 1),
            parse_record({"text": "reset   password", "label": "billing"}, 2),
            parse_record({"text": "Refund request", "label": "billing"}, 3),
        ])

    def tearDown(self):
        self.store.close()

    def test_rare_labels(self):
        self.assertEqual(self.store.rare_labels(2), [("account", 1)])

    def test_conflicting_duplicates(self):
        conflicts = self.store.conflicts()
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0][0], "reset password")
        self.assertEqual(set(conflicts[0][1].split("\x1f")), {"account", "billing"})


class ReportTest(unittest.TestCase):
    def test_text_report_mentions_conflict(self):
        store = SqliteStore()
        try:
            store.add_many([
                parse_record({"text": "Same", "label": "a"}, 1),
                parse_record({"text": "same", "label": "b"}, 2),
            ])
            report = build_report(Path("train.jsonl"), store, 5)
            text = format_text(report)
        finally:
            store.close()
        self.assertIn("Conflicting duplicates: 1", text)
        self.assertIn("same", text)


if __name__ == "__main__":
    unittest.main()
