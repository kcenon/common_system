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

    def test_github_slugify_and_duplicate_or_fenced_headings(self):
        from doc_audit.utils import extract_headings, slugify

        self.assertEqual(slugify("Standards × systems matrix"), "standards--systems-matrix")
        self.assertEqual(slugify("map - Transform Success Value"), "map---transform-success-value")
        self.assertEqual(slugify("2.1 Common Errors (-1 to -99)"), "21-common-errors--1-to--99")
        self.assertEqual(slugify("Using Result<T>"), "using-result")
        self.assertEqual(slugify("Using `Result<T>`"), "using-resultt")
        self.assertEqual(slugify("std::unique_ptr<T> - Owner"), "stdunique_ptr---owner")
        self.assertEqual(slugify("`std::unique_ptr<T>` - Owner"), "stdunique_ptrt---owner")

        md = self.repo / "docs/HEADINGS.md"
        md.write_text(
            "# Title\n"
            "```md\n"
            "## Ignored Fenced Heading\n"
            "```\n"
            "## Section\n"
            "## Section\n",
            encoding="utf-8",
        )
        hs = extract_headings(md)
        self.assertIn("section", hs)
        self.assertIn("section-1", hs)
        self.assertNotIn("ignored-fenced-heading", hs)

    def test_full_repo_link_check_catches_escaping_and_root_and_example_links(self):
        from doc_audit.checker_links import check_links

        (self.repo / "README.md").write_text("# Demo\n", encoding="utf-8")
        (self.repo / "CHANGELOG.md").write_text("[bad](docs/missing.md)\n", encoding="utf-8")
        (self.repo / "examples/demo").mkdir(parents=True)
        (self.repo / "examples/demo/README.md").write_text("[bad](../../docs/missing2.md)\n", encoding="utf-8")
        (self.repo / "docs/SEC.md").write_text("[escape](../../sibling_repo/README.md)\n", encoding="utf-8")

        res = check_links(self.repo)
        files = {f.file for f in res.findings}
        self.assertIn("CHANGELOG.md", files)
        self.assertIn("examples/demo/README.md", files)
        self.assertIn("docs/SEC.md", files)
        self.assertEqual(res.critical_count, 3)

    def test_structure_concise_parity_and_legacy_report_check(self):
        from doc_audit.checker_structure import check_structure

        (self.repo / "README.md").write_text("# Demo\n\nSee [docs](docs/README.md) and [LICENSE](LICENSE).\n", encoding="utf-8")
        (self.repo / "README.kr.md").write_text("# Demo\n", encoding="utf-8")
        (self.repo / "DOC_REVIEW_REPORT.md").write_text("old dump\n", encoding="utf-8")
        res = check_structure(self.repo / "docs")
        msgs = [f.message for f in res.findings]
        self.assertEqual(res.critical_count, 0)
        self.assertTrue(any("parity" in m.lower() for m in msgs))
        self.assertTrue(any("DOC_REVIEW_REPORT.md" in m for m in msgs))

    def test_ssot_detects_duplicate_claims(self):
        from doc_audit.checker_ssot import check_ssot

        (self.repo / "docs/README.md").write_text(
            "| # | doc_id | Topic | Authority Document | Status |\n"
            "|---|--------|-------|--------------------|--------|\n"
            "| 1 | COM-API-001 | A | [A.md](./A.md) | Released |\n"
            "| 2 | COM-API-002 | B | [B.md](./B.md) | Released |\n",
            encoding="utf-8",
        )
        for name, did in (("A.md", "COM-API-001"), ("B.md", "COM-API-002")):
            (self.repo / "docs" / name).write_text(
                f"---\ndoc_id: {did}\n---\n\n> **SSOT**: This document is the single source of truth for **Shared Topic**.\n",
                encoding="utf-8",
            )
        res = check_ssot(self.repo / "docs")
        self.assertTrue(any("Duplicate SSOT claim" in f.message for f in res.findings))


if __name__ == "__main__":
    unittest.main()
