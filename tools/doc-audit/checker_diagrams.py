"""Checker: Mermaid ban, SVG reference/orphan integrity, and Git conflict markers."""

import re
from pathlib import Path

from .config import CRITICAL
from .models import CheckResult, Finding
from .utils import discover_active_project_md_files, discover_md_files, read_file_lines

MD_IMG_RE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)")
HTML_IMG_RE = re.compile(r'<img\b[^>]*\bsrc=["\']([^"\']+)["\']', re.I)
HTML_SRCSET_RE = re.compile(r'<source\b[^>]*\bsrcset=["\']([^"\']+)["\']', re.I)
CONFLICT_MARKER_RE = re.compile(r"^(?:<<<<<<<\s|>>>>>>>\s)")


def check_diagrams(project_dir: Path) -> CheckResult:
    """Ensure 0 Mermaid blocks, 0 broken/orphan SVGs, and 0 conflict markers."""
    project_dir = project_dir.resolve()
    result = CheckResult(checker_name="Diagrams")
    active_files = discover_active_project_md_files(project_dir)
    referenced_svgs: set[Path] = set()

    for md_file in active_files:
        rel = str(md_file.relative_to(project_dir))
        lines = read_file_lines(md_file)
        fence_char = ""
        fence_len = 0

        for line_num, line in enumerate(lines, start=1):
            stripped = re.sub(r"^(?:\s*>[ \t]?)+", "", line).strip()

            if fence_char:
                close_match = re.match(r"^(`{3,}|~{3,})(.*)$", stripped)
                if (
                    close_match
                    and close_match.group(1)[0] == fence_char
                    and len(close_match.group(1)) >= fence_len
                    and not close_match.group(2).strip()
                ):
                    fence_char = ""
                    fence_len = 0
                continue

            if re.match(r"^`{3,}mermaid(?:\s|$)", stripped, re.I):
                result.findings.append(Finding(
                    checker="Diagrams",
                    severity=CRITICAL,
                    message="Active Markdown file contains forbidden Mermaid diagram block",
                    file=rel,
                    line=line_num,
                ))
                fence_char = "`"
                fence_len = len(stripped) - len(stripped.lstrip("`"))
                continue

            open_match = re.match(r"^(`{3,}|~{3,})(.*)$", stripped)
            if open_match and not (open_match.group(1)[0] == "`" and "`" in open_match.group(2)):
                fence_char = open_match.group(1)[0]
                fence_len = len(open_match.group(1))
                continue

            urls: list[str] = []
            for m in MD_IMG_RE.finditer(line):
                urls.append(m.group(1))
            for m in HTML_IMG_RE.finditer(line):
                urls.append(m.group(1))
            for m in HTML_SRCSET_RE.finditer(line):
                urls.append(m.group(1).split()[0])

            for url in urls:
                if url.startswith(("http://", "https://", "data:")):
                    continue
                path_part = url.split("#", 1)[0].split("?", 1)[0]
                if not path_part.lower().endswith(".svg"):
                    continue
                target = (md_file.parent / path_part).resolve()
                if not target.is_file():
                    result.findings.append(Finding(
                        checker="Diagrams",
                        severity=CRITICAL,
                        message=f"Broken local SVG reference: {url}",
                        file=rel,
                        line=line_num,
                    ))
                else:
                    referenced_svgs.add(target)

    # Check for orphan SVGs under docs/assets/diagrams/
    svg_dir = (project_dir / "docs" / "assets" / "diagrams").resolve()
    if svg_dir.is_dir():
        for svg in sorted(svg_dir.glob("*.svg")):
            if svg.resolve() not in referenced_svgs:
                result.findings.append(Finding(
                    checker="Diagrams",
                    severity=CRITICAL,
                    message=f"Orphan SVG file not referenced by active docs: {svg.name}",
                    file=str(svg.relative_to(project_dir)),
                ))

    # Check all markdown files (including archive/) for committed Git conflict markers
    all_md: list[Path] = []
    for name in ("README.md", "README.kr.md", "README.ko.md"):
        p = project_dir / name
        if p.is_file():
            all_md.append(p)
    docs_dir = project_dir / "docs"
    if docs_dir.is_dir():
        all_md.extend(discover_md_files(docs_dir, include_archive=True))

    for md_file in all_md:
        rel = str(md_file.relative_to(project_dir))
        for line_num, line in enumerate(read_file_lines(md_file), start=1):
            if CONFLICT_MARKER_RE.match(line):
                result.findings.append(Finding(
                    checker="Diagrams",
                    severity=CRITICAL,
                    message="Committed Git merge conflict marker detected",
                    file=rel,
                    line=line_num,
                ))

    return result
