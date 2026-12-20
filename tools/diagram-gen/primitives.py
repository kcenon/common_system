"""Low-level SVG element builder primitives with collision-free defaults."""

from __future__ import annotations

from html import escape
from typing import Iterable, List, Optional, Tuple

from .theme import FONT_MONO, FONT_SANS, Theme, estimate_text_width


def _fmt(n: float) -> str:
    if abs(n - round(n)) < 1e-6:
        return str(int(round(n)))
    return f"{n:.1f}"


class SvgCanvas:
    """Builds a self-contained, accessible SVG document."""

    def __init__(self, width: float, height: float, aria_label: str, theme: Theme, title: str = ""):
        self.width = width
        self.height = height
        self.aria_label = aria_label
        self.title_text = title or aria_label
        self.theme = theme
        self.elements: List[str] = []
        self._label_boxes: List[Tuple[float, float, float, float]] = []

    def defs(self) -> str:
        t = self.theme
        markers = []
        for pname, pstyle in t.palettes.items():
            markers.append(
                f'    <marker id="arrow-{pname}" viewBox="0 0 10 10" refX="8.5" refY="5" '
                f'markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">\n'
                f'      <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="{pstyle.arrow}"/>\n'
                f'    </marker>'
            )
        return (
            "  <defs>\n"
            '    <filter id="shadow" x="-4%" y="-4%" width="108%" height="114%">\n'
            f'      <feDropShadow dx="0" dy="1.5" stdDeviation="2" '
            f'flood-color="{t.shadow_color}" flood-opacity="{t.shadow_opacity}"/>\n'
            "    </filter>\n"
            + "\n".join(markers)
            + "\n  </defs>"
        )

    def add_raw(self, snippet: str) -> None:
        self.elements.append(snippet)

    def add_header(
        self,
        title: str,
        subtitle: str = "",
        badges: Optional[Iterable[Tuple[str, str]]] = None,
    ) -> float:
        """Render top title, subtitle, optional right-aligned badges, and divider."""
        t = self.theme
        self.elements.append(
            f'  <rect width="{_fmt(self.width)}" height="{_fmt(self.height)}" '
            f'rx="12" fill="{t.bg}" stroke="{t.border}" stroke-width="1"/>'
        )
        self.elements.append(
            f'  <text x="24" y="34" font-family="{FONT_SANS}" font-size="16" '
            f'font-weight="700" fill="{t.title}">{escape(title)}</text>'
        )
        if subtitle:
            self.elements.append(
                f'  <text x="24" y="54" font-family="{FONT_SANS}" font-size="12" '
                f'fill="{t.subtitle}">{escape(subtitle)}</text>'
            )
        if badges:
            cursor_x = self.width - 24
            for text, pal_key in reversed(list(badges)):
                pal = t.palette(pal_key)
                pw = max(56.0, estimate_text_width(text, 10.5) + 18)
                px = cursor_x - pw
                self.add_pill(px, 20, pw, 20, text, pal_key)
                cursor_x = px - 8
        self.elements.append(
            f'  <line x1="24" y1="66" x2="{_fmt(self.width - 24)}" y2="66" '
            f'stroke="{t.divider}" stroke-width="1"/>'
        )
        return 78.0

    def add_pill(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        text: str,
        palette: str = "slate",
        font_size: float = 10.0,
    ) -> None:
        pal = self.theme.palette(palette)
        cx = x + w / 2.0
        cy = y + h / 2.0 + font_size * 0.35
        self.elements.append(
            f'  <g class="dg-pill">\n'
            f'    <rect x="{_fmt(x)}" y="{_fmt(y)}" width="{_fmt(w)}" height="{_fmt(h)}" '
            f'rx="{_fmt(h / 2.0)}" fill="{pal.pill_bg}" stroke="{pal.stroke}" stroke-width="1"/>\n'
            f'    <text x="{_fmt(cx)}" y="{_fmt(cy)}" font-family="{FONT_SANS}" '
            f'font-size="{_fmt(font_size)}" font-weight="600" fill="{pal.header_text}" '
            f'text-anchor="middle">{escape(text)}</text>\n'
            f'  </g>'
        )

    def add_card(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        lines: Optional[List[str]] = None,
        palette: str = "slate",
        badge: Optional[str] = None,
        dashed: bool = False,
        mono_body: bool = False,
        header_band: bool = True,
        stroke_width: float = 1.5,
        opacity: float = 1.0,
        group_class: str = "dg-card",
        title_center: bool = False,
    ) -> None:
        """Render a styled card with optional header band and non-overlapping text."""
        pal = self.theme.palette(palette)
        dash_attr = ' stroke-dasharray="6,4"' if dashed else ""
        op_attr = f' opacity="{opacity:.2f}"' if opacity < 0.99 else ""
        parts = [f'  <g class="{group_class}"{op_attr}>']
        parts.append(
            f'    <rect x="{_fmt(x)}" y="{_fmt(y)}" width="{_fmt(w)}" height="{_fmt(h)}" '
            f'rx="10" fill="{pal.fill}" stroke="{pal.stroke}" '
            f'stroke-width="{_fmt(stroke_width)}"{dash_attr} filter="url(#shadow)"/>'
        )
        body_lines = lines or []
        if header_band and (body_lines or group_class == "dg-container"):
            hdr_h = 28.0
            parts.append(
                f'    <path d="M{_fmt(x + 10)},{_fmt(y)} h{_fmt(w - 20)} '
                f'a10,10 0 0 1 10,10 v{_fmt(hdr_h - 10)} h-{_fmt(w)} '
                f'v-{_fmt(hdr_h - 10)} a10,10 0 0 1 10,-10 z" '
                f'fill="{pal.header_fill}" opacity="0.90"/>'
            )
            parts.append(
                f'    <line x1="{_fmt(x)}" y1="{_fmt(y + hdr_h)}" '
                f'x2="{_fmt(x + w)}" y2="{_fmt(y + hdr_h)}" '
                f'stroke="{pal.stroke}" stroke-width="0.8" opacity="0.45"/>'
            )
            tx = x + w / 2.0 if title_center else x + 14.0
            anchor = ' text-anchor="middle"' if title_center else ""
            parts.append(
                f'    <text x="{_fmt(tx)}" y="{_fmt(y + 18.5)}" '
                f'font-family="{FONT_SANS}" font-size="12.5" font-weight="700" '
                f'fill="{pal.header_text}"{anchor}>{escape(title)}</text>'
            )
            if badge:
                bw = max(50.0, estimate_text_width(badge, 10.0) + 16)
                bx = x + w - bw - 10.0
                by = y + 5.0
                parts.append(
                    f'    <rect x="{_fmt(bx)}" y="{_fmt(by)}" width="{_fmt(bw)}" height="18" '
                    f'rx="9" fill="{pal.pill_bg}" stroke="{pal.stroke}" stroke-width="1"/>'
                )
                parts.append(
                    f'    <text x="{_fmt(bx + bw / 2.0)}" y="{_fmt(by + 12.5)}" '
                    f'font-family="{FONT_SANS}" font-size="10" font-weight="600" '
                    f'fill="{pal.header_text}" text-anchor="middle">{escape(badge)}</text>'
                )
            body_y = y + hdr_h + 16.0
        else:
            # Compact card without separate header divider
            if not body_lines:
                cy = y + h / 2.0 + 4.5
                parts.append(
                    f'    <text x="{_fmt(x + w / 2.0)}" y="{_fmt(cy)}" '
                    f'font-family="{FONT_SANS}" font-size="12" font-weight="700" '
                    f'fill="{pal.header_text}" text-anchor="middle">{escape(title)}</text>'
                )
                body_y = y + h
            else:
                parts.append(
                    f'    <text x="{_fmt(x + 14.0)}" y="{_fmt(y + 21.0)}" '
                    f'font-family="{FONT_SANS}" font-size="12" font-weight="700" '
                    f'fill="{pal.header_text}">{escape(title)}</text>'
                )
                if badge:
                    bw = max(48.0, estimate_text_width(badge, 9.5) + 14)
                    bx = x + w - bw - 10.0
                    by = y + 6.0
                    parts.append(
                        f'    <rect x="{_fmt(bx)}" y="{_fmt(by)}" width="{_fmt(bw)}" height="17" '
                        f'rx="8.5" fill="{pal.pill_bg}" stroke="{pal.stroke}" stroke-width="1"/>'
                    )
                    parts.append(
                        f'    <text x="{_fmt(bx + bw / 2.0)}" y="{_fmt(by + 12.0)}" '
                        f'font-family="{FONT_SANS}" font-size="9.5" font-weight="600" '
                        f'fill="{pal.header_text}" text-anchor="middle">{escape(badge)}</text>'
                    )
                body_y = y + 38.0

        font_fam = FONT_MONO if mono_body else FONT_SANS
        fsize = 10.5 if mono_body else 11.0
        for idx, line in enumerate(body_lines):
            ly = body_y + idx * 16.5
            anchor = ' text-anchor="middle"' if title_center and not header_band else ""
            lx = x + w / 2.0 if (title_center and not header_band) else x + 14.0
            parts.append(
                f'    <text x="{_fmt(lx)}" y="{_fmt(ly)}" font-family="{font_fam}" '
                f'font-size="{_fmt(fsize)}" fill="{pal.body_text}"{anchor}>{escape(line)}</text>'
            )
        parts.append("  </g>")
        self.elements.append("\n".join(parts))

    def add_state(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        name: str,
        subtitle: str = "",
        palette: str = "blue",
    ) -> None:
        pal = self.theme.palette(palette)
        rx = h / 2.0
        parts = [
            '  <g class="dg-card">',
            f'    <rect x="{_fmt(x)}" y="{_fmt(y)}" width="{_fmt(w)}" height="{_fmt(h)}" '
            f'rx="{_fmt(rx)}" fill="{pal.fill}" stroke="{pal.stroke}" '
            f'stroke-width="1.8" filter="url(#shadow)"/>',
        ]
        cx = x + w / 2.0
        if subtitle:
            parts.append(
                f'    <text x="{_fmt(cx)}" y="{_fmt(y + h / 2.0 - 2.0)}" '
                f'font-family="{FONT_SANS}" font-size="12.5" font-weight="700" '
                f'fill="{pal.header_text}" text-anchor="middle">{escape(name)}</text>'
            )
            parts.append(
                f'    <text x="{_fmt(cx)}" y="{_fmt(y + h / 2.0 + 13.0)}" '
                f'font-family="{FONT_SANS}" font-size="10.2" '
                f'fill="{self.theme.muted}" text-anchor="middle">{escape(subtitle)}</text>'
            )
        else:
            parts.append(
                f'    <text x="{_fmt(cx)}" y="{_fmt(y + h / 2.0 + 4.5)}" '
                f'font-family="{FONT_SANS}" font-size="12.5" font-weight="700" '
                f'fill="{pal.header_text}" text-anchor="middle">{escape(name)}</text>'
            )
        parts.append("  </g>")
        self.elements.append("\n".join(parts))

    def add_edge_label(self, cx: float, cy: float, text: str, palette: str = "slate") -> None:
        if not text:
            return
        pal = self.theme.palette(palette)
        lw = estimate_text_width(text, 10.0) + 14.0
        lh = 18.0
        # Avoid overlapping previously placed edge labels
        for _ in range(12):
            x1, y1, x2, y2 = cx - lw / 2.0, cy - lh / 2.0, cx + lw / 2.0, cy + lh / 2.0
            collision = False
            for ox1, oy1, ox2, oy2 in self._label_boxes:
                if x1 < ox2 + 3 and x2 + 3 > ox1 and y1 < oy2 + 2 and y2 + 2 > oy1:
                    collision = True
                    cy += 21.0
                    break
            if not collision:
                break
        x1, y1 = cx - lw / 2.0, cy - lh / 2.0
        self._label_boxes.append((x1, y1, x1 + lw, y1 + lh))
        self.elements.append(
            f'  <g class="dg-edge-label">\n'
            f'    <rect x="{_fmt(x1)}" y="{_fmt(y1)}" width="{_fmt(lw)}" height="{_fmt(lh)}" '
            f'rx="4" fill="{self.theme.label_bg}" fill-opacity="0.95" '
            f'stroke="{self.theme.label_border}" stroke-width="0.9"/>\n'
            f'    <text x="{_fmt(cx)}" y="{_fmt(cy + 3.5)}" font-family="{FONT_SANS}" '
            f'font-size="10" font-weight="600" fill="{pal.arrow}" '
            f'text-anchor="middle">{escape(text)}</text>\n'
            f'  </g>'
        )

    def add_polyline(
        self,
        points: List[Tuple[float, float]],
        palette: str = "slate",
        dashed: bool = False,
        arrow_end: bool = True,
        label: str = "",
        label_pos: Optional[Tuple[float, float]] = None,
        stroke_width: float = 1.6,
        opacity: float = 1.0,
    ) -> None:
        pal = self.theme.palette(palette)
        d = " ".join(
            f"{'M' if i == 0 else 'L'} {_fmt(px)} {_fmt(py)}"
            for i, (px, py) in enumerate(points)
        )
        dash = ' stroke-dasharray="5,4"' if dashed else ""
        marker = f' marker-end="url(#arrow-{palette})"' if arrow_end else ""
        op = f' opacity="{opacity:.2f}"' if opacity < 0.99 else ""
        self.elements.append(
            f'  <path d="{d}" fill="none" stroke="{pal.arrow}" '
            f'stroke-width="{_fmt(stroke_width)}"{dash}{marker}{op}/>'
        )
        if label:
            if label_pos is None:
                # Pick longest segment midpoint
                best_len, best_mid = -1.0, points[0]
                for i in range(len(points) - 1):
                    x1, y1 = points[i]
                    x2, y2 = points[i + 1]
                    seg = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
                    if seg > best_len:
                        best_len = seg
                        best_mid = ((x1 + x2) / 2.0, (y1 + y2) / 2.0)
                lx, ly = best_mid
            else:
                lx, ly = label_pos
            self.add_edge_label(lx, ly, label, palette=palette)

    def add_legend(
        self,
        y: float,
        items: List[Tuple[str, str, str]],
    ) -> None:
        """Render bottom legend strip.

        Each item is (kind, palette, label) where kind in {'solid', 'dashed', 'box'}.
        """
        t = self.theme
        w = self.width - 48.0
        self.elements.append(
            f'  <g class="dg-legend">\n'
            f'    <rect x="24" y="{_fmt(y)}" width="{_fmt(w)}" height="32" '
            f'rx="8" fill="{t.palette("slate").fill}" stroke="{t.divider}" stroke-width="1"/>'
        )
        cx = 40.0
        cy = y + 16.0
        for kind, pal_key, label in items:
            pal = t.palette(pal_key)
            if kind == "solid":
                self.elements.append(
                    f'    <line x1="{_fmt(cx)}" y1="{_fmt(cy)}" x2="{_fmt(cx + 26)}" '
                    f'y2="{_fmt(cy)}" stroke="{pal.arrow}" stroke-width="1.8" '
                    f'marker-end="url(#arrow-{pal_key})"/>'
                )
            elif kind == "dashed":
                self.elements.append(
                    f'    <line x1="{_fmt(cx)}" y1="{_fmt(cy)}" x2="{_fmt(cx + 26)}" '
                    f'y2="{_fmt(cy)}" stroke="{pal.arrow}" stroke-width="1.8" '
                    f'stroke-dasharray="5,3" marker-end="url(#arrow-{pal_key})"/>'
                )
            else:
                self.elements.append(
                    f'    <rect x="{_fmt(cx + 2)}" y="{_fmt(cy - 6)}" width="22" height="12" '
                    f'rx="3" fill="{pal.fill}" stroke="{pal.stroke}" stroke-width="1.3" '
                    f'stroke-dasharray="4,2"/>'
                )
            tx = cx + 34.0
            self.elements.append(
                f'    <text x="{_fmt(tx)}" y="{_fmt(cy + 3.5)}" font-family="{FONT_SANS}" '
                f'font-size="10.5" fill="{t.muted}">{escape(label)}</text>'
            )
            cx = tx + estimate_text_width(label, 10.5) + 24.0
        self.elements.append("  </g>")

    def to_svg(self) -> str:
        header = (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="0 0 {_fmt(self.width)} {_fmt(self.height)}" '
            f'width="{_fmt(self.width)}" height="{_fmt(self.height)}" '
            f'role="img" aria-label="{escape(self.aria_label)}">\n'
            f'  <title>{escape(self.title_text)}</title>'
        )
        body = "\n".join(self.elements)
        return f"{header}\n{self.defs()}\n{body}\n</svg>\n"
