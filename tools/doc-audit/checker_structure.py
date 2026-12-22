"""Checker: Concise README structure, bilingual parity, and root hygiene."""

import re
from pathlib import Path

from .config import (
    CRITICAL,
    INFO,
    LEGACY_ROOT_FILES,
    README_MAX_LINES,
    README_PARITY_MIN_RATIO,
    WARNING,
)
from .models import CheckResult, Finding
from .utils import iter_non_fenced_lines, read_file_lines


def _extract_h2_sections(filepath: Path) -> list[str]:
    """Extract all H2 section titles outside fenced blocks."""
    sections = []
    for _, line in iter_non_fenced_lines(read_file_lines(filepath)):
        match = re.match(r"^##\s+(.+)$", line.strip())
        if match:
            sections.append(match.group(1).strip())
    return sections


def check_structure(docs_dir: Path) -> CheckResult:
    """Validate concise README compliance, EN/KR parity, and root hygiene."""
    result = CheckResult(checker_name="Structure")

    project_dir = docs_dir.parent
    readme_path = project_dir / "README.md"

    if not readme_path.exists():
        result.findings.append(Finding(
            checker="Structure",
            severity=CRITICAL,
            message="Missing project README.md",
            file="README.md",
        ))
        return result

    en_lines = read_file_lines(readme_path)
    en_text = "".join(en_lines)

    if not any(re.match(r"^#\s+\S", ln.strip()) for _, ln in iter_non_fenced_lines(en_lines[:25])):
        result.findings.append(Finding(
            checker="Structure",
            severity=WARNING,
            message="README.md missing top-level H1 heading in first 25 lines",
            file="README.md",
            line=1,
        ))

    if len(en_lines) > README_MAX_LINES:
        result.findings.append(Finding(
            checker="Structure",
            severity=WARNING,
            message=f"README.md is {len(en_lines)} lines (limit: {README_MAX_LINES})",
            file="README.md",
            line=README_MAX_LINES + 1,
        ))

    if "docs/" not in en_text and "github.io" not in en_text:
        result.findings.append(Finding(
            checker="Structure",
            severity=INFO,
            message="README.md does not link to docs/ or API documentation",
            file="README.md",
        ))

    if not re.search(r"\blicense\b", en_text, re.I):
        result.findings.append(Finding(
            checker="Structure",
            severity=INFO,
            message="README.md does not mention or link License",
            file="README.md",
        ))

    # Check Korean README parity if present
    kr_readme: Path | None = None
    for candidate in ("README.kr.md", "README.ko.md"):
        p = project_dir / candidate
        if p.is_file():
            kr_readme = p
            break

    if kr_readme is not None:
        kr_lines = read_file_lines(kr_readme)
        if len(kr_lines) > README_MAX_LINES:
            result.findings.append(Finding(
                checker="Structure",
                severity=WARNING,
                message=f"{kr_readme.name} is {len(kr_lines)} lines "
                        f"(limit: {README_MAX_LINES})",
                file=kr_readme.name,
                line=README_MAX_LINES + 1,
            ))

        max_len = max(len(en_lines), len(kr_lines))
        min_len = min(len(en_lines), len(kr_lines))
        if max_len > 0 and (min_len / max_len) < README_PARITY_MIN_RATIO:
            result.findings.append(Finding(
                checker="Structure",
                severity=WARNING,
                message=f"EN/KR README length parity drift: README.md has "
                        f"{len(en_lines)} lines vs {kr_readme.name} {len(kr_lines)} lines",
                file=kr_readme.name,
            ))

        en_h2 = len(_extract_h2_sections(readme_path))
        kr_h2 = len(_extract_h2_sections(kr_readme))
        if abs(en_h2 - kr_h2) > 1:
            result.findings.append(Finding(
                checker="Structure",
                severity=INFO,
                message=f"EN/KR README H2 section count differs "
                        f"({en_h2} vs {kr_h2})",
                file=kr_readme.name,
            ))

    # Flag leftover root review dumps
    for legacy_name in LEGACY_ROOT_FILES:
        if (project_dir / legacy_name).is_file():
            result.findings.append(Finding(
                checker="Structure",
                severity=WARNING,
                message=f"Legacy report '{legacy_name}' still at repository root; "
                        f"remove or archive it",
                file=legacy_name,
            ))

    return result
