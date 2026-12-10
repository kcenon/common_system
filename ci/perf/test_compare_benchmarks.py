#!/usr/bin/env python3
"""Unit tests for ci/perf/compare_benchmarks.py."""

import json
import tempfile
import unittest
from pathlib import Path

import compare_benchmarks as cb


class CompareBenchmarksTest(unittest.TestCase):
    def _write_json(self, path: Path, benchmarks: list) -> Path:
        path.write_text(json.dumps({"benchmarks": benchmarks}), encoding="utf-8")
        return path

    def test_detects_statistically_significant_regression(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base_files = [
                self._write_json(
                    root / f"base_{i}.json",
                    [{"name": "BM_Parse", "real_time": 100.0 + i * 0.5, "time_unit": "ns"}],
                )
                for i in range(5)
            ]
            head_files = [
                self._write_json(
                    root / f"head_{i}.json",
                    [{"name": "BM_Parse", "real_time": 125.0 + i * 0.5, "time_unit": "ns"}],
                )
                for i in range(5)
            ]
            rows = cb.compare_series(cb.load_series(base_files), cb.load_series(head_files))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0].status, "REGRESSION")
            self.assertGreater(rows[0].delta_pct, 20.0)
            self.assertIsNotNone(rows[0].p_value)
            self.assertLess(rows[0].p_value, 0.05)

    def test_flags_high_variance_as_noisy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base_vals = [100.0, 150.0, 80.0, 140.0, 90.0]
            head_vals = [110.0, 165.0, 95.0, 155.0, 105.0]
            base_files = [
                self._write_json(
                    root / f"base_{i}.json",
                    [{"name": "BM_Noisy", "real_time": v, "time_unit": "ns"}],
                )
                for i, v in enumerate(base_vals)
            ]
            head_files = [
                self._write_json(
                    root / f"head_{i}.json",
                    [{"name": "BM_Noisy", "real_time": v, "time_unit": "ns"}],
                )
                for i, v in enumerate(head_vals)
            ]
            rows = cb.compare_series(cb.load_series(base_files), cb.load_series(head_files))
            self.assertEqual(rows[0].status, "NOISY")

    def test_detects_improvement_and_unit_conversion(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base_files = [
                self._write_json(
                    root / f"base_{i}.json",
                    [{"name": "BM_Fast", "real_time": 2.0 + i * 0.01, "time_unit": "us"}],
                )
                for i in range(5)
            ]
            head_files = [
                self._write_json(
                    root / f"head_{i}.json",
                    [{"name": "BM_Fast", "real_time": 1500.0 + i * 5.0, "time_unit": "ns"}],
                )
                for i in range(5)
            ]
            rows = cb.compare_series(cb.load_series(base_files), cb.load_series(head_files))
            self.assertEqual(rows[0].status, "IMPROVEMENT")
            self.assertLess(rows[0].delta_pct, -20.0)

    def test_detects_deterministic_counter_regression(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base_files = [
                self._write_json(
                    root / f"base_{i}.json",
                    [
                        {
                            "name": "BM_Alloc",
                            "real_time": 100.0,
                            "time_unit": "ns",
                            "allocs_per_op": 10.0,
                        }
                    ],
                )
                for i in range(5)
            ]
            head_files = [
                self._write_json(
                    root / f"head_{i}.json",
                    [
                        {
                            "name": "BM_Alloc",
                            "real_time": 101.0,
                            "time_unit": "ns",
                            "allocs_per_op": 12.0,
                        }
                    ],
                )
                for i in range(5)
            ]
            rows = cb.compare_series(cb.load_series(base_files), cb.load_series(head_files))
            self.assertEqual(rows[0].status, "REGRESSION")
            self.assertTrue(any("allocs_per_op" in n for n in rows[0].det_notes))

    def test_merge_json_and_cli_soft_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            f1 = self._write_json(root / "a.json", [{"name": "BM_A", "real_time": 10.0}])
            f2 = self._write_json(root / "b.json", [{"name": "BM_B", "real_time": 20.0}])
            merged = root / "merged.json"
            self.assertEqual(cb.main(["--merge-json", str(merged), str(f1), str(f2)]), 0)
            data = json.loads(merged.read_text(encoding="utf-8"))
            self.assertEqual(len(data["benchmarks"]), 2)

            md_out = root / "report.md"
            gh_out = root / "gh_out.txt"
            rc = cb.main(
                [
                    "--base",
                    str(merged),
                    "--head",
                    str(merged),
                    "--markdown-out",
                    str(md_out),
                    "--github-output",
                    str(gh_out),
                ]
            )
            self.assertEqual(rc, 0)
            self.assertIn(cb.STICKY_MARKER, md_out.read_text(encoding="utf-8"))
            self.assertIn("regression_count=0", gh_out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
