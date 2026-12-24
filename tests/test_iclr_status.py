"""Regression tests for score-only ICLR records and README presentation."""
import json
import unittest
from pathlib import Path

from scripts.build_readme import display_status
from scripts.collect_papers import merge_live_iclr


class ICLRStatusTests(unittest.TestCase):
    def test_live_snapshot_is_not_a_decision(self):
        raw = json.loads((Path(__file__).resolve().parents[1] / "data/top20_raw.json").read_text())
        for phase in ("author rebuttal and public discussion", "post-decision public record"):
            records = {}
            merge_live_iclr(records, raw, "2026-12-23T14:05:06+08:00", phase)
            self.assertTrue(records)
            for record in records.values():
                self.assertEqual(record["status"], "Public review snapshot")
                self.assertEqual(display_status(record), "Public review snapshot")
                self.assertEqual(record["score_phase"], phase)
                self.assertTrue(record["ratings"])

    def test_legacy_score_only_record(self):
        paper = {"source_id": "ICLR-2027-live-reviews", "venue": "ICLR",
                 "year": 2027, "status": "Under review"}
        self.assertEqual(display_status(paper), "Public review snapshot")

    def test_explicit_presentation_is_not_overridden(self):
        for status in ("Oral", "Poster"):
            paper = {"source_id": "ICLR-2027-live-reviews", "venue": "ICLR",
                     "year": 2027, "status": status}
            self.assertEqual(display_status(paper), status)

    def test_archive_display_is_unchanged(self):
        self.assertEqual(display_status({"venue": "ICLR", "year": 2026, "status": "Oral"}), "Oral")
        self.assertEqual(display_status({"venue": "ICML", "year": 2025, "status": "Main"}), "")


if __name__ == "__main__":
    unittest.main()
