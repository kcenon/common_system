"""Automated SVG quality, collision, accessibility, and Markdown reference linter."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Dict, List, Optional, Tuple
import xml.etree.ElementTree as ET

from .theme import estimate_text_width

SVG_NS = "http://www.w3.org/2000/svg"
LOCAL_IMG_MD = re.compile(r"!\[[^\]]*\]\(([^)\s]+)")
LOCAL_HTML_IMG = re.compile(r'<img\b[^>]*\bsrc=["\']([^"\']+)["\']', re.I)
LOCAL_HTML_SRCSET = re.compile(r'<source\b[^>]*\bsrcset=["\']([^"\']+)["\']', re.I)


@dataclass
class LintError:
    file: str
    rule: str
    message: str

    def __str__(self) -> str:
        return f"{self.file}: [{self.rule}] {self.message}"


def _num(val: Optional[str], default: float = 0.0) -> float:
    if val is None:
        return default
    cleaned = val.strip().rstrip("px")
    try:
        return float(cleaned)
    except ValueError:
        return default


def _rect_box(el: ET.Element) -> Tuple[float, float, float, float]:
    x = _num(el.attrib.get("x"))
    y = _num(el.attrib.get("y"))
    w = _num(el.attrib.get("width"))
    h = _num(el.attrib.get("height"))
    return x, y, x + w, y + h


def _text_bbox(el: ET.Element) -> Tuple[float, float, float, float]:
    x = _num(el.attrib.get("x"))
    y = _num(el.attrib.get("y"))
    fsize = _num(el.attrib.get("font-size"), 11.0)
    ff = el.attrib.get("font-family", "")
    mono = "mono" in ff.lower() or "consolas" in ff.lower()
    content = "".join(el.itertext()).strip()
    tw = estimate_text_width(content, fsize, mono=mono)
    anchor = el.attrib.get("text-anchor", "start")
    if anchor == "middle":
        x1, x2 = x - tw / 2.0, x + tw / 2.0
    elif anchor == "end":
        x1, x2 = x - tw, x
    else:
        x1, x2 = x, x + tw
    y1, y2 = y - fsize * 0.85, y + fsize * 0.25
    return x1, y1, x2, y2


def _intersects(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float], pad: float = -0.5) -> bool:
    return a[0] < b[2] + pad and a[2] + pad > b[0] and a[1] < b[3] + pad and a[3] + pad > b[1]


def lint_svg_file(
    svg_path: Path,
    require_title: bool = True,
    tolerance: float = 3.0,
) -> List[LintError]:
    """Validate XML, accessibility, text containment, and sibling card overlaps."""
    errors: List[LintError] = []
    rel = str(svg_path)
    try:
        raw = svg_path.read_text(encoding="utf-8")
        root = ET.fromstring(raw)
    except (OSError, ET.ParseError) as exc:
        return [LintError(rel, "xml", f"Invalid SVG XML: {exc}")]

    tag = root.tag.split("}")[-1]
    if tag != "svg":
        return [LintError(rel, "xml", f"Root tag is {tag!r}, expected 'svg'")]

    vb_str = root.attrib.get("viewBox", "")
    vb_parts = vb_str.split()
    if len(vb_parts) != 4:
        errors.append(LintError(rel, "viewbox", f"Missing or invalid viewBox: {vb_str!r}"))
        canvas_w, canvas_h = _num(root.attrib.get("width")), _num(root.attrib.get("height"))
    else:
        canvas_w, canvas_h = _num(vb_parts[2]), _num(vb_parts[3])

    if root.attrib.get("role") != "img":
        errors.append(LintError(rel, "a11y", "Missing role=\"img\" on <svg>"))
    if not (root.attrib.get("aria-label") or "").strip():
        errors.append(LintError(rel, "a11y", "Missing non-empty aria-label on <svg>"))
    if require_title and root.find(f"{{{SVG_NS}}}title") is None and root.find("title") is None:
        errors.append(LintError(rel, "a11y", "Missing <title> element inside <svg>"))

    # Check canvas containment for every <text> and check box containment inside <g>
    card_boxes: List[Tuple[str, Tuple[float, float, float, float]]] = []
    container_headers: List[Tuple[Tuple[float, float, float, float], Tuple[float, float, float, float]]] = []

    def visit(node: ET.Element, enclosing_rect: Optional[Tuple[float, float, float, float]] = None) -> None:
        ltag = node.tag.split("}")[-1]
        cls = node.attrib.get("class", "")
        local_rect = enclosing_rect

        if ltag == "g":
            # First direct child rect serves as this group's bounding box if present
            rects = [c for c in node if c.tag.split("}")[-1] == "rect"]
            if rects:
                rbox = _rect_box(rects[0])
                local_rect = rbox
                if "dg-card" in cls:
                    card_boxes.append((cls, rbox))
                elif "dg-container" in cls:
                    texts = [c for c in node if c.tag.split("}")[-1] == "text"]
                    if texts:
                        container_headers.append((rbox, _text_bbox(texts[0])))

        if ltag == "text":
            tbox = _text_bbox(node)
            txt_preview = "".join(node.itertext()).strip()[:40]
            if canvas_w > 0 and canvas_h > 0:
                if tbox[0] < -tolerance or tbox[2] > canvas_w + tolerance or tbox[1] < -tolerance or tbox[3] > canvas_h + tolerance:
                    errors.append(
                        LintError(
                            rel,
                            "clipping",
                            f"Text {txt_preview!r} escapes canvas ({canvas_w}x{canvas_h}): {tbox}",
                        )
                    )
            if enclosing_rect is not None:
                rx1, ry1, rx2, ry2 = enclosing_rect
                if (
                    tbox[0] < rx1 - tolerance
                    or tbox[2] > rx2 + tolerance
                    or tbox[1] < ry1 - tolerance
                    or tbox[3] > ry2 + tolerance
                ):
                    errors.append(
                        LintError(
                            rel,
                            "overflow",
                            f"Text {txt_preview!r} overflows enclosing box {enclosing_rect}: {tbox}",
                        )
                    )

        for child in node:
            visit(child, local_rect if ltag == "g" else enclosing_rect)

    visit(root)

    # Flat-SVG fallback check: verify non-canvas <rect> boxes and <text> collisions
    # when SVGs (such as legacy hand-authored diagrams) omit <g class="dg-*"> wrappers.
    has_structured_groups = bool(card_boxes or container_headers)
    if not has_structured_groups:
        flat_rects: List[Tuple[float, float, float, float]] = []
        flat_texts: List[Tuple[str, Tuple[float, float, float, float]]] = []
        for child in root:
            ctag = child.tag.split("}")[-1]
            if ctag == "rect":
                rb = _rect_box(child)
                # Ignore full-canvas background rect
                if not (abs(rb[0]) < 1.0 and abs(rb[1]) < 1.0 and abs(rb[2] - canvas_w) < 2.0 and abs(rb[3] - canvas_h) < 2.0):
                    flat_rects.append(rb)
            elif ctag == "text":
                txt_preview = "".join(child.itertext()).strip()[:40]
                flat_texts.append((txt_preview, _text_bbox(child)))
        # Find each text's innermost enclosing rect, and detect sibling rect overlaps with text
        for txt_preview, tbox in flat_texts:
            enclosing: List[Tuple[float, Tuple[float, float, float, float]]] = []
            for rb in flat_rects:
                if _intersects(tbox, rb, pad=0.0):
                    area = max(1.0, (rb[2] - rb[0]) * (rb[3] - rb[1]))
                    enclosing.append((area, rb))
            if enclosing:
                enclosing.sort(key=lambda item: item[0])
                inner = enclosing[0][1]
                # Check if text overflows its innermost intersecting box
                if (
                    tbox[0] < inner[0] - tolerance
                    or tbox[2] > inner[2] + tolerance
                    or tbox[1] < inner[1] - tolerance
                    or tbox[3] > inner[3] + tolerance
                ):
                    errors.append(
                        LintError(
                            rel,
                            "overflow",
                            f"Text {txt_preview!r} overflows enclosing rect {inner}: {tbox}",
                        )
                    )
                # Also flag if a larger enclosing rect's header text intersects a smaller child rect
                # (i.e. text's top/mid overlaps a smaller box that is NOT the innermost box of that text)
                for area, rb in enclosing:
                    if rb != inner and rb[0] >= inner[0] - 2 and rb[2] <= inner[2] + 2:
                        continue
                # Check if any smaller box completely inside `inner` overlaps this text!
                for other in flat_rects:
                    if other == inner:
                        continue
                    o_area = (other[2] - other[0]) * (other[3] - other[1])
                    i_area = enclosing[0][0]
                    if o_area < i_area and _intersects(tbox, other, pad=-1.0):
                        errors.append(
                            LintError(
                                rel,
                                "header-overlap",
                                f"Text {txt_preview!r} overlaps smaller card {other}",
                            )
                        )

    # Check overlaps among sibling cards (allow nested cards inside larger boxes only if one contains the other? No, dg-card are leaves!)
    for i in range(len(card_boxes)):
        for j in range(i + 1, len(card_boxes)):
            b1 = card_boxes[i][1]
            b2 = card_boxes[j][1]
            if _intersects(b1, b2):
                errors.append(LintError(rel, "overlap", f"Card boxes overlap: {b1} vs {b2}"))

    # Check container header text against all leaf card boxes
    for _, htext_box in container_headers:
        for _, cbox in card_boxes:
            if _intersects(htext_box, cbox):
                errors.append(
                    LintError(
                        rel,
                        "header-overlap",
                        f"Container header text {htext_box} overlaps child/card {cbox}",
                    )
                )

    return errors


def _discover_active_markdown(repo_root: Path) -> List[Path]:
    files: List[Path] = []
    for name in ("README.md", "README.kr.md"):
        p = repo_root / name
        if p.is_file():
            files.append(p)
    docs_dir = repo_root / "docs"
    if docs_dir.is_dir():
        for p in sorted(docs_dir.rglob("*.md")):
            rel_parts = p.relative_to(docs_dir).parts
            if "archive" in rel_parts or ".git" in rel_parts or "build" in rel_parts:
                continue
            files.append(p)
    return files


def lint_repo_diagrams(repo_root: Path, svg_rel_dir: str = "docs/assets/diagrams") -> List[LintError]:
    """Validate all SVGs in docs/assets/diagrams, light/dark pairs, refs, and orphans."""
    repo_root = repo_root.resolve()
    errors: List[LintError] = []
    svg_dir = (repo_root / svg_rel_dir).resolve()
    actual_svgs: set[Path] = set()

    if svg_dir.is_dir():
        for svg in sorted(svg_dir.glob("*.svg")):
            actual_svgs.add(svg.resolve())
            errors.extend(lint_svg_file(svg, require_title=True))
            stem = svg.stem
            if stem.endswith("-dark"):
                pair = svg_dir / f"{stem[:-5]}.svg"
            else:
                pair = svg_dir / f"{stem}-dark.svg"
            if not pair.is_file():
                errors.append(
                    LintError(
                        str(svg.relative_to(repo_root)),
                        "theme-pair",
                        f"Missing paired theme SVG: {pair.name}",
                    )
                )

    # Scan active markdown files for local .svg references
    referenced_svgs: set[Path] = set()
    md_files = _discover_active_markdown(repo_root)
    for md in md_files:
        text = md.read_text(encoding="utf-8", errors="ignore")
        in_fence = False
        for line in text.splitlines():
            s = line.strip()
            if s.startswith("```") or s.startswith("~~~"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            urls: List[str] = []
            for m in LOCAL_IMG_MD.finditer(line):
                urls.append(m.group(1))
            for m in LOCAL_HTML_IMG.finditer(line):
                urls.append(m.group(1))
            for m in LOCAL_HTML_SRCSET.finditer(line):
                urls.append(m.group(1).split()[0])
            for url in urls:
                if url.startswith(("http://", "https://", "data:")):
                    continue
                path_part = url.split("#", 1)[0].split("?", 1)[0]
                if not path_part.lower().endswith(".svg"):
                    continue
                target = (md.parent / path_part).resolve()
                if not target.is_file():
                    errors.append(
                        LintError(
                            str(md.relative_to(repo_root)),
                            "broken-svg-ref",
                            f"Missing SVG target: {url}",
                        )
                    )
                else:
                    referenced_svgs.add(target)

    for svg in sorted(actual_svgs - referenced_svgs):
        errors.append(
            LintError(
                str(svg.relative_to(repo_root)),
                "orphan-svg",
                "SVG is not referenced by any active Markdown file",
            )
        )

    return errors
