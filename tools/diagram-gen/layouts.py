"""Declarative SVG diagram layout engines (6 core layout types)."""

from __future__ import annotations

from html import escape
from typing import Any, Dict, List, Tuple

from .primitives import SvgCanvas, _fmt
from .theme import FONT_MONO, FONT_SANS, Theme, estimate_text_width


def _card_min_width(title: str, lines: List[str], badge: str = "", mono: bool = False) -> float:
    title_w = estimate_text_width(title, 12.5) + 28.0
    if badge:
        title_w += max(50.0, estimate_text_width(badge, 10.0) + 16) + 14.0
    body_f = 10.5 if mono else 11.0
    body_w = max((estimate_text_width(l, body_f, mono=mono) for l in lines), default=0.0) + 28.0
    return max(150.0, title_w, body_w)


def _card_min_height(lines: List[str], header_band: bool = True) -> float:
    if not lines:
        return 44.0
    base = 38.0 if header_band else 30.0
    return base + len(lines) * 16.5 + 10.0


def render_layered(spec: Dict[str, Any], theme: Theme) -> str:
    """Stacked horizontal layer bands with optional side columns and nested child cards."""
    layers = spec.get("layers", [])
    side_panels = spec.get("side_panels", [])
    notes = spec.get("notes", [])
    legend = spec.get("legend", [])

    margin = 24.0
    gap = 18.0
    child_gap = 12.0

    side_w = 270.0 if side_panels else 0.0
    side_gap = 20.0 if side_panels else 0.0

    # Measure required main column width
    main_w = float(spec.get("main_width", 760.0))
    for layer in layers:
        children = layer.get("children", [])
        if children:
            cols = int(layer.get("columns", len(children)))
            req_cw = 0.0
            for ch in children:
                cw = _card_min_width(
                    ch.get("title", ""),
                    ch.get("lines", []),
                    ch.get("badge", ""),
                    ch.get("mono", False),
                )
                req_cw = max(req_cw, cw)
            needed = cols * req_cw + (cols - 1) * child_gap + 28.0
            main_w = max(main_w, needed)
        else:
            needed = _card_min_width(
                layer.get("title", ""),
                layer.get("lines", []),
                layer.get("badge", ""),
                layer.get("mono", False),
            )
            main_w = max(main_w, needed)

    if side_panels:
        for sp in side_panels:
            side_w = max(
                side_w,
                _card_min_width(sp.get("title", ""), sp.get("lines", []), sp.get("badge", ""), sp.get("mono", False)),
            )

    total_w = max(840.0, margin * 2 + main_w + side_gap + side_w)
    if not side_panels:
        main_w = total_w - margin * 2

    # Compute layer heights
    layer_layouts: List[Dict[str, Any]] = []
    cur_y = 78.0
    for layer in layers:
        children = layer.get("children", [])
        if children:
            cols = max(1, int(layer.get("columns", len(children))))
            rows = (len(children) + cols - 1) // cols
            cw = (main_w - 28.0 - (cols - 1) * child_gap) / cols
            row_heights: List[float] = []
            for r in range(rows):
                rh = 0.0
                for c in range(cols):
                    idx = r * cols + c
                    if idx < len(children):
                        ch = children[idx]
                        rh = max(rh, _card_min_height(ch.get("lines", []), header_band=ch.get("header_band", True)))
                row_heights.append(rh)
            lh = 38.0 + sum(row_heights) + max(0, rows - 1) * child_gap + 14.0
            layer_layouts.append(
                {
                    "spec": layer,
                    "y": cur_y,
                    "h": lh,
                    "cols": cols,
                    "cw": cw,
                    "row_heights": row_heights,
                }
            )
        else:
            lh = _card_min_height(layer.get("lines", []), header_band=True)
            layer_layouts.append({"spec": layer, "y": cur_y, "h": lh})
        cur_y += lh + gap

    main_end_y = cur_y - gap if layers else cur_y

    # Layout side panels on the right starting at y=78
    side_layouts: List[Dict[str, Any]] = []
    side_cur_y = 78.0
    for sp in side_panels:
        sh = max(float(sp.get("min_height", 0)), _card_min_height(sp.get("lines", []), header_band=True))
        side_layouts.append({"spec": sp, "y": side_cur_y, "h": sh})
        side_cur_y += sh + gap
    side_end_y = side_cur_y - gap if side_panels else 78.0

    content_end_y = max(main_end_y, side_end_y)
    notes_y = content_end_y + 14.0
    notes_h = 0.0
    if notes:
        notes_h = 20.0 + len(notes) * 16.0
        content_end_y = notes_y + notes_h

    legend_y = content_end_y + 14.0
    total_h = (legend_y + 48.0) if legend else (content_end_y + 22.0)

    canvas = SvgCanvas(
        total_w,
        total_h,
        spec.get("aria_label", spec.get("title", "Layered Architecture")),
        theme,
        title=spec.get("title", ""),
    )
    badges = [(b["text"], b.get("palette", "slate")) for b in spec.get("badges", [])]
    canvas.add_header(spec.get("title", ""), spec.get("subtitle", ""), badges=badges)

    # Render main layers and downward arrows between them
    for idx, lay in enumerate(layer_layouts):
        sp = lay["spec"]
        ly, lh = lay["y"], lay["h"]
        children = sp.get("children", [])
        if children:
            canvas.add_card(
                margin,
                ly,
                main_w,
                lh,
                sp.get("title", ""),
                lines=[],
                palette=sp.get("palette", "blue"),
                badge=sp.get("badge"),
                dashed=sp.get("dashed", False),
                header_band=True,
                group_class="dg-container",
            )
            cols = lay["cols"]
            cw = lay["cw"]
            cy = ly + 38.0
            for r, rh in enumerate(lay["row_heights"]):
                for c in range(cols):
                    ci = r * cols + c
                    if ci >= len(children):
                        break
                    ch = children[ci]
                    cx = margin + 14.0 + c * (cw + child_gap)
                    canvas.add_card(
                        cx,
                        cy,
                        cw,
                        rh,
                        ch.get("title", ""),
                        lines=ch.get("lines", []),
                        palette=ch.get("palette", "slate"),
                        badge=ch.get("badge"),
                        dashed=ch.get("dashed", False),
                        mono_body=ch.get("mono", False),
                        header_band=ch.get("header_band", True),
                    )
                cy += rh + child_gap
        else:
            canvas.add_card(
                margin,
                ly,
                main_w,
                lh,
                sp.get("title", ""),
                lines=sp.get("lines", []),
                palette=sp.get("palette", "slate"),
                badge=sp.get("badge"),
                dashed=sp.get("dashed", False),
                mono_body=sp.get("mono", False),
                header_band=True,
            )

        if idx < len(layer_layouts) - 1 and sp.get("connect_next", True):
            nxt = layer_layouts[idx + 1]
            mid_x = margin + main_w / 2.0
            lbl = sp.get("arrow_label", "")
            canvas.add_polyline(
                [(mid_x, ly + lh), (mid_x, nxt["y"] - 2.0)],
                palette=sp.get("arrow_palette", "slate"),
                dashed=sp.get("arrow_dashed", False),
                label=lbl,
            )

    # Render side panels and optional connections from main column
    side_x = margin + main_w + side_gap
    for s_lay in side_layouts:
        sp = s_lay["spec"]
        sy, sh = s_lay["y"], s_lay["h"]
        canvas.add_card(
            side_x,
            sy,
            side_w,
            sh,
            sp.get("title", ""),
            lines=sp.get("lines", []),
            palette=sp.get("palette", "teal"),
            badge=sp.get("badge"),
            dashed=sp.get("dashed", False),
            mono_body=sp.get("mono", False),
            header_band=True,
        )
        if sp.get("connect_from_layer") is not None:
            li = int(sp["connect_from_layer"])
            if 0 <= li < len(layer_layouts):
                src = layer_layouts[li]
                cy = max(src["y"] + 20.0, min(src["y"] + src["h"] - 20.0, sy + sh / 2.0))
                canvas.add_polyline(
                    [(margin + main_w, cy), (side_x - 2.0, cy)],
                    palette=sp.get("arrow_palette", "amber"),
                    dashed=sp.get("arrow_dashed", True),
                    label=sp.get("arrow_label", ""),
                )

    if notes:
        t = theme
        canvas.add_raw(
            f'  <g class="dg-note">\n'
            f'    <rect x="{_fmt(margin)}" y="{_fmt(notes_y)}" width="{_fmt(total_w - margin * 2)}" '
            f'height="{_fmt(notes_h)}" rx="8" fill="{t.palette("slate").fill}" '
            f'stroke="{t.palette("slate").stroke}" stroke-width="1" stroke-dasharray="4,3"/>'
        )
        for idx, note in enumerate(notes):
            canvas.add_raw(
                f'    <text x="{_fmt(margin + 14)}" y="{_fmt(notes_y + 18 + idx * 16)}" '
                f'font-family="{FONT_SANS}" font-size="11" fill="{t.muted}">{escape(note)}</text>'
            )
        canvas.add_raw("  </g>")

    if legend:
        canvas.add_legend(legend_y, [(i["kind"], i.get("palette", "slate"), i["label"]) for i in legend])

    return canvas.to_svg()


