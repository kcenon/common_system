"""Utility functions for file discovery and path resolution."""

import re
from pathlib import Path
from typing import Iterator, Optional

from .config import ACTIVE_SUBDIR_README_ROOTS, EXCLUDED_DIRS, LEGACY_ROOT_FILES


def find_docs_dir(project_path: str) -> Optional[Path]:
    """Find the docs/ directory in a project."""
    docs_dir = Path(project_path) / "docs"
    if docs_dir.is_dir():
        return docs_dir
    return None


def is_archived(filepath: Path, docs_dir: Path) -> bool:
    """Return True if filepath resides under an archive/ directory."""
    try:
        rel_parts = filepath.resolve().relative_to(docs_dir.resolve()).parts
    except ValueError:
        return "archive" in filepath.parts
    return "archive" in rel_parts


def is_template(filepath: Path) -> bool:
    """Return True if filepath is a documentation template."""
    return "templates" in filepath.parts or filepath.name.endswith("_TEMPLATE.md")


def discover_md_files(
    docs_dir: Path,
    include_archive: bool = False,
    include_templates: bool = True,
) -> list[Path]:
    """Discover .md files in the docs directory recursively."""
    files = sorted(docs_dir.rglob("*.md"))
    out: list[Path] = []
    for p in files:
        if not include_archive and is_archived(p, docs_dir):
            continue
        if not include_templates and is_template(p):
            continue
        out.append(p)
    return out


def discover_active_project_md_files(project_dir: Path) -> list[Path]:
    """Discover root README*.md and non-archived docs/**/*.md files."""
    found: list[Path] = []
    for name in ("README.md", "README.kr.md", "README.ko.md"):
        p = project_dir / name
        if p.is_file():
            found.append(p)
    docs_dir = project_dir / "docs"
    if docs_dir.is_dir():
        found.extend(discover_md_files(docs_dir, include_archive=False))
    return found


def discover_all_active_md_files(project_dir: Path) -> list[Path]:
    """Discover all active Markdown files across root, docs/, and example/test READMEs."""
    seen: set[Path] = set()
    found: list[Path] = []

    def _add(path: Path) -> None:
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            found.append(path)

    for p in sorted(project_dir.glob("*.md")):
        if p.name in LEGACY_ROOT_FILES:
            continue
        _add(p)

    docs_dir = project_dir / "docs"
    if docs_dir.is_dir():
        for p in discover_md_files(docs_dir, include_archive=False, include_templates=False):
            _add(p)

    for sub_name in ACTIVE_SUBDIR_README_ROOTS:
        sub_dir = project_dir / sub_name
        if not sub_dir.is_dir():
            continue
        for p in sorted(sub_dir.rglob("*.md")):
            rel_parts = p.relative_to(project_dir).parts
            if any(
                part in EXCLUDED_DIRS or part.startswith(("cmake-build-", "build-"))
                for part in rel_parts
            ):
                continue
            if p.name.upper().startswith("README"):
                _add(p)

    return found


def iter_non_fenced_lines(lines: list[str]) -> Iterator[tuple[int, str]]:
    """Yield (1-based line_num, line) pairs outside fenced code blocks."""
    fence_char = ""
    fence_len = 0
    for line_num, line in enumerate(lines, start=1):
        stripped = re.sub(r"^(?:\s*>[ \t]?)+", "", line).strip()
        fence_match = re.match(r"^(`{3,}|~{3,})(.*)$", stripped)
        if fence_char:
            if (
                fence_match
                and fence_match.group(1)[0] == fence_char
                and len(fence_match.group(1)) >= fence_len
                and not fence_match.group(2).strip()
            ):
                fence_char = ""
                fence_len = 0
            continue
        if fence_match and not (fence_match.group(1)[0] == "`" and "`" in fence_match.group(2)):
            fence_char = fence_match.group(1)[0]
            fence_len = len(fence_match.group(1))
            continue
        yield line_num, line


def strip_inline_code(line: str) -> str:
    """Replace inline code spans with spaces of equal length."""
    out: list[str] = []
    i = 0
    n = len(line)
    while i < n:
        if line[i] == "`":
            j = i
            while j < n and line[j] == "`":
                j += 1
            ticks = line[i:j]
            end = line.find(ticks, j)
            if end >= 0:
                stop = end + len(ticks)
                out.append(" " * (stop - i))
                i = stop
                continue
        out.append(line[i])
        i += 1
    return "".join(out)


def extract_frontmatter(filepath: Path) -> Optional[dict[str, str]]:
    """Extract YAML frontmatter from a markdown file.

    Returns a dict of key-value pairs, or None if no frontmatter found.
    """
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
    except (OSError, UnicodeDecodeError):
        return None

    if not content.startswith("---"):
        return None

    end_idx = content.find("---", 3)
    if end_idx == -1:
        return None

    fm_text = content[3:end_idx].strip()
    result = {}
    for line in fm_text.split("\n"):
        if ":" in line:
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            result[key] = val

    return result


def read_file_lines(filepath: Path) -> list[str]:
    """Read a file and return its lines."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.readlines()
    except (OSError, UnicodeDecodeError):
        return []


def detect_project_name(project_path: str) -> str:
    """Detect the project name from the directory name."""
    return Path(project_path).name


def slugify(text: str) -> str:
    """Convert heading text to a GitHub-compatible markdown anchor slug."""
    # Strip markdown links [label](url) -> label
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text.strip())

    # Protect inline code spans and backslash-escaped angle brackets so
    # GitHub HTML tag stripping does not remove `<T>` inside code/escapes.
    protected: list[str] = []

    def _protect(match: re.Match[str]) -> str:
        protected.append(match.group(1) if match.lastindex else match.group(0))
        return f"\x00{len(protected) - 1}\x00"

    t = re.sub(r"`([^`]*)`", _protect, t)
    t = re.sub(r"\\([<>])", _protect, t)

    # Strip unescaped inline HTML tags (e.g. raw `<T>` in `Result<T>`)
    t = re.sub(r"<[^>]+>", "", t)

    # Restore protected spans
    t = re.sub(r"\x00(\d+)\x00", lambda m: protected[int(m.group(1))], t)

    # Strip emphasis markers without removing underscores inside identifiers
    t = re.sub(
        r"(?<!\w)(?:\*{1,2}|_{1,2}|~~)(?=\S)|(?<=\S)(?:\*{1,2}|_{1,2}|~~)(?!\w)",
        "",
        t,
    )
    t = t.lower()

    # Keep alphanumeric, underscores, hyphens, and spaces; preserve consecutive hyphens
    kept = "".join(ch for ch in t if ch.isalnum() or ch in ("-", "_", " "))
    return kept.replace(" ", "-")


def extract_headings(filepath: Path) -> list[str]:
    """Extract all GitHub-compatible markdown heading and HTML anchors from a file."""
    headings: list[str] = []
    counts: dict[str, int] = {}
    lines = read_file_lines(filepath)
    for _, line in iter_non_fenced_lines(lines):
        match = re.match(r"^\s*#{1,6}\s+(.+?)(?:\s+#+)?\s*$", line)
        if match:
            base = slugify(match.group(1))
            idx = counts.get(base, 0)
            counts[base] = idx + 1
            headings.append(f"{base}-{idx}" if idx else base)
        for am in re.finditer(
            r"""<(?:a|span)\b[^>]*(?:id|name)=["']([^"']+)["']""",
            line,
            re.I,
        ):
            headings.append(am.group(1).lower())
    return headings
