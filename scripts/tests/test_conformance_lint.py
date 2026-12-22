"""Unit tests for scripts/conformance_lint.py (especially check_perf)."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = SCRIPTS_DIR.parent

spec = importlib.util.spec_from_file_location(
    "conformance_lint", SCRIPTS_DIR / "conformance_lint.py"
)
cl = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cl
spec.loader.exec_module(cl)


def _make_valid_perf_repo(root: Path) -> None:
    (root / "benchmarks").mkdir(parents=True)
    (root / "src").mkdir(parents=True)
    (root / "src" / "core.cpp").write_text("int f() { return 1; }\n", encoding="utf-8")
    (root / "CMakeLists.txt").write_text(
        "option(DEMO_BUILD_BENCHMARKS \"Build benchmarks\" OFF)\n", encoding="utf-8"
    )
    wf = root / ".github" / "workflows" / "performance-regression.yml"
    wf.parent.mkdir(parents=True)
    wf.write_text(
        "name: Performance Regression\n"
        "on:\n"
        "  pull_request:\n"
        "    branches: [main]\n"
        "    paths:\n"
        "      - 'include/**'\n"
        "      - 'src/**'\n"
        "jobs:\n"
        "  perf:\n"
        "    uses: kcenon/common_system/.github/workflows/reusable-perf-regression.yml@main\n"
        "    with:\n"
        "      repetitions: 7\n",
        encoding="utf-8",
    )
    (root / "docs" / "performance").mkdir(parents=True)
    (root / "docs" / "BENCHMARKS.md").write_text("# Benchmarks\n", encoding="utf-8")
    (root / "docs" / "performance" / "BASELINE.md").write_text("# Baseline\n", encoding="utf-8")
    (root / "docs" / "performance" / "BASELINE.kr.md").write_text("# 베이스라인\n", encoding="utf-8")


class ConformanceLintPerfTests(unittest.TestCase):
    def test_common_system_repo_passes_conformance(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            rc = cl.main(["--root", str(REPO_ROOT)])
        self.assertEqual(rc, 0)

    def test_valid_synthetic_repo_passes_perf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_valid_perf_repo(root)
            res = cl.check_perf(str(root))
            self.assertTrue(res.ok, res.detail)

    def test_missing_benchmarks_dir_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_valid_perf_repo(root)
            (root / "benchmarks").rmdir()
            res = cl.check_perf(str(root))
            self.assertFalse(res.ok)
            self.assertIn("missing benchmark directory", res.detail)

    def test_missing_cmake_option_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_valid_perf_repo(root)
            (root / "CMakeLists.txt").write_text("project(demo)\n", encoding="utf-8")
            res = cl.check_perf(str(root))
            self.assertFalse(res.ok)
            self.assertIn("missing CMake benchmark toggle", res.detail)

            (root / "cmake").mkdir()
            (root / "cmake" / "targets.cmake").write_text(
                'option(BUILD_BENCHMARKS "Build benchmarks" OFF)\n', encoding="utf-8"
            )
            self.assertTrue(cl.check_perf(str(root)).ok)

    def test_low_repetitions_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_valid_perf_repo(root)
            wf = root / ".github" / "workflows" / "performance-regression.yml"
            wf.write_text(
                wf.read_text(encoding="utf-8").replace("repetitions: 7", "repetitions: 3"),
                encoding="utf-8",
            )
            res = cl.check_perf(str(root))
            self.assertFalse(res.ok)
            self.assertIn("repetitions (3) < 5", res.detail)

    def test_paths_omitting_src_rejected_when_src_has_sources(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_valid_perf_repo(root)
            wf = root / ".github" / "workflows" / "performance-regression.yml"
            wf.write_text(
                wf.read_text(encoding="utf-8").replace("      - 'src/**'\n", ""),
                encoding="utf-8",
            )
            res = cl.check_perf(str(root))
            self.assertFalse(res.ok)
            self.assertIn("omits 'src/**'", res.detail)

    def test_missing_korean_baseline_doc_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_valid_perf_repo(root)
            (root / "docs" / "performance" / "BASELINE.kr.md").unlink()
            res = cl.check_perf(str(root))
            self.assertFalse(res.ok)
            self.assertIn("BASELINE.kr.md", res.detail)

    def test_invalid_canonical_baseline_json_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_valid_perf_repo(root)
            bad = root / "docs" / "performance" / "baseline.ubuntu-24.04.json"
            bad.write_text(json.dumps({"benchmarks": []}), encoding="utf-8")
            res = cl.check_perf(str(root))
            self.assertFalse(res.ok)
            self.assertIn("baseline.ubuntu-24.04.json", res.detail)

            bad.write_text(
                json.dumps({"benchmarks": [{"name": "BM_X", "real_time": 1.0}]}),
                encoding="utf-8",
            )
            self.assertTrue(cl.check_perf(str(root)).ok)

    def test_cli_only_and_skip_perf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_valid_perf_repo(root)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cl.main(["--root", str(root), "--only", "perf"]), 0)
            (root / "benchmarks").rmdir()
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cl.main(["--root", str(root), "--only", "perf"]), 1)
                self.assertEqual(cl.main(["--root", str(REPO_ROOT), "--skip", "perf"]), 0)


if __name__ == "__main__":
    unittest.main()