def render_pipeline(spec: Dict[str, Any], theme: Theme) -> str:
    """Horizontal multi-lane stage pipelines with callouts and branching."""
    lanes = spec.get("lanes", [])
    legend = spec.get("legend", [])
    margin = 24.0
    lane_gap = 18.0
    stage_gap = 28.0

    # Measure max width needed across all lanes
    max_lane_w = 880.0
    lane_infos: List[Dict[str, Any]] = []
    for lane in lanes:
        stages = lane.get("stages", [])
        sws = [
            _card_min_width(s.get("title", ""), s.get("lines", []), s.get("badge", ""), s.get("mono", False))
            for s in stages
        ]
        sh = max(
            (_card_min_height(s.get("lines", []), header_band=s.get("header_band", False)) for s in stages),
            default=46.0,
        )
        total_sw = sum(sws) + max(0, len(stages) - 1) * stage_gap + 28.0
        max_lane_w = max(max_lane_w, total_sw)
        lane_notes = lane.get("notes", [])
        note_h = (len(lane_notes) * 16.0 + 16.0) if lane_notes else 0.0
        lh = 38.0 + sh + (12.0 + note_h if note_h else 0.0) + 14.0
        lane_infos.append({"spec": lane, "sws": sws, "sh": sh, "note_h": note_h, "lh": lh})

    total_w = margin * 2 + max_lane_w
    cur_y = 78.0
    for li in lane_infos:
        li["y"] = cur_y
        cur_y += li["lh"] + lane_gap
    content_end = cur_y - lane_gap if lane_infos else 78.0
    legend_y = content_end + 14.0
    total_h = (legend_y + 48.0) if legend else (content_end + 22.0)

    canvas = SvgCanvas(
        total_w,
        total_h,
        spec.get("aria_label", spec.get("title", "Pipeline")),
        theme,
        title=spec.get("title", ""),
    )
    badges = [(b["text"], b.get("palette", "slate")) for b in spec.get("badges", [])]
    canvas.add_header(spec.get("title", ""), spec.get("subtitle", ""), badges=badges)

    for li in lane_infos:
        lane = li["spec"]
        ly, lh = li["y"], li["lh"]
        canvas.add_card(
            margin,
            ly,
            max_lane_w,
            lh,
            lane.get("title", ""),
            lines=[],
            palette=lane.get("palette", "blue"),
            badge=lane.get("badge"),
            dashed=lane.get("dashed", False),
            header_band=True,
            group_class="dg-container",
        )
        stages = lane.get("stages", [])
        sws = li["sws"]
        sh = li["sh"]
        extra_pad = (max_lane_w - 28.0 - sum(sws) - max(0, len(stages) - 1) * stage_gap) / max(1, len(stages))
        sx = margin + 14.0
        sy = ly + 38.0
        for idx, st in enumerate(stages):
            cw = sws[idx] + max(0.0, extra_pad)
            canvas.add_card(
                sx,
                sy,
                cw,
                sh,
                st.get("title", ""),
                lines=st.get("lines", []),
                palette=st.get("palette", lane.get("palette", "slate")),
                badge=st.get("badge"),
                mono_body=st.get("mono", False),
                header_band=st.get("header_band", False),
                title_center=True,
            )
            if idx < len(stages) - 1:
                ay = sy + sh / 2.0
                canvas.add_polyline(
                    [(sx + cw, ay), (sx + cw + stage_gap - 2.0, ay)],
                    palette=lane.get("arrow_palette", lane.get("palette", "slate")),
                    dashed=st.get("arrow_dashed", False),
                    label=st.get("arrow_label", ""),
                )
            sx += cw + stage_gap

        lane_notes = lane.get("notes", [])
        if lane_notes:
            ny = sy + sh + 12.0
            nh = li["note_h"]
            t = theme
            canvas.add_raw(
                f'  <g class="dg-note">\n'
                f'    <rect x="{_fmt(margin + 14)}" y="{_fmt(ny)}" '
                f'width="{_fmt(max_lane_w - 28)}" height="{_fmt(nh)}" rx="8" '
                f'fill="{t.palette("amber").fill}" stroke="{t.palette("amber").stroke}" '
                f'stroke-width="1" stroke-dasharray="4,3"/>'
            )
            for nidx, note in enumerate(lane_notes):
                canvas.add_raw(
                    f'    <text x="{_fmt(margin + 26)}" y="{_fmt(ny + 18 + nidx * 16)}" '
                    f'font-family="{FONT_SANS}" font-size="11" fill="{t.muted}">{escape(note)}</text>'
                )
            canvas.add_raw("  </g>")

    if legend:
        canvas.add_legend(legend_y, [(i["kind"], i.get("palette", "slate"), i["label"]) for i in legend])
    return canvas.to_svg()


