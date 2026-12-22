"""CLI entry point for diagram-gen."""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import sys
from typing import List

if __package__ in (None, ""):
    _pkg_dir = Path(__file__).resolve().parent
    _spec = importlib.util.spec_from_file_location(
        "diagram_gen", _pkg_dir / "__init__.py", submodule_search_locations=[str(_pkg_dir)]
    )
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules["diagram_gen"] = _mod
    _spec.loader.exec_module(_mod)
    __package__ = "diagram_gen"

from .layouts import render_spec
from .lint import lint_repo_diagrams, lint_svg_file
from .theme import THEMES
from .topology import load_topology, render_ecosystem_markdown_table, render_ecosystem_svg


def _write_pair(out_dir: Path, slug: str, spec: dict) -> List[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written: List[Path] = []
    for mode, suffix in (("light", ""), ("dark", "-dark")):
        svg = render_spec(spec, THEMES[mode])
        dest = out_dir / f"{slug}{suffix}.svg"
        dest.write_text(svg, encoding="utf-8")
        errs = lint_svg_file(dest, require_title=True)
        if errs:
            raise RuntimeError(f"Generated SVG failed self-lint ({dest}): {errs[0]}")
        written.append(dest)
    return written


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="diagram-gen")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_render = sub.add_parser("render", help="Render one JSON spec into light and dark SVGs")
    p_render.add_argument("spec", type=Path)
    p_render.add_argument("--out-dir", type=Path, required=True)

    p_rdir = sub.add_parser("render-dir", help="Render all *.json specs in a directory")
    p_rdir.add_argument("specs_dir", type=Path)
    p_rdir.add_argument("--out-dir", type=Path, required=True)

    p_topo = sub.add_parser("topology", help="Generate 14-repo topology or repo self SVG pair")
    p_topo.add_argument(
        "--topology",
        type=Path,
        default=Path(__file__).resolve().parent / "ecosystem-topology.json",
    )
    p_topo.add_argument("--out-dir", type=Path, required=True)
    group = p_topo.add_mutually_exclusive_group(required=True)
    group.add_argument("--master", action="store_true")
    group.add_argument("--repo", type=str)

    p_lint = sub.add_parser("lint", help="Lint repo SVGs, theme pairs, references, and orphans")
    p_lint.add_argument("repo_root", type=Path)
    p_lint.add_argument("--svg-dir", default="docs/assets/diagrams")
    p_lint.add_argument("--check-svg", action="append", type=Path, default=[])
    p_lint.add_argument("--allow-no-title", action="store_true")

    p_table = sub.add_parser(
        "ecosystem-table",
        help="Render the canonical 14-repository Markdown catalog table from topology JSON",
    )
    p_table.add_argument(
        "--topology",
        type=Path,
        default=Path(__file__).resolve().parent / "ecosystem-topology.json",
    )
    p_table.add_argument("--repo", type=str, default=None)

    args = parser.parse_args(argv)

    if args.cmd == "render":
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
        slug = spec.get("slug") or args.spec.stem
        for p in _write_pair(args.out_dir, slug, spec):
            print(f"Wrote {p}")
        return 0

    if args.cmd == "render-dir":
        for spec_path in sorted(args.specs_dir.glob("*.json")):
            spec = json.loads(spec_path.read_text(encoding="utf-8"))
            slug = spec.get("slug") or spec_path.stem
            for p in _write_pair(args.out_dir, slug, spec):
                print(f"Wrote {p}")
        return 0

    if args.cmd == "topology":
        topo = load_topology(args.topology)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        slug = "ecosystem-topology" if args.master else "ecosystem-self"
        repo_name = None if args.master else args.repo
        for mode, suffix in (("light", ""), ("dark", "-dark")):
            svg = render_ecosystem_svg(topo, THEMES[mode], highlight_repo=repo_name)
            dest = args.out_dir / f"{slug}{suffix}.svg"
            dest.write_text(svg, encoding="utf-8")
            errs = lint_svg_file(dest, require_title=True)
            if errs:
                raise RuntimeError(f"Generated topology SVG failed self-lint ({dest}): {errs[0]}")
            print(f"Wrote {dest}")
        return 0

    if args.cmd == "lint":
        errors = lint_repo_diagrams(args.repo_root.resolve(), args.svg_dir)
        for extra in args.check_svg:
            errors.extend(lint_svg_file(extra, require_title=not args.allow_no_title))
        for e in errors:
            print(e, file=sys.stderr)
        print(f"diagram-gen lint: {len(errors)} error(s)")
        return 1 if errors else 0

    if args.cmd == "ecosystem-table":
        topo = load_topology(args.topology)
        print(render_ecosystem_markdown_table(topo, current_repo=args.repo), end="")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
