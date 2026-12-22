#!/usr/bin/env python3
"""Unit tests for ci/perf/compare_benchmarks.py."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

PERF_DIR = Path(__file__).resolve().parent
if str(PERF_DIR) not in sys.path:
    sys.path.insert(0, str(PERF_DIR))

import compare_benchmarks as cb


class CompareBenchmarksTest(unittest.TestCase):
    def _write_json(self, path: Path, benchmarks: list, context: dict = None) -> Path:
        payload = {"benchmarks": benchmarks}
        if context is not None:
            payload["context"] = context
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_exact_mann_whitney_u_samples(self) -> None:
        p3 = cb.mann_whitney_u_pvalue([1.0, 2.0, 3.0], [10.0, 11.0, 12.0])
        self.assertIsNotNone(p3)
        self.assertAlmostEqual(p3, 2.0 / 20.0, places=6)

        p5 = cb.mann_whitney_u_pvalue(
            [1.0, 2.0, 3.0, 4.0, 5.0], [10.0, 11.0, 12.0, 13.0, 14.0]
        )
        self.assertIsNotNone(p5)
        self.assertAlmostEqual(p5, 2.0 / 252.0, places=6)
        self.assertLess(p5, 0.01)

        p7 = cb.mann_whitney_u_pvalue(
            [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0],
            [10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0],
        )
        self.assertIsNotNone(p7)
        self.assertAlmostEqual(p7, 2.0 / 3432.0, places=6)

    def test_hodges_lehmann_ci_pct(self) -> None:
        lo3, hi3 = cb.hodges_lehmann_ci_pct([100.0, 101.0, 102.0], [120.0, 121.0, 122.0])
        self.assertIsNone(lo3)
        self.assertIsNone(hi3)

        base = [100.0, 100.0, 100.0, 100.0, 100.0, 100.0, 100.0]
        head = [120.0, 121.0, 122.0, 123.0, 124.0, 125.0, 126.0]
        lo7, hi7 = cb.hodges_lehmann_ci_pct(base, head)
        self.assertIsNotNone(lo7)
        self.assertIsNotNone(hi7)
        self.assertGreaterEqual(lo7, 20.0)
        self.assertLessEqual(hi7, 26.0)
        self.assertLessEqual(lo7, hi7)

    def test_detects_statistically_significant_regression(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base_files = [
                self._write_json(
                    root / f"base_{i}.json",
                    [{"name": "BM_Parse", "real_time": 100.0 + i * 0.5, "time_unit": "ns"}],
                )
                for i in range(7)
            ]
            head_files = [
                self._write_json(
                    root / f"head_{i}.json",
                    [{"name": "BM_Parse", "real_time": 125.0 + i * 0.5, "time_unit": "ns"}],
                )
                for i in range(7)
            ]
            rows = cb.compare_series(cb.load_series(base_files), cb.load_series(head_files))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0].status, "REGRESSION")
            self.assertTrue(rows[0].wall_regressed)
            self.assertFalse(rows[0].det_regressed)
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

    def test_detects_deterministic_counter_and_zero_alloc_contract(self) -> None:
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
                            "peak_rss_bytes": 1000.0,
                        },
                        {
                            "name": "BM_ZeroAlloc",
                            "real_time": 5.0,
                            "time_unit": "ns",
                            "allocs_per_op": 0.0,
                            "zero_alloc_expected": 1.0,
                        },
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
                            "peak_rss_bytes": 1040.0,  # +4% < 5% RSS threshold
                        },
                        {
                            "name": "BM_ZeroAlloc",
                            "real_time": 5.1,
                            "time_unit": "ns",
                            "allocs_per_op": 1.0,
                            "zero_alloc_expected": 1.0,
                        },
                    ],
                )
                for i in range(5)
            ]
            rows = {
                r.name: r
                for r in cb.compare_series(
                    cb.load_series(base_files), cb.load_series(head_files)
                )
            }
            self.assertTrue(rows["BM_Alloc"].det_regressed)
            self.assertFalse(rows["BM_Alloc"].wall_regressed)
            self.assertTrue(any("allocs_per_op" in n for n in rows["BM_Alloc"].det_notes))
            self.assertFalse(any("peak_rss_bytes" in n for n in rows["BM_Alloc"].det_notes))

            self.assertTrue(rows["BM_ZeroAlloc"].det_regressed)
            self.assertTrue(
                any("zero_alloc_expected violated" in n for n in rows["BM_ZeroAlloc"].det_notes)
            )

    def test_p99_regression_and_cpu_time_metric(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base_files = [
                self._write_json(
                    root / f"base_{i}.json",
                    [
                        {
                            "name": "BM_Tail",
                            "real_time": 100.0 + i * 0.1,
                            "cpu_time": 50.0 + i * 0.1,
                            "p99_ns": 200.0 + i * 0.2,
                            "time_unit": "ns",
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
                            "name": "BM_Tail",
                            "real_time": 101.0 + i * 0.1,
                            "cpu_time": 70.0 + i * 0.1,
                            "p99_ns": 280.0 + i * 0.2,
                            "time_unit": "ns",
                        }
                    ],
                )
                for i in range(5)
            ]
            rows_real = cb.compare_series(
                cb.load_series(base_files), cb.load_series(head_files)
            )
            self.assertTrue(rows_real[0].wall_regressed)
            self.assertEqual(rows_real[0].status, "REGRESSION")
            self.assertIsNotNone(rows_real[0].p99_delta_pct)
            self.assertGreater(rows_real[0].p99_delta_pct, 35.0)

            rows_cpu = cb.compare_series(
                cb.load_series(base_files, metric="cpu_time"),
                cb.load_series(head_files, metric="cpu_time"),
            )
            self.assertEqual(rows_cpu[0].status, "REGRESSION")
            self.assertGreater(rows_cpu[0].delta_pct, 35.0)

    def test_two_track_flags_regressed_filter_and_prior_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base_files = [
                self._write_json(
                    root / f"base_{i}.json",
                    [
                        {"name": "BM_Wall/1+a", "real_time": 100.0 + i * 0.1, "time_unit": "ns"},
                        {"name": "BM_Flaky", "real_time": 100.0 + i * 0.1, "time_unit": "ns"},
                        {"name": "BM_Det", "real_time": 100.0, "time_unit": "ns", "allocs_per_op": 1.0},
                    ],
                )
                for i in range(5)
            ]
            head_files = [
                self._write_json(
                    root / f"head_{i}.json",
                    [
                        {"name": "BM_Wall/1+a", "real_time": 130.0 + i * 0.1, "time_unit": "ns"},
                        {"name": "BM_Flaky", "real_time": 125.0 + i * 0.1, "time_unit": "ns"},
                        {"name": "BM_Det", "real_time": 101.0, "time_unit": "ns", "allocs_per_op": 2.0},
                    ],
                )
                for i in range(5)
            ]
            summary_json = root / "summary.json"
            md_out = root / "report.md"
            gh_out = root / "gh_out.txt"

            rc_det = cb.main(
                [
                    "--base",
                    str(root / "base_*.json"),
                    "--head",
                    str(root / "head_*.json"),
                    "--markdown-out",
                    str(md_out),
                    "--json-out",
                    str(summary_json),
                    "--github-output",
                    str(gh_out),
                    "--fail-on-det-regression",
                ]
            )
            self.assertEqual(rc_det, 1)
            gh_text = gh_out.read_text(encoding="utf-8")
            self.assertIn("det_regression_count=1", gh_text)
            self.assertIn("wall_regression_count=2", gh_text)
            self.assertIn(r"regressed_filter=^(BM_Wall/1\+a|BM_Flaky)$", gh_text)

            # Confirmation rerun: BM_Wall/1+a still regressed, BM_Flaky now neutral
            c_base = [
                self._write_json(
                    root / f"cbase_{i}.json",
                    [
                        {"name": "BM_Wall/1+a", "real_time": 100.0 + i * 0.1, "time_unit": "ns"},
                        {"name": "BM_Flaky", "real_time": 100.0 + i * 0.1, "time_unit": "ns"},
                    ],
                )
                for i in range(5)
            ]
            c_head = [
                self._write_json(
                    root / f"chead_{i}.json",
                    [
                        {"name": "BM_Wall/1+a", "real_time": 130.0 + i * 0.1, "time_unit": "ns"},
                        {"name": "BM_Flaky", "real_time": 101.0 + i * 0.1, "time_unit": "ns"},
                    ],
                )
                for i in range(5)
            ]
            reconciled_json = root / "reconciled.json"
            reconciled_gh = root / "reconciled_gh.txt"
            rc_wall = cb.main(
                [
                    "--base",
                    str(c_base[0].parent / "cbase_*.json"),
                    "--head",
                    str(c_head[0].parent / "chead_*.json"),
                    "--prior-summary",
                    str(summary_json),
                    "--markdown-out",
                    str(root / "reconciled.md"),
                    "--json-out",
                    str(reconciled_json),
                    "--github-output",
                    str(reconciled_gh),
                    "--fail-on-wall-regression",
                ]
            )
            self.assertEqual(rc_wall, 1)
            reconciled = json.loads(reconciled_json.read_text(encoding="utf-8"))
            self.assertEqual(reconciled["summary"]["det_regressions"], 1)
            self.assertEqual(reconciled["summary"]["wall_regressions"], 1)
            by_name = {b["name"]: b for b in reconciled["benchmarks"]}
            self.assertEqual(by_name["BM_Flaky"]["status"], "NOISY")
            self.assertEqual(by_name["BM_Flaky"]["reason"], "unconfirmed on rerun")
            self.assertIn("(confirmed on rerun)", by_name["BM_Wall/1+a"]["reason"])
            self.assertEqual(by_name["BM_Det"]["status"], "REGRESSION")

    def test_validate_schema_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            valid = self._write_json(
                root / "valid.json",
                [{"name": "BM_Ok", "real_time": 1.5, "time_unit": "ns"}],
                context={"num_cpus": 4, "layer": "L1"},
            )
            invalid = self._write_json(
                root / "invalid.json",
                [{"name": "", "real_time": -3.0, "time_unit": "invalid_unit"}],
                context={"layer": "L99"},
            )
            self.assertEqual(cb.main(["--validate-schema", str(valid)]), 0)
            self.assertEqual(cb.main(["--validate-schema", str(invalid)]), 1)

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