def render_state_machine(spec: Dict[str, Any], theme: Theme) -> str:
    """Grid-placed pill state machine with orthogonal transitions and legend."""
    states = spec.get("states", [])
    transitions = spec.get("transitions", [])
    legend = spec.get("legend", [])
    margin = 30.0
    col_gap = 120.0
    row_gap = 74.0

    # Auto-size each state pill from text width
    box_map: Dict[str, Dict[str, Any]] = {}
    max_col, max_row = 0, 0
    col_widths: Dict[int, float] = {}
    for st in states:
        sid = st["id"]
        label = st.get("label", sid)
        sub = st.get("subtitle", "")
        w = max(130.0, estimate_text_width(label, 12.5) + 34.0, estimate_text_width(sub, 10.2) + 34.0)
        h = 50.0 if sub else 44.0
        col = int(st.get("col", 0))
        row = int(st.get("row", 0))
        max_col = max(max_col, col)
        max_row = max(max_row, row)
        col_widths[col] = max(col_widths.get(col, 0.0), w)
        box_map[sid] = {"spec": st, "w": w, "h": h, "col": col, "row": row}

    col_x: Dict[int, float] = {}
    cx = margin
    for c in range(max_col + 1):
        col_x[c] = cx
        cx += col_widths.get(c, 150.0) + col_gap

    total_w = max(840.0, cx - col_gap + margin)
    row_y: Dict[int, float] = {}
    cy = 96.0
    for r in range(max_row + 1):
        row_y[r] = cy
        cy += 50.0 + row_gap

    content_end = cy - row_gap + 24.0
    legend_y = content_end + 14.0
    total_h = (legend_y + 48.0) if legend else (content_end + 22.0)

    canvas = SvgCanvas(
        total_w,
        total_h,
        spec.get("aria_label", spec.get("title", "State Machine")),
        theme,
        title=spec.get("title", ""),
    )
    badges = [(b["text"], b.get("palette", "slate")) for b in spec.get("badges", [])]
    canvas.add_header(spec.get("title", ""), spec.get("subtitle", ""), badges=badges)

    for sid, b in box_map.items():
        c, r = b["col"], b["row"]
        b["x"] = col_x[c] + (col_widths[c] - b["w"]) / 2.0
        b["y"] = row_y[r]
        st = b["spec"]
        canvas.add_state(
            b["x"],
            b["y"],
            b["w"],
            b["h"],
            st.get("label", sid),
            subtitle=st.get("subtitle", ""),
            palette=st.get("palette", "blue"),
        )

    for tr in transitions:
        s = box_map[tr["from"]]
        t = box_map[tr["to"]]
        pal = tr.get("palette", "slate")
        dashed = tr.get("dashed", False)
        lbl = tr.get("label", "")
        route = tr.get("route", "auto")

        sx, sy = s["x"] + s["w"] / 2.0, s["y"] + s["h"] / 2.0
        tx, ty = t["x"] + t["w"] / 2.0, t["y"] + t["h"] / 2.0
        if route == "top_arc":
            arc_y = min(s["y"], t["y"]) - 28.0
            pts = [(sx, s["y"]), (sx, arc_y), (tx, arc_y), (tx, t["y"] - 2.0)]
            lpos = ((sx + tx) / 2.0, arc_y)
        elif route == "bottom_arc":
            arc_y = max(s["y"] + s["h"], t["y"] + t["h"]) + 32.0
            pts = [(sx, s["y"] + s["h"]), (sx, arc_y), (tx, arc_y), (tx, t["y"] + t["h"] + 2.0)]
            lpos = ((sx + tx) / 2.0, arc_y)
        elif s["row"] == t["row"]:
            if tx > sx:
                pts = [(s["x"] + s["w"], sy), (t["x"] - 2.0, ty)]
            else:
                arc_y = s["y"] + s["h"] + 28.0
                pts = [(sx, s["y"] + s["h"]), (sx, arc_y), (tx, arc_y), (tx, t["y"] + t["h"] + 2.0)]
            lpos = None
        elif s["col"] == t["col"]:
            if ty > sy:
                pts = [(sx, s["y"] + s["h"]), (tx, t["y"] - 2.0)]
            else:
                pts = [(sx, s["y"]), (tx, t["y"] + t["h"] + 2.0)]
            lpos = None
        else:
            # Orthogonal elbow
            if tx > sx:
                pts = [(s["x"] + s["w"], sy), (tx, sy), (tx, t["y"] - 2.0 if ty > sy else t["y"] + t["h"] + 2.0)]
            else:
                pts = [(s["x"], sy), (tx, sy), (tx, t["y"] - 2.0 if ty > sy else t["y"] + t["h"] + 2.0)]
            lpos = ((pts[0][0] + pts[1][0]) / 2.0, sy)

        canvas.add_polyline(pts, palette=pal, dashed=dashed, label=lbl, label_pos=lpos)

    if legend:
        canvas.add_legend(legend_y, [(i["kind"], i.get("palette", "slate"), i["label"]) for i in legend])
    return canvas.to_svg()


