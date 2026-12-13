#!/usr/bin/env python3
"""Unit tests for tools/soak/soak_harness.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import soak_harness as sh


class SoakHarnessUnitTests(unittest.TestCase):
    def test_linear_slope_per_hour(self) -> None:
        # 1.0 MB increase over 1800 seconds == 2.0 MB/hour
        slope = sh.linear_slope_per_hour([0.0, 900.0, 1800.0], [10.0, 10.5, 11.0])
        self.assertIsNotNone(slope)
        self.assertAlmostEqual(slope, 2.0, places=5)

    def test_diagnostic_rss_warning_is_non_fatal(self) -> None:
        cfg = sh.merge_config(None)
        samples = [
            sh.Sample(at=10.0, rss_mb=20.0, rss_anon_mb=20.0, fds=10, threads=2, close_wait=0),
            sh.Sample(at=70.0, rss_mb=120.0, rss_anon_mb=120.0, fds=10, threads=2, close_wait=0),
        ]
        summary = sh.judge_samples(
            samples=samples,
            config=cfg,
            ran_seconds=120.0,
            warmup_seconds=5.0,
            target_exit=0,
            target_exited_early=False,
            workload_exit=None,
        )
        self.assertEqual(summary["status"], "diagnostic")
        self.assertEqual(summary["violations"], [])
        self.assertTrue(len(summary["warnings"]) >= 1)

    def test_full_run_rss_exceeded_is_fatal(self) -> None:
        cfg = sh.merge_config(None)
        cfg["duration_seconds"] = 100
        samples = [
            sh.Sample(at=10.0, rss_mb=20.0, rss_anon_mb=20.0, fds=10, threads=2, close_wait=0),
            sh.Sample(at=100.0, rss_mb=120.0, rss_anon_mb=120.0, fds=10, threads=2, close_wait=0),
        ]
        summary = sh.judge_samples(
            samples=samples,
            config=cfg,
            ran_seconds=100.0,
            warmup_seconds=5.0,
            target_exit=0,
            target_exited_early=False,
            workload_exit=None,
        )
        self.assertEqual(summary["status"], "failed")
        self.assertTrue(any("rss_growth" in v for v in summary["violations"]))

    def test_diagnostic_fd_leak_is_fatal(self) -> None:
        cfg = sh.merge_config(None)
        samples = [
            sh.Sample(at=10.0, rss_mb=20.0, rss_anon_mb=20.0, fds=10, threads=2, close_wait=0),
            sh.Sample(at=70.0, rss_mb=20.0, rss_anon_mb=20.0, fds=40, threads=2, close_wait=0),
        ]
        summary = sh.judge_samples(
            samples=samples,
            config=cfg,
            ran_seconds=120.0,
            warmup_seconds=5.0,
            target_exit=0,
            target_exited_early=False,
            workload_exit=None,
        )
        self.assertEqual(summary["status"], "failed")
        self.assertTrue(any("fd_growth" in v for v in summary["violations"]))

    def test_end_to_end_live_process(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "out"
            rc = sh.main(
                [
                    "--target-cmd",
                    f"{sys.executable} -c 'import signal, time; signal.signal(signal.SIGTERM, lambda *_: exit(0)); time.sleep(30)'",
                    "--output",
                    str(out_dir),
                    "--duration",
                    "2.0",
                    "--warmup",
                    "0.2",
                    "--sample-interval",
                    "0.5",
                    "--startup-delay",
                    "0.2",
                ]
            )
            self.assertEqual(rc, 3)  # diagnostic pass
            summary = json.loads((out_dir / "soak-summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["status"], "diagnostic")
            self.assertGreaterEqual(summary["samples"], 2)
            self.assertTrue((out_dir / "samples.csv").exists())

    def test_sample_process_aggregates_child_tree_memory(self) -> None:
        import os
        import signal
        import subprocess
        import time

        child_code = (
            "import time; "
            "buf = bytearray(32 * 1024 * 1024); "
            "buf[0::4096] = b'x' * (len(buf) // 4096); "
            "time.sleep(10)"
        )
        wrapper = subprocess.Popen(
            ["/bin/sh", "-c", f'"{sys.executable}" -c "{child_code}"; true'],
            start_new_session=True,
        )
        try:
            sample = None
            for _ in range(20):
                pids = sh.collect_process_tree(wrapper.pid)
                if len(pids) >= 2:
                    sample = sh.sample_process(wrapper.pid, 0.5)
                    if sample is not None and sample.rss_mb >= 25.0:
                        break
                time.sleep(0.15)
            self.assertIsNotNone(sample)
            assert sample is not None
            self.assertGreaterEqual(
                sample.rss_mb,
                25.0,
                f"Expected aggregated tree RSS >= 25 MB, got {sample.rss_mb:.2f} MB",
            )
        finally:
            try:
                os.killpg(wrapper.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                wrapper.wait(timeout=3)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(wrapper.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                wrapper.wait(timeout=3)


if __name__ == "__main__":
    unittest.main()
