"""Unit tests for diagram-gen layouts, topology generator, and SVG linter."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

TOOLS_DIR = Path(__file__).resolve().parents[2]
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from importlib import import_module

# Support hyphenated package directory `diagram-gen` via sys.path parent
DGEN_PARENT = Path(__file__).resolve().parents[1]
import importlib.util


def _load_pkg():
    pkg_init = DGEN_PARENT / "__init__.py"
    spec = importlib.util.spec_from_file_location(
        "diagram_gen", pkg_init, submodule_search_locations=[str(DGEN_PARENT)]
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules["diagram_gen"] = mod
    spec.loader.exec_module(mod)
    return mod


_load_pkg()
layouts = import_module("diagram_gen.layouts")
lint = import_module("diagram_gen.lint")
theme = import_module("diagram_gen.theme")
topology = import_module("diagram_gen.topology")


class DiagramGenTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def _write_and_lint(self, name: str, svg: str):
        p = self.root / name
        p.write_text(svg, encoding="utf-8")
        errs = lint.lint_svg_file(p, require_title=True)
        self.assertEqual(errs, [], f"Unexpected lint errors in {name}: {errs}")

    def test_all_layout_engines_light_and_dark(self):
        specs = [
            {
                "type": "layered",
                "title": "Sample Layered Architecture",
                "subtitle": "Sub",
                "badges": [{"text": "v1.0.0", "palette": "indigo"}],
                "layers": [
                    {"title": "API", "palette": "indigo", "lines": ["Public headers"]},
                    {
                        "title": "Core",
                        "palette": "blue",
                        "columns": 2,
                        "children": [
                            {"title": "Left", "lines": ["line 1"], "palette": "slate"},
                            {"title": "Right", "lines": ["line 2"], "palette": "teal"},
                        ],
                    },
                ],
                "side_panels": [
                    {"title": "Side", "lines": ["Adapter"], "palette": "teal", "connect_from_layer": 1}
                ],
                "notes": ["Verification note"],
                "legend": [{"kind": "solid", "palette": "slate", "label": "Flow"}],
            },
            {
                "type": "pipeline",
                "title": "Sample Pipeline",
                "lanes": [
                    {
                        "title": "Upload",
                        "palette": "blue",
                        "stages": [
                            {"title": "Read", "lines": ["chunk"]},
                            {"title": "Compress", "lines": ["LZ4"]},
                            {"title": "Encrypt", "lines": ["AES-GCM"]},
                        ],
                        "notes": ["Window cap 768 KiB"],
                    }
                ],
            },
            {
                "type": "state_machine",
                "title": "Circuit Breaker",
                "states": [
                    {"id": "closed", "label": "CLOSED", "col": 0, "row": 0, "palette": "emerald"},
                    {"id": "open", "label": "OPEN", "col": 2, "row": 0, "palette": "rose"},
                    {"id": "half", "label": "HALF_OPEN", "col": 1, "row": 1, "palette": "amber"},
                ],
                "transitions": [
                    {"from": "closed", "to": "open", "label": "fail >= N", "palette": "rose"},
                    {"from": "open", "to": "half", "label": "timeout", "palette": "amber"},
                    {"from": "half", "to": "closed", "label": "ok >= M", "palette": "emerald"},
                ],
            },
            {
                "type": "sequence",
                "title": "Sample Sequence",
                "participants": [
                    {"id": "app", "label": "Application", "palette": "indigo"},
                    {"id": "reg", "label": "Registry", "palette": "blue"},
                    {"id": "sink", "label": "Logger", "palette": "teal"},
                ],
                "messages": [
                    {"from": "app", "to": "reg", "label": "resolve_logger()", "palette": "blue"},
                    {"from": "reg", "to": "app", "label": "ILogger*", "dashed": True, "palette": "teal"},
                    {"from": "app", "to": "sink", "label": "log(info, msg)", "palette": "indigo"},
                ],
            },
            {
                "type": "graph",
                "title": "Sample Graph",
                "nodes": [
                    {"id": "a", "title": "A", "col": 0, "row": 0, "lines": ["x"]},
                    {"id": "b", "title": "B", "col": 1, "row": 0, "lines": ["y"]},
                ],
                "edges": [{"from": "a", "to": "b", "label": "uses"}],
            },
            {
                "type": "memory_layout",
                "title": "Wire Format",
                "rows": [
                    {
                        "fields": [
                            {"name": "Magic", "meta": "4B", "units": 2, "palette": "indigo"},
                            {"name": "Type", "meta": "1B", "units": 1, "palette": "blue"},
                            {"name": "Payload", "meta": "N bytes", "units": 5, "palette": "teal"},
                        ]
                    }
                ],
            },
        ]
        for idx, spec in enumerate(specs):
            for mode in ("light", "dark"):
                svg = layouts.render_spec(spec, theme.THEMES[mode])
                self._write_and_lint(f"spec_{idx}_{mode}.svg", svg)

    def test_ecosystem_topology_master_and_all_14_repos(self):
        topo = topology.load_topology(DGEN_PARENT / "ecosystem-topology.json")
        self.assertEqual(len(topo["repos"]), 14)
        for mode in ("light", "dark"):
            svg = topology.render_ecosystem_svg(topo, theme.THEMES[mode], highlight_repo=None)
            self._write_and_lint(f"master_{mode}.svg", svg)
        for repo in topo["repos"]:
            name = repo["name"]
            for mode in ("light", "dark"):
                svg = topology.render_ecosystem_svg(topo, theme.THEMES[mode], highlight_repo=name)
                self._write_and_lint(f"{name}_{mode}.svg", svg)

        table = topology.render_ecosystem_markdown_table(topo, current_repo="common_system")
        self.assertIn("**common_system** *(Current)*", table)
        self.assertIn("pacs_bridge", table)
        self.assertIn("C++23", table)
        self.assertNotIn("MySQL", table)

    def test_linter_catches_defects(self):
        bad_xml = self.root / "bad.svg"
        bad_xml.write_text("<svg>", encoding="utf-8")
        self.assertTrue(any(e.rule == "xml" for e in lint.lint_svg_file(bad_xml)))

        overflow_svg = self.root / "overflow.svg"
        overflow_svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100" '
            'width="200" height="100" role="img" aria-label="x"><title>x</title>'
            '<g class="dg-card"><rect x="10" y="10" width="40" height="30"/>'
            '<text x="15" y="28" font-size="12">ExtremelyLongUnwrappedTitleText</text>'
            '</g></svg>',
            encoding="utf-8",
        )
        self.assertTrue(any(e.rule == "overflow" for e in lint.lint_svg_file(overflow_svg)))

        overlap_svg = self.root / "overlap.svg"
        overlap_svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 200" '
            'width="400" height="200" role="img" aria-label="x"><title>x</title>'
            '<g class="dg-card"><rect x="10" y="10" width="100" height="50"/></g>'
            '<g class="dg-card"><rect x="80" y="20" width="100" height="50"/></g>'
            '</svg>',
            encoding="utf-8",
        )
        self.assertTrue(any(e.rule == "overlap" for e in lint.lint_svg_file(overlap_svg)))

        # Repo ref/orphan/pair test
        repo_dir = self.root / "repo"
        (repo_dir / "docs/assets/diagrams").mkdir(parents=True)
        svg = layouts.render_spec(
            {"type": "layered", "title": "T", "layers": [{"title": "L", "lines": ["ok"]}]},
            theme.LIGHT_THEME,
        )
        (repo_dir / "docs/assets/diagrams/a.svg").write_text(svg, encoding="utf-8")
        (repo_dir / "README.md").write_text("![missing](docs/assets/diagrams/missing.svg)\n", encoding="utf-8")
        errs = lint.lint_repo_diagrams(repo_dir)
        rules = {e.rule for e in errs}
        self.assertIn("theme-pair", rules)
        self.assertIn("broken-svg-ref", rules)
        self.assertIn("orphan-svg", rules)


if __name__ == "__main__":
    unittest.main()