def render_sequence(spec: Dict[str, Any], theme: Theme) -> str:
    """Participant columns, dashed lifelines, and horizontal sequence messages."""
    participants = spec.get("participants", [])
    messages = spec.get("messages", [])
    legend = spec.get("legend", [])
    margin = 28.0
    col_gap = 34.0

    # Measure column widths from participant names and action labels
    p_widths: Dict[str, float] = {}
    for p in participants:
        pid = p["id"]
        p_widths[pid] = max(140.0, estimate_text_width(p.get("label", pid), 12.0) + 32.0)

    # Ensure sufficient gap between adjacent lifelines for message labels
    step_y = 54.0
    header_y = 84.0
    lifeline_start = header_y + 42.0
    total_msg_h = max(1, len(messages)) * step_y + 24.0
    lifeline_end = lifeline_start + total_msg_h

    p_x: Dict[str, float] = {}
    cur_x = margin
    for p in participants:
        pid = p["id"]
        p_x[pid] = cur_x + p_widths[pid] / 2.0
        cur_x += p_widths[pid] + col_gap

    # Stretch columns if message labels between neighboring participants are wider
    for _ in range(len(participants)):
        for m in messages:
            f_idx = next(i for i, p in enumerate(participants) if p["id"] == m["from"])
            t_idx = next(i for i, p in enumerate(participants) if p["id"] == m["to"])
            if f_idx == t_idx:
                continue
            lo, hi = min(f_idx, t_idx), max(f_idx, t_idx)
            needed = estimate_text_width(m.get("label", ""), 10.0) + 34.0
            span = p_x[participants[hi]["id"]] - p_x[participants[lo]["id"]]
            if span < needed:
                delta = needed - span
                for k in range(hi, len(participants)):
                    p_x[participants[k]["id"]] += delta

    last_p = participants[-1]
    total_w = max(840.0, p_x[last_p["id"]] + p_widths[last_p["id"]] / 2.0 + margin)
    legend_y = lifeline_end + 18.0
    total_h = (legend_y + 48.0) if legend else (lifeline_end + 26.0)

    canvas = SvgCanvas(
        total_w,
        total_h,
        spec.get("aria_label", spec.get("title", "Sequence Diagram")),
        theme,
        title=spec.get("title", ""),
    )
    badges = [(b["text"], b.get("palette", "slate")) for b in spec.get("badges", [])]
    canvas.add_header(spec.get("title", ""), spec.get("subtitle", ""), badges=badges)

    # Lifelines behind messages
    for p in participants:
        pid = p["id"]
        cx = p_x[pid]
        pal = theme.palette(p.get("palette", "blue"))
        canvas.add_raw(
            f'  <line x1="{_fmt(cx)}" y1="{_fmt(lifeline_start)}" '
            f'x2="{_fmt(cx)}" y2="{_fmt(lifeline_end)}" '
            f'stroke="{pal.stroke}" stroke-width="1.6" stroke-dasharray="6,4" opacity="0.55"/>'
        )
        pw = p_widths[pid]
        canvas.add_state(cx - pw / 2.0, header_y, pw, 40.0, p.get("label", pid), palette=p.get("palette", "blue"))

    # Messages
    for idx, m in enumerate(messages):
        my = lifeline_start + 34.0 + idx * step_y
        sx = p_x[m["from"]]
        tx = p_x[m["to"]]
        pal = m.get("palette", "slate")
        lbl = m.get("label", "")
        dashed = m.get("dashed", False)
        if m["from"] == m["to"]:
            # Self-call card on lifeline
            bw = max(140.0, estimate_text_width(lbl, 11.0) + 28.0)
            canvas.add_card(
                sx - bw / 2.0,
                my - 18.0,
                bw,
                36.0,
                lbl,
                palette=pal,
                header_band=False,
                title_center=True,
            )
        else:
            offset = -2.0 if tx > sx else 2.0
            canvas.add_polyline(
                [(sx, my), (tx + offset, my)],
                palette=pal,
                dashed=dashed,
                label="",
            )
            canvas.add_edge_label((sx + tx) / 2.0, my - 15.0, lbl, palette=pal)

    if legend:
        canvas.add_legend(legend_y, [(i["kind"], i.get("palette", "slate"), i["label"]) for i in legend])
    return canvas.to_svg()


