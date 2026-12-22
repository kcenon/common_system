#!/usr/bin/env python3
"""Unit tests for ci/perf/sync_baseline_doc.py."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

PERF_DIR = Path(__file__).resolve().parent
if str(PERF_DIR) not in sys.path:
    sys.path.insert(0, str(PERF_DIR))

import sync_baseline_doc as sbd


class SyncBaselineDocTest(unittest.TestCase):
    def _sample_json(self) -> dict:
        return {
            "schema_version": 1,
            "context": {
                "date": "2026-12-22T00:00:00+00:00",
                "git_sha": "abc1234",
                "runner": "ubuntu-24.04",
                "compiler": "g++",
                "compiler_version": "13.3.0",
                "build_flags": "-O3 -DNDEBUG -fno-lto",
                "num_cpus": 4,
                "layer": "L1",
            },
            "benchmarks": [
                {
                    "name": "BM_ResultOkCreation",
                    "real_time": 1.5,
                    "cpu_time": 1.4,
                    "time_unit": "ns",
                    "allocs_per_op": 0.0,
                    "bytes_per_op": 0.0,
                    "items_per_second": 500000000.0,
                }
            ],
        }

    def test_update_and_check_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            json_path = root / "baseline.json"
            json_path.write_text(json.dumps(self._sample_json()), encoding="utf-8")

            en_doc = root / "BASELINE.md"
            kr_doc = root / "BASELINE.kr.md"
            en_doc.write_text(
                "# Baseline\n\n<!-- PERF-BASELINE-START -->\nstale\n<!-- PERF-BASELINE-END -->\n",
                encoding="utf-8",
            )
            kr_doc.write_text(
                "# 베이스라인\n\n<!-- PERF-BASELINE-START -->\nstale\n<!-- PERF-BASELINE-END -->\n",
                encoding="utf-8",
            )

            # Check detects drift before update
            self.assertEqual(
                sbd.main(
                    ["--json", str(json_path), "--en", str(en_doc), "--kr", str(kr_doc), "--check"]
                ),
                1,
            )

            # Update syncs both files
            self.assertEqual(
                sbd.main(
                    ["--json", str(json_path), "--en", str(en_doc), "--kr", str(kr_doc), "--update"]
                ),
                0,
            )

            # Check passes after update
            self.assertEqual(
                sbd.main(
                    ["--json", str(json_path), "--en", str(en_doc), "--kr", str(kr_doc), "--check"]
                ),
                0,
            )
            en_text = en_doc.read_text(encoding="utf-8")
            kr_text = kr_doc.read_text(encoding="utf-8")
            self.assertIn("`BM_ResultOkCreation`", en_text)
            self.assertIn("`g++ 13.3.0`", en_text)
            self.assertIn("`BM_ResultOkCreation`", kr_text)
            self.assertIn("할당/연산", kr_text)

    def test_missing_markers_and_invalid_schema_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            json_path = root / "baseline.json"
            json_path.write_text(json.dumps(self._sample_json()), encoding="utf-8")

            bad_doc = root / "NO_MARKERS.md"
            bad_doc.write_text("# No markers here\n", encoding="utf-8")
            self.assertEqual(
                sbd.main(["--json", str(json_path), "--en", str(bad_doc), "--check"]),
                1,
            )

            bad_json = root / "bad.json"
            bad_json.write_text(json.dumps({"benchmarks": [{"name": "", "real_time": -1}]}), encoding="utf-8")
            self.assertEqual(
                sbd.main(["--json", str(bad_json), "--validate-only"]),
                1,
            )


if __name__ == "__main__":
    unittest.main()
