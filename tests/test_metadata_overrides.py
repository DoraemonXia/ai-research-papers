"""Ensure verified links and summaries survive cached catalogue refreshes."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import collect_papers as collector

ROOT = Path(__file__).resolve().parents[1]


class MetadataOverrideTests(unittest.TestCase):
    def test_overrides_are_idempotent_and_metadata_only(self):
        records = {
            "COLM-2026-demo": {
                "url": "https://openreview.net/forum?id=demo",
                "summary": "Missing",
                "status": "Accept",
                "ratings": [4, 3],
                "native_id": "demo",
            },
            "other": {"url": "https://example.com", "summary": "Unchanged"},
        }
        expected = copy.deepcopy(records)
        expected["COLM-2026-demo"].update(
            url="https://proceedings.colm.cc/demo", summary="Verified summary."
        )
        with patch.object(collector, "LINK_OVERRIDES", {"COLM-2026-demo": "https://proceedings.colm.cc/demo"}), \
             patch.object(collector, "SUMMARY_OVERRIDES", {"COLM-2026-demo": "Verified summary."}):
            collector.apply_metadata_overrides(records)
            self.assertEqual(records, expected)
            collector.apply_metadata_overrides(records)
            self.assertEqual(records, expected)

    def test_cached_refresh_applies_all_colm_overrides(self):
        catalog = json.loads((ROOT / "data/papers.json").read_text(encoding="utf-8"))
        colm_ids = {key for key in collector.SUMMARY_OVERRIDES if key.startswith("COLM-2026-")}
        self.assertEqual(len(colm_ids), 15)
        # Simulate older cached records with the previous OpenReview links and missing summaries.
        expected = {record["id"]: copy.deepcopy(record) for record in catalog["papers"]}
        for record in catalog["papers"]:
            if record["id"] in colm_ids:
                record["url"] = f"https://openreview.net/forum?id={record['native_id']}"
                record["summary"] = "Summary unavailable in the public source record."
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp)
            catalogue_path = data_dir / "papers.json"
            catalogue_path.write_text(json.dumps(catalog), encoding="utf-8")
            # No new upstream data or live snapshot; preserve all existing records.
            with patch.multiple(collector, DATA_DIR=data_dir, CATALOG_PATH=catalogue_path,
                                SOURCE_STATE_PATH=data_dir / "source_state.json",
                                TOP20_PATH=data_dir / "top20_raw.json",
                                REVIEW_HISTORY_PATH=data_dir / "review_score_history.json"), \
                 patch.object(collector, "source_fingerprint", return_value=(None, "404", None)):
                for _ in range(2):
                    collector.main()
                    actual = json.loads(catalogue_path.read_text(encoding="utf-8"))
                    self.assertEqual({r["id"]: r for r in actual["papers"]}, expected)


if __name__ == "__main__":
    unittest.main()