def render_graph(spec: Dict[str, Any], theme: Theme) -> str:
    """Grid-positioned component or class nodes with orthogonal routed edges."""
    nodes = spec.get("nodes", [])
    edges = spec.get("edges", [])
    legend = spec.get("legend", [])
    margin = 28.0
    col_gap = 64.0
    row_gap = 56.0

    max_col, max_row = 0, 0
    col_widths: Dict[int, float] = {}
    row_heights: Dict[int, float] = {}
    node_map: Dict[str, Dict[str, Any]] = {}

    for n in nodes:
        nid = n["id"]
        lines = n.get("lines", [])
        mono = n.get("mono", False)
        w = max(
            180.0,
            _card_min_width(n.get("title", nid), lines, n.get("badge", ""), mono=mono),
        )
        h = _card_min_height(lines, header_band=True)
        col = int(n.get("col", 0))
        row = int(n.get("row", 0))
        max_col = max(max_col, col)
        max_row = max(max_row, row)
        col_widths[col] = max(col_widths.get(col, 0.0), w)
        row_heights[row] = max(row_heights.get(row, 0.0), h)
        node_map[nid] = {"spec": n, "w": w, "h": h, "col": col, "row": row}

    col_x: Dict[int, float] = {}
    cx = margin
    for c in range(max_col + 1):
        col_x[c] = cx
        cx += col_widths.get(c, 200.0) + col_gap
    total_w = max(840.0, cx - col_gap + margin)

    row_y: Dict[int, float] = {}
    cy = 84.0
    for r in range(max_row + 1):
        row_y[r] = cy
        cy += row_heights.get(r, 70.0) + row_gap
    content_end = cy - row_gap + 14.0
    legend_y = content_end + 14.0
    total_h = (legend_y + 48.0) if legend else (content_end + 22.0)

    canvas = SvgCanvas(
        total_w,
        total_h,
        spec.get("aria_label", spec.get("title", "Component Graph")),
        theme,
        title=spec.get("title", ""),
    )
    badges = [(b["text"], b.get("palette", "slate")) for b in spec.get("badges", [])]
    canvas.add_header(spec.get("title", ""), spec.get("subtitle", ""), badges=badges)

    for nid, info in node_map.items():
        c, r = info["col"], info["row"]
        info["x"] = col_x[c] + (col_widths[c] - info["w"]) / 2.0
        info["y"] = row_y[r] + (row_heights[r] - info["h"]) / 2.0
        n = info["spec"]
        canvas.add_card(
            info["x"],
            info["y"],
            info["w"],
            info["h"],
            n.get("title", nid),
            lines=n.get("lines", []),
            palette=n.get("palette", "blue"),
            badge=n.get("badge"),
            dashed=n.get("dashed", False),
            mono_body=n.get("mono", False),
            header_band=True,
        )

    for e in edges:
        s = node_map[e["from"]]
        t = node_map[e["to"]]
        pal = e.get("palette", "slate")
        dashed = e.get("dashed", False)
        lbl = e.get("label", "")
        sx, sy = s["x"] + s["w"] / 2.0, s["y"] + s["h"] / 2.0
        tx, ty = t["x"] + t["w"] / 2.0, t["y"] + t["h"] / 2.0

        if s["row"] == t["row"]:
            if tx > sx:
                pts = [(s["x"] + s["w"], sy), (t["x"] - 2.0, ty)]
            else:
                pts = [(s["x"], sy), (t["x"] + t["w"] + 2.0, ty)]
            lpos = None
        elif s["col"] == t["col"]:
            if ty > sy:
                pts = [(sx, s["y"] + s["h"]), (tx, t["y"] - 2.0)]
            else:
                pts = [(sx, s["y"]), (tx, t["y"] + t["h"] + 2.0)]
            lpos = None
        else:
            # Orthogonal gutter channel between rows
            mid_y = (s["y"] + s["h"] + t["y"]) / 2.0 if ty > sy else (t["y"] + t["h"] + s["y"]) / 2.0
            start_y = s["y"] + s["h"] if ty > sy else s["y"]
            end_y = t["y"] - 2.0 if ty > sy else t["y"] + t["h"] + 2.0
            pts = [(sx, start_y), (sx, mid_y), (tx, mid_y), (tx, end_y)]
            lpos = ((sx + tx) / 2.0, mid_y)
        canvas.add_polyline(pts, palette=pal, dashed=dashed, label=lbl, label_pos=lpos)

    if legend:
        canvas.add_legend(legend_y, [(i["kind"], i.get("palette", "slate"), i["label"]) for i in legend])
    return canvas.to_svg()


