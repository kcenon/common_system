"""Ecosystem 14-repository topology SVG generator (master + per-repo self)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .primitives import SvgCanvas
from .theme import THEMES, Theme, estimate_text_width


def load_topology(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def render_ecosystem_svg(
    topo: Dict[str, Any],
    theme: Theme,
    highlight_repo: Optional[str] = None,
) -> str:
    """Render all 14 repositories across Tier 0-6 + Infra with clean bus routing."""
    tiers = topo["tiers"]
    repos = topo["repos"]
    by_name = {r["name"]: r for r in repos}
    by_tier: Dict[int, List[Dict[str, Any]]] = {t["id"]: [] for t in tiers}
    for r in repos:
        by_tier[r["tier"]].append(r)

    if highlight_repo and highlight_repo not in by_name:
        raise ValueError(f"Unknown repository in topology: {highlight_repo!r}")

    margin = 24.0
    left_bus_w = 110.0
    right_bus_w = 124.0
    band_x = margin + left_bus_w
    band_w = 1040.0
    total_w = band_x + band_w + right_bus_w + margin

    card_h = 60.0
    band_pad_top = 34.0
    band_pad_bot = 12.0
    band_h = band_pad_top + card_h + band_pad_bot
    band_gap = 18.0
    card_gap = 16.0

    # Position tiers vertically
    tier_y: Dict[int, float] = {}
    cur_y = 78.0
    for t in tiers:
        tier_y[t["id"]] = cur_y
        cur_y += band_h + band_gap

    legend_y = cur_y - band_gap + 14.0
    total_h = legend_y + 48.0

    title = (
        f"kcenon Ecosystem Topology -- {highlight_repo}"
        if highlight_repo
        else "kcenon 14-Repository Ecosystem Topology"
    )
    subtitle = (
        f"SSOT v{topo['schema_version']} | Verified {topo['verified_date']} | "
        f"vcpkg-registry {topo['vcpkg_registry_sha'][:10]}"
    )
    aria = (
        f"kcenon 14-repository ecosystem dependency graph highlighting {highlight_repo}"
        if highlight_repo
        else "kcenon 14-repository ecosystem dependency graph across Tiers 0 to 6 and infrastructure"
    )
    badges = [("14 Repos", "indigo"), ("Tiers 0-6 + Infra", "slate")]
    if highlight_repo:
        hr = by_name[highlight_repo]
        badges.insert(0, (f"Tier {hr['tier']} | {hr['cpp']}", tiers[hr["tier"]]["palette"]))

    canvas = SvgCanvas(total_w, total_h, aria, theme, title=title)
    canvas.add_header(title, subtitle, badges=badges)

    # Determine which repos are dimmed vs emphasized in self-highlight mode
    related: set[str] = set()
    if highlight_repo:
        hr = by_name[highlight_repo]
        related.add(highlight_repo)
        related.update(hr.get("required", []))
        related.update(hr.get("optional", []))
        for r in repos:
            if highlight_repo in r.get("required", []) or highlight_repo in r.get("optional", []):
                related.add(r["name"])

    # Compute card geometry and draw tier containers + repo cards
    card_pos: Dict[str, Tuple[float, float, float, float, str]] = {}
    for t in tiers:
        tid = t["id"]
        ty = tier_y[tid]
        pal = t["palette"]
        canvas.add_card(
            band_x,
            ty,
            band_w,
            band_h,
            t["label"],
            lines=[],
            palette=pal,
            dashed=(tid == 7),
            header_band=True,
            group_class="dg-container",
            opacity=0.88 if highlight_repo else 1.0,
        )
        t_repos = by_tier[tid]
        n = max(1, len(t_repos))
        cw = (band_w - 28.0 - (n - 1) * card_gap) / n
        cy = ty + band_pad_top
        for idx, r in enumerate(t_repos):
            cx = band_x + 14.0 + idx * (cw + card_gap)
            name = r["name"]
            is_self = name == highlight_repo
            dimmed = bool(highlight_repo and name not in related)
            badge_parts = []
            if is_self:
                badge_parts.append("Current")
            elif r["status"] == "experimental":
                badge_parts.append("exp")
            else:
                badge_parts.append(r["cpp"])
            badge = " | ".join(badge_parts)
            # Keep summary concise so text fits comfortably inside card width
            max_summary_px = cw - 28.0
            summary = r["summary"]
            while len(summary) > 12 and estimate_text_width(summary, 10.5) > max_summary_px:
                summary = summary[: len(summary) - 4].rstrip() + "..."
            ver_tag = f"v{r['version']}" if r["version"] != "rolling" else "rolling"
            line2 = f"{ver_tag} | {r['license'].replace(' WITH LLVM-exception', '+LLVM')}"
            canvas.add_card(
                cx,
                cy,
                cw,
                card_h,
                name,
                lines=[summary, line2],
                palette=pal,
                badge=badge,
                dashed=(r["status"] == "experimental" or tid == 7),
                header_band=False,
                stroke_width=2.6 if is_self else 1.5,
                opacity=0.45 if dimmed else 1.0,
            )
            card_pos[name] = (cx, cy, cw, card_h, pal)

    # Route orthogonal edges through dedicated left/right vertical rail channels
    # Providers on left bus: common_system, thread_system, container_system, logger_system
    # Providers on right bus: network_system, monitoring_system, database_system, messaging_system, pacs_system
    left_rails = {
        "common_system": margin + 14.0,
        "thread_system": margin + 38.0,
        "container_system": margin + 62.0,
        "logger_system": margin + 86.0,
    }
    right_x0 = band_x + band_w
    right_rails = {
        "network_system": right_x0 + 22.0,
        "monitoring_system": right_x0 + 44.0,
        "database_system": right_x0 + 66.0,
        "messaging_system": right_x0 + 88.0,
        "pacs_system": right_x0 + 108.0,
    }

    # Collect edges to draw
    edges: List[Tuple[str, str, bool]] = []
    for r in repos:
        src = r["name"]
        for dst in r.get("required", []):
            edges.append((src, dst, False))
        for dst in r.get("optional", []):
            edges.append((src, dst, True))

    if highlight_repo:
        edges = [e for e in edges if e[0] == highlight_repo or e[1] == highlight_repo]

    # Route each edge from consumer (src) to provider (dst) cleanly along bus rails
    for idx, (src, dst, optional) in enumerate(edges):
        sx, sy, sw, sh, src_pal = card_pos[src]
        dx, dy, dw, dh, dst_pal = card_pos[dst]
        src_tier = by_name[src]["tier"]
        dst_tier = by_name[dst]["tier"]
        is_emph = highlight_repo in (src, dst)
        opacity = 0.95 if (not highlight_repo or is_emph) else 0.25
        sw_line = 2.0 if is_emph else 1.4

        if dst in left_rails:
            rail_x = left_rails[dst]
            # Exit src on left side (slightly offset per target to separate lines)
            off = (list(left_rails).index(dst) - 1.5) * 4.5
            s_exit_y = sy + sh / 2.0 + off
            d_enter_y = dy + dh / 2.0 + ((idx % 3) - 1) * 3.0
            # Drop along the left gutter of the band if src is not leftmost in band
            src_idx_in_tier = [x["name"] for x in by_tier[src_tier]].index(src)
            dst_idx_in_tier = [x["name"] for x in by_tier[dst_tier]].index(dst)
            pts: List[Tuple[float, float]] = []
            if src_idx_in_tier == 0:
                pts.append((sx, s_exit_y))
            else:
                gutter_y = tier_y[src_tier] + band_h + 6.0 + (idx % 3) * 3.0
                pts.extend([(sx + 16.0, sy + sh), (sx + 16.0, gutter_y), (band_x - 8.0, gutter_y)])
            pts.append((rail_x, pts[-1][1]))
            if dst_idx_in_tier == 0:
                pts.extend([(rail_x, d_enter_y), (dx - 2.0, d_enter_y)])
            else:
                dgutter_y = tier_y[dst_tier] + band_h + 6.0
                pts.extend([(rail_x, dgutter_y), (dx + 16.0, dgutter_y), (dx + 16.0, dy + dh + 2.0)])
            canvas.add_polyline(
                pts,
                palette=dst_pal if not highlight_repo else ("rose" if src == highlight_repo and not optional else dst_pal),
                dashed=optional,
                stroke_width=sw_line,
                opacity=opacity,
            )
        else:
            rail_x = right_rails.get(dst, right_x0 + 82.0)
            src_list = [x["name"] for x in by_tier[src_tier]]
            dst_list = [x["name"] for x in by_tier[dst_tier]]
            src_idx = src_list.index(src)
            dst_idx = dst_list.index(dst)
            pts = []
            if src_idx == len(src_list) - 1:
                pts.append((sx + sw, sy + sh / 2.0 + ((idx % 3) - 1) * 4.0))
            else:
                gutter_y = tier_y[src_tier] + band_h + 6.0 + (idx % 3) * 3.0
                pts.extend([(sx + sw - 16.0, sy + sh), (sx + sw - 16.0, gutter_y)])
            pts.append((rail_x, pts[-1][1]))
            if dst_idx == len(dst_list) - 1:
                d_enter_y = dy + dh / 2.0 + ((idx % 3) - 1) * 4.0
                pts.extend([(rail_x, d_enter_y), (dx + dw + 2.0, d_enter_y)])
            else:
                dgutter_y = tier_y[dst_tier] + band_h + 6.0 + (dst_idx * 4.0)
                pts.extend([(rail_x, dgutter_y), (dx + dw - 16.0, dgutter_y), (dx + dw - 16.0, dy + dh + 2.0)])
            canvas.add_polyline(
                pts,
                palette=dst_pal,
                dashed=optional,
                stroke_width=sw_line,
                opacity=opacity,
            )

    legend_items = [
        ("solid", "indigo", "Required dependency (Consumer -> Provider)"),
        ("dashed", "amber", "Optional / Integrated dependency or test peer"),
        ("box", "slate", "Experimental / Infrastructure boundary"),
    ]
    canvas.add_legend(legend_y, legend_items)
    return canvas.to_svg()


def render_ecosystem_markdown_table(
    topo: Dict[str, Any],
    current_repo: Optional[str] = None,
) -> str:
    """Render the canonical 14-repository Markdown catalog table from topology SSOT."""
    lines = [
        "| Tier | System | Status | Description | Repository |",
        "|------|--------|--------|-------------|------------|",
    ]
    for r in topo["repos"]:
        tier_label = "Infra" if r["tier"] == 7 else str(r["tier"])
        name = r["name"]
        sys_col = f"**{name}** *(Current)*" if name == current_repo else name
        status = f"`{r['status']}`"
        cpp = r.get("cpp", "")
        summary = r["summary"]
        desc = f"{cpp}: {summary}" if cpp else summary
        url = f"https://github.com/kcenon/{name}"
        lines.append(f"| {tier_label} | {sys_col} | {status} | {desc} | [Repo]({url}) |")
    return "\n".join(lines) + "\n"
