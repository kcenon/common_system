"""Checker: Internal link validation."""

from pathlib import Path
from urllib.parse import unquote, urlparse

from .config import CRITICAL, LINK_PATTERN, WARNING
from .models import CheckResult, Finding
from .utils import (
    discover_all_active_md_files,
    discover_md_files,
    extract_headings,
    iter_non_fenced_lines,
    read_file_lines,
    strip_inline_code,
)


def check_links(target_path: Path) -> CheckResult:
    """Validate all internal markdown links across active project files or docs/.

    When passed a project root (a directory not named 'docs'), scans root *.md,
    non-archived docs/**/*.md (excluding templates/), and active sub-READMEs.
    When passed a docs/ directory directly, scans active docs/**/*.md under it.
    """
    result = CheckResult(checker_name="Links")
    target_path = target_path.resolve()

    if target_path.name == "docs":
        display_base = target_path
        project_root = target_path.parent
        md_files = discover_md_files(
            target_path, include_archive=False, include_templates=False
        )
    else:
        display_base = target_path
        project_root = target_path
        md_files = discover_all_active_md_files(target_path)

    headings_cache: dict[Path, list[str]] = {}

    def _headings_for(md_path: Path) -> list[str]:
        resolved = md_path.resolve()
        if resolved not in headings_cache:
            headings_cache[resolved] = extract_headings(resolved)
        return headings_cache[resolved]

    for md_file in md_files:
        rel = md_file.resolve().relative_to(display_base)
        lines = read_file_lines(md_file)

        for line_num, line in iter_non_fenced_lines(lines):
            # Strip inline code spans so C++ lambdas like `[](int x)` are ignored
            visible_line = strip_inline_code(line)

            for match in LINK_PATTERN.finditer(visible_line):
                link_text = match.group(1)
                raw_url = match.group(2).strip()
                if not raw_url:
                    continue
                link_url = raw_url.split()[0].strip("<>")

                # Skip external URLs and special schemes
                parsed = urlparse(link_url)
                if parsed.scheme in ("http", "https", "mailto", "ftp", "tel", "data"):
                    continue

                # Split URL into path and anchor
                if "#" in link_url:
                    path_part, anchor = link_url.rsplit("#", 1)
                    anchor = unquote(anchor).lower()
                else:
                    path_part = link_url
                    anchor = None

                path_part = unquote(path_part.split("?", 1)[0])

                # Pure anchor reference within same file
                if not path_part and anchor:
                    if anchor not in _headings_for(md_file):
                        result.findings.append(Finding(
                            checker="Links",
                            severity=WARNING,
                            message=f"Broken anchor '#{anchor}' in same-file link",
                            file=str(rel),
                            line=line_num,
                        ))
                    continue

                if not path_part:
                    continue

                # Resolve relative path and guard against escaping repository root
                if path_part.startswith("/"):
                    target = (project_root / path_part.lstrip("/")).resolve()
                else:
                    target = (md_file.parent / path_part).resolve()

                if not target.is_relative_to(project_root):
                    result.findings.append(Finding(
                        checker="Links",
                        severity=CRITICAL,
                        message=f"Broken link: [{link_text}]({link_url}) "
                                f"-- relative path escapes repository root",
                        file=str(rel),
                        line=line_num,
                    ))
                    continue

                if not target.exists():
                    result.findings.append(Finding(
                        checker="Links",
                        severity=CRITICAL,
                        message=f"Broken link: [{link_text}]({link_url}) "
                                f"-- target not found",
                        file=str(rel),
                        line=line_num,
                    ))
                    continue

                # Validate anchor in target file
                if anchor and target.suffix == ".md" and target.is_file():
                    if anchor not in _headings_for(target):
                        result.findings.append(Finding(
                            checker="Links",
                            severity=WARNING,
                            message=f"Broken anchor '#{anchor}' in "
                                    f"[{link_text}]({link_url})",
                            file=str(rel),
                            line=line_num,
                        ))

    return result