def render_memory_layout(spec: Dict[str, Any], theme: Theme) -> str:
    """Wire-format / packet / memory layout diagram with proportional byte/bit rows."""
    rows = spec.get("rows", [])
    notes = spec.get("notes", [])
    margin = 24.0
    total_w = float(spec.get("width", 900.0))
    row_w = total_w - margin * 2
    row_h = 62.0
    row_gap = 18.0

    cur_y = 84.0
    total_h = cur_y + len(rows) * (row_h + row_gap) + (len(notes) * 16.0 + 26.0 if notes else 20.0)
    canvas = SvgCanvas(
        total_w,
        total_h,
        spec.get("aria_label", spec.get("title", "Wire Format Layout")),
        theme,
        title=spec.get("title", ""),
    )
    badges = [(b["text"], b.get("palette", "slate")) for b in spec.get("badges", [])]
    canvas.add_header(spec.get("title", ""), spec.get("subtitle", ""), badges=badges)

    for row in rows:
        fields = row.get("fields", [])
        total_units = max(1.0, sum(float(f.get("units", 1)) for f in fields))
        fx = margin
        for f in fields:
            fw = row_w * (float(f.get("units", 1)) / total_units)
            canvas.add_card(
                fx,
                cur_y,
                fw - 4.0,
                row_h,
                f.get("name", ""),
                lines=[f.get("meta", "")] if f.get("meta") else [],
                palette=f.get("palette", "blue"),
                mono_body=True,
                header_band=False,
                title_center=True,
            )
            fx += fw
        cur_y += row_h + row_gap

    if notes:
        t = theme
        nh = len(notes) * 16.0 + 18.0
        canvas.add_raw(
            f'  <g class="dg-note">\n'
            f'    <rect x="{_fmt(margin)}" y="{_fmt(cur_y)}" width="{_fmt(row_w)}" '
            f'height="{_fmt(nh)}" rx="8" fill="{t.palette("slate").fill}" '
            f'stroke="{t.palette("slate").stroke}" stroke-width="1" stroke-dasharray="4,3"/>'
        )
        for idx, note in enumerate(notes):
            canvas.add_raw(
                f'    <text x="{_fmt(margin + 14)}" y="{_fmt(cur_y + 18 + idx * 16)}" '
                f'font-family="{FONT_MONO}" font-size="10.5" fill="{t.muted}">{escape(note)}</text>'
            )
        canvas.add_raw("  </g>")

    return canvas.to_svg()


LAYOUT_RENDERERS = {
    "layered": render_layered,
    "pipeline": render_pipeline,
    "state_machine": render_state_machine,
    "sequence": render_sequence,
    "graph": render_graph,
    "memory_layout": render_memory_layout,
}


def render_spec(spec: Dict[str, Any], theme: Theme) -> str:
    kind = spec.get("type", "layered")
    if kind not in LAYOUT_RENDERERS:
        raise ValueError(f"Unsupported diagram type: {kind!r}")
    return LAYOUT_RENDERERS[kind](spec, theme)
