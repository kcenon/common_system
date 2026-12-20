"""Unit tests for tools/doc-audit checkers."""

from __future__ import annotations

from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class DocAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pkg_dir = Path(tempfile.mkdtemp())
        shutil.copytree(ROOT / "tools/doc-audit", cls.pkg_dir / "doc_audit")
        if str(cls.pkg_dir) not in sys.path:
            sys.path.insert(0, str(cls.pkg_dir))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.pkg_dir, ignore_errors=True)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)
        (self.repo / "docs").mkdir()

    def test_inline_cpp_lambda_not_treated_as_broken_link(self):
        from doc_audit.checker_links import check_links

        (self.repo / "docs/CPP20_CONCEPTS.md").write_text(
            "Example: `[](int x) { return x > 0; }` inline code.\n",
            encoding="utf-8",
        )
        res = check_links(self.repo / "docs")
        self.assertEqual(res.critical_count, 0)

    def test_diagram_checker_flags_mermaid_conflict_and_orphan_svg(self):
        from doc_audit.checker_diagrams import check_diagrams

        (self.repo / "README.md").write_text("# Demo\n", encoding="utf-8")
        (self.repo / "docs/ARCH.md").write_text(
            "Title\n=======\n\n"
            "```mermaid\ngraph TD\n  A-->B\n```\n"
            "![missing](assets/diagrams/missing.svg)\n"
            "<<<<<<< HEAD\nold\n=======\nnew\n>>>>>>> origin/main\n",
            encoding="utf-8",
        )
        (self.repo / "docs/assets/diagrams").mkdir(parents=True)
        (self.repo / "docs/assets/diagrams/orphan.svg").write_text("<svg/>", encoding="utf-8")
        res = check_diagrams(self.repo)
        msgs = [f.message for f in res.findings]
        self.assertTrue(any("Mermaid" in m for m in msgs))
        self.assertTrue(any("Broken local SVG" in m for m in msgs))
        self.assertTrue(any("Orphan SVG" in m for m in msgs))
        conflict_findings = [f for f in res.findings if "conflict marker" in f.message]
        self.assertEqual(len(conflict_findings), 2)
        self.assertEqual([f.line for f in conflict_findings], [9, 13])

    def test_archive_docs_skipped_by_links_and_mermaid_but_checked_for_conflicts(self):
        from doc_audit.checker_diagrams import check_diagrams
        from doc_audit.checker_links import check_links

        (self.repo / "docs/archive").mkdir()
        (self.repo / "docs/archive/OLD.md").write_text(
            "[dead](nonexistent.md)\n```mermaid\ngraph TD\n```\n<<<<<<< HEAD\n",
            encoding="utf-8",
        )
        self.assertEqual(check_links(self.repo / "docs").critical_count, 0)
        res = check_diagrams(self.repo)
        msgs = [f.message for f in res.findings]
        self.assertFalse(any("Mermaid" in m for m in msgs))
        self.assertTrue(any("conflict marker" in m for m in msgs))


if __name__ == "__main__":
    unittest.main()
