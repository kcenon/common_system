#!/usr/bin/env python3
"""Statistical A/B benchmark comparator for the kcenon C++20 ecosystem.

Supports Google Benchmark JSON (and compatible custom JSON) outputs from
interleaved A/B runs on GitHub-hosted runners. Uses pure Python stdlib only.
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

TIME_UNIT_TO_NS: Dict[str, float] = {
    "ns": 1.0,
    "us": 1_000.0,
    "ms": 1_000_000.0,
    "s": 1_000_000_000.0,
}

DETERMINISTIC_COUNTERS: Tuple[str, ...] = (
    "allocs_per_op",
    "bytes_per_op",
    "cpu_instructions",
    "syscalls_per_op",
    "peak_rss_bytes",
)

STICKY_MARKER = "<!-- kcenon-perf-report -->"


@dataclass
class BenchSeries:
    name: str
    times_ns: List[float] = field(default_factory=list)
    counters: Dict[str, List[float]] = field(default_factory=dict)
    bytes_per_sec: List[float] = field(default_factory=list)
    items_per_sec: List[float] = field(default_factory=list)


@dataclass
class ComparisonRow:
    name: str
    base_median_ns: float
    head_median_ns: float
    delta_pct: float
    p_value: Optional[float]
    cv_base_pct: float
    cv_head_pct: float
    n_base: int
    n_head: int
    status: str  # REGRESSION | IMPROVEMENT | NOISY | NEUTRAL
    reason: str
    det_notes: List[str] = field(default_factory=list)


def expand_inputs(patterns: Sequence[str]) -> List[Path]:
    paths: List[Path] = []
    for pat in patterns:
        matched = sorted(glob.glob(pat))
        if matched:
            paths.extend(Path(p) for p in matched)
        else:
            p = Path(pat)
            if p.exists():
                paths.append(p)
    return paths


def _normalize_name(entry: Dict[str, Any]) -> str:
    run_name = entry.get("run_name") or entry.get("name") or "unknown"
    return str(run_name)


def load_series(paths: Sequence[Path]) -> Dict[str, BenchSeries]:
    """Load benchmark samples from one or more Google Benchmark JSON files."""
    raw_iterations: Dict[str, BenchSeries] = {}
    agg_medians: Dict[str, BenchSeries] = {}

    for path in paths:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"Warning: failed to read {path}: {exc}", file=sys.stderr)
            continue

        entries = data.get("benchmarks", [])
        if not isinstance(entries, list):
            continue

        for entry in entries:
            if not isinstance(entry, dict):
                continue
            run_type = entry.get("run_type", "iteration")
            agg_name = entry.get("aggregate_name", "")
            name = _normalize_name(entry)

            if "real_time" not in entry:
                continue
            unit = str(entry.get("time_unit", "ns"))
            scale = TIME_UNIT_TO_NS.get(unit, 1.0)
            time_ns = float(entry["real_time"]) * scale

            if run_type == "aggregate":
                if agg_name != "median":
                    continue
                target_map = agg_medians
            else:
                target_map = raw_iterations

            series = target_map.setdefault(name, BenchSeries(name=name))
            series.times_ns.append(time_ns)

            for key in DETERMINISTIC_COUNTERS:
                if key in entry and isinstance(entry[key], (int, float)):
                    series.counters.setdefault(key, []).append(float(entry[key]))

            if "bytes_per_second" in entry and isinstance(
                entry["bytes_per_second"], (int, float)
            ):
                series.bytes_per_sec.append(float(entry["bytes_per_second"]))
            if "items_per_second" in entry and isinstance(
                entry["items_per_second"], (int, float)
            ):
                series.items_per_sec.append(float(entry["items_per_second"]))

    merged: Dict[str, BenchSeries] = {}
    all_names = set(raw_iterations.keys()) | set(agg_medians.keys())
    for name in sorted(all_names):
        if name in raw_iterations and raw_iterations[name].times_ns:
            merged[name] = raw_iterations[name]
        elif name in agg_medians and agg_medians[name].times_ns:
            merged[name] = agg_medians[name]
    return merged


def cv_percent(values: Sequence[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = statistics.fmean(values)
    if mean <= 0.0:
        return 0.0
    return (statistics.stdev(values) / mean) * 100.0


def mann_whitney_u_pvalue(xs: Sequence[float], ys: Sequence[float]) -> Optional[float]:
    """Two-sided Mann-Whitney U p-value using normal approximation with tie correction."""
    n1, n2 = len(xs), len(ys)
    if n1 < 3 or n2 < 3:
        return None

    combined = [(v, 0) for v in xs] + [(v, 1) for v in ys]
    combined.sort(key=lambda item: item[0])

    n = n1 + n2
    ranks = [0.0] * n
    tie_counts: List[int] = []
    i = 0
    while i < n:
        j = i + 1
        while j < n and combined[j][0] == combined[i][0]:
            j += 1
        avg_rank = (i + 1 + j) / 2.0
        for k in range(i, j):
            ranks[k] = avg_rank
        count = j - i
        if count > 1:
            tie_counts.append(count)
        i = j

    r1 = sum(ranks[idx] for idx, (_, grp) in enumerate(combined) if grp == 0)
    u1 = r1 - (n1 * (n1 + 1)) / 2.0
    u2 = (n1 * n2) - u1
    u = min(u1, u2)

    mean_u = (n1 * n2) / 2.0
    tie_term = sum(t**3 - t for t in tie_counts)
    var_factor = (n**3 - n - tie_term) / (n * (n - 1)) if n > 1 else 0.0
    var_u = (n1 * n2 / 12.0) * var_factor
    if var_u <= 0.0:
        return 1.0

    # Continuity correction
    z = (abs(u - mean_u) - 0.5) / math.sqrt(var_u)
    if z <= 0.0:
        return 1.0
    return math.erfc(z / math.sqrt(2.0))


def format_duration_ns(ns: float) -> str:
    if ns >= 1_000_000_000.0:
        return f"{ns / 1_000_000_000.0:.3f} s"
    if ns >= 1_000_000.0:
        return f"{ns / 1_000_000.0:.3f} ms"
    if ns >= 1_000.0:
        return f"{ns / 1_000.0:.2f} us"
    return f"{ns:.2f} ns"


def compare_series(
    base_map: Dict[str, BenchSeries],
    head_map: Dict[str, BenchSeries],
    threshold_pct: float = 10.0,
    det_threshold_pct: float = 2.0,
    noise_cv_pct: float = 15.0,
    alpha: float = 0.05,
) -> List[ComparisonRow]:
    rows: List[ComparisonRow] = []
    common_names = sorted(set(base_map.keys()) & set(head_map.keys()))

    for name in common_names:
        b = base_map[name]
        h = head_map[name]
        if not b.times_ns or not h.times_ns:
            continue

        b_med = statistics.median(b.times_ns)
        h_med = statistics.median(h.times_ns)
        delta_pct = ((h_med - b_med) / b_med * 100.0) if b_med > 0.0 else 0.0
        cv_b = cv_percent(b.times_ns)
        cv_h = cv_percent(h.times_ns)
        p_val = mann_whitney_u_pvalue(b.times_ns, h.times_ns)

        det_notes: List[str] = []
        det_regressed = False
        for key in DETERMINISTIC_COUNTERS:
            if key in b.counters and key in h.counters:
                bm = statistics.median(b.counters[key])
                hm = statistics.median(h.counters[key])
                if bm > 0.0:
                    d_pct = (hm - bm) / bm * 100.0
                    if d_pct > det_threshold_pct:
                        det_regressed = True
                        det_notes.append(f"{key}: {bm:.1f} -> {hm:.1f} (+{d_pct:.1f}%)")
                elif hm > 0.0:
                    det_regressed = True
                    det_notes.append(f"{key}: 0 -> {hm:.1f}")

        is_noisy = max(cv_b, cv_h) > noise_cv_pct
        is_sig = (p_val is not None and p_val < alpha) or (
            p_val is None and abs(delta_pct) > threshold_pct * 1.5
        )
        strongly_sig = p_val is not None and p_val < 0.01

        if det_regressed:
            status = "REGRESSION"
            reason = "deterministic counter regression: " + "; ".join(det_notes)
        elif is_noisy and not strongly_sig:
            status = "NOISY"
            reason = f"high variance (CV {cv_b:.1f}% / {cv_h:.1f}%)"
        elif delta_pct > threshold_pct and is_sig:
            status = "REGRESSION"
            reason = f"+{delta_pct:.1f}% slower"
        elif delta_pct < -threshold_pct and is_sig:
            status = "IMPROVEMENT"
            reason = f"{delta_pct:.1f}% faster"
        else:
            status = "NEUTRAL"
            reason = "within threshold"

        rows.append(
            ComparisonRow(
                name=name,
                base_median_ns=b_med,
                head_median_ns=h_med,
                delta_pct=delta_pct,
                p_value=p_val,
                cv_base_pct=cv_b,
                cv_head_pct=cv_h,
                n_base=len(b.times_ns),
                n_head=len(h.times_ns),
                status=status,
                reason=reason,
                det_notes=det_notes,
            )
        )

    order = {"REGRESSION": 0, "IMPROVEMENT": 1, "NOISY": 2, "NEUTRAL": 3}
    rows.sort(key=lambda r: (order.get(r.status, 9), -abs(r.delta_pct), r.name))
    return rows


def _status_badge(status: str) -> str:
    return {
        "REGRESSION": "WARN: Regression",
        "IMPROVEMENT": "Faster",
        "NOISY": "Noisy",
        "NEUTRAL": "OK",
    }.get(status, status)


def render_markdown(
    rows: Sequence[ComparisonRow],
    title: str,
    threshold_pct: float,
    det_threshold_pct: float,
    noise_cv_pct: float,
    repetitions: int,
    runner: str,
) -> str:
    regressions = [r for r in rows if r.status == "REGRESSION"]
    improvements = [r for r in rows if r.status == "IMPROVEMENT"]
    noisy = [r for r in rows if r.status == "NOISY"]
    neutral = [r for r in rows if r.status == "NEUTRAL"]

    lines: List[str] = [
        STICKY_MARKER,
        f"## {title}",
        "",
        f"- **Runner**: `{runner}` | **Interleaved rounds**: `{repetitions}` | "
        f"**Thresholds**: wall-clock `>{threshold_pct:.0f}%` (`p < 0.05`), "
        f"deterministic `>{det_threshold_pct:.0f}%`, noise CV `>{noise_cv_pct:.0f}%`",
        f"- **Summary**: **{len(regressions)} regression(s)**, "
        f"**{len(improvements)} improvement(s)**, "
        f"**{len(noisy)} noisy**, **{len(neutral)} neutral** (total `{len(rows)}` benchmarks)",
        "",
    ]

    if regressions:
        lines.extend(
            [
                "> [!WARNING]",
                f"> Detected **{len(regressions)} potential performance regression(s)** "
                "(soft-gate warning; merge is not blocked).",
                "",
            ]
        )
    elif not rows:
        lines.extend(
            [
                "> [!NOTE]",
                "> No overlapping benchmarks were found between base and head.",
                "",
            ]
        )
        return "\n".join(lines)

    def build_table(subset: Sequence[ComparisonRow]) -> List[str]:
        tbl = [
            "| Benchmark | Base (median) | Head (median) | Delta | p-value | CV (B / H) | Status |",
            "| :--- | ---: | ---: | ---: | ---: | ---: | :--- |",
        ]
        for r in subset:
            p_str = f"{r.p_value:.4f}" if r.p_value is not None else "n/a"
            sign = "+" if r.delta_pct > 0 else ""
            cv_str = f"{r.cv_base_pct:.1f}% / {r.cv_head_pct:.1f}%"
            note = f" ({'; '.join(r.det_notes)})" if r.det_notes else ""
            tbl.append(
                f"| `{r.name}` | {format_duration_ns(r.base_median_ns)} | "
                f"{format_duration_ns(r.head_median_ns)} | "
                f"**{sign}{r.delta_pct:.1f}%** | {p_str} | {cv_str} | "
                f"{_status_badge(r.status)}{note} |"
            )
        return tbl

    max_inline = 25
    if len(rows) <= max_inline:
        lines.extend(build_table(rows))
    else:
        highlighted = regressions + improvements + noisy
        if highlighted:
            lines.append("### Highlighted Benchmarks")
            lines.append("")
            lines.extend(build_table(highlighted))
            lines.append("")
        lines.append(f"<details><summary>All {len(rows)} benchmarks</summary>")
        lines.append("")
        lines.extend(build_table(rows))
        lines.append("")
        lines.append("</details>")

    lines.append("")
    lines.append(
        "_Generated by `kcenon/common_system` interleaved A/B performance harness "
        "(Mann-Whitney U test, soft gate)._"
    )
    return "\n".join(lines) + "\n"


def render_single_summary(
    series_map: Dict[str, BenchSeries],
    title: str,
    runner: str,
    repetitions: int,
) -> str:
    lines: List[str] = [
        f"## {title} (Baseline Snapshot)",
        "",
        f"- **Runner**: `{runner}` | **Rounds**: `{repetitions}` | "
        f"**Benchmarks**: `{len(series_map)}`",
        "",
        "| Benchmark | Median | CV | Samples |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for name in sorted(series_map.keys()):
        s = series_map[name]
        if not s.times_ns:
            continue
        med = statistics.median(s.times_ns)
        cv = cv_percent(s.times_ns)
        lines.append(
            f"| `{name}` | {format_duration_ns(med)} | {cv:.1f}% | {len(s.times_ns)} |"
        )
    return "\n".join(lines) + "\n"


def merge_json_files(out_path: Path, in_patterns: Sequence[str]) -> int:
    inputs = expand_inputs(in_patterns)
    merged_benchmarks: List[Dict[str, Any]] = []
    context: Dict[str, Any] = {}
    for p in inputs:
        data = json.loads(p.read_text(encoding="utf-8"))
        if not context and isinstance(data.get("context"), dict):
            context = data["context"]
        benches = data.get("benchmarks", [])
        if isinstance(benches, list):
            merged_benchmarks.extend(benches)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps({"context": context, "benchmarks": merged_benchmarks}, indent=2)
        + "\n",
        encoding="utf-8",
    )
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Interleaved A/B benchmark statistical comparator."
    )
    parser.add_argument(
        "--merge-json",
        nargs="+",
        metavar=("OUT", "IN"),
        help="Merge multiple Google Benchmark JSON files into OUT.",
    )
    parser.add_argument("--base", nargs="+", help="Base benchmark JSON file(s) or globs.")
    parser.add_argument("--head", nargs="+", help="Head benchmark JSON file(s) or globs.")
    parser.add_argument(
        "--summarize",
        nargs="+",
        help="Single-side baseline summary mode (JSON file(s) or globs).",
    )
    parser.add_argument("--threshold-pct", type=float, default=10.0)
    parser.add_argument("--det-threshold-pct", type=float, default=2.0)
    parser.add_argument("--noise-cv-pct", type=float, default=15.0)
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--runner", default="ubuntu-24.04")
    parser.add_argument("--title", default="Performance A/B Report")
    parser.add_argument("--markdown-out", type=Path)
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--github-output", type=Path)
    parser.add_argument("--fail-on-regression", action="store_true")
    args = parser.parse_args(argv)

    if args.merge_json:
        if len(args.merge_json) < 2:
            parser.error("--merge-json requires OUT and at least one IN file")
        return merge_json_files(Path(args.merge_json[0]), args.merge_json[1:])

    if args.summarize:
        paths = expand_inputs(args.summarize)
        series_map = load_series(paths)
        md = render_single_summary(series_map, args.title, args.runner, args.repetitions)
        if args.markdown_out:
            args.markdown_out.write_text(md, encoding="utf-8")
        else:
            sys.stdout.write(md)
        return 0

    if not args.base or not args.head:
        parser.error("Either --merge-json, --summarize, or both --base and --head are required.")

    base_map = load_series(expand_inputs(args.base))
    head_map = load_series(expand_inputs(args.head))
    rows = compare_series(
        base_map,
        head_map,
        threshold_pct=args.threshold_pct,
        det_threshold_pct=args.det_threshold_pct,
        noise_cv_pct=args.noise_cv_pct,
    )

    md = render_markdown(
        rows=rows,
        title=args.title,
        threshold_pct=args.threshold_pct,
        det_threshold_pct=args.det_threshold_pct,
        noise_cv_pct=args.noise_cv_pct,
        repetitions=args.repetitions,
        runner=args.runner,
    )

    if args.markdown_out:
        args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_out.write_text(md, encoding="utf-8")
    else:
        sys.stdout.write(md)

    regressions = [r for r in rows if r.status == "REGRESSION"]
    improvements = [r for r in rows if r.status == "IMPROVEMENT"]
    noisy = [r for r in rows if r.status == "NOISY"]

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "summary": {
                "total": len(rows),
                "regressions": len(regressions),
                "improvements": len(improvements),
                "noisy": len(noisy),
            },
            "benchmarks": [r.__dict__ for r in rows],
        }
        args.json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as fh:
            fh.write(f"regression_count={len(regressions)}\n")
            fh.write(f"improvement_count={len(improvements)}\n")
            fh.write(f"noisy_count={len(noisy)}\n")
            fh.write(f"total_count={len(rows)}\n")
            fh.write(f"status={'warn' if regressions else 'ok'}\n")

    if args.fail_on_regression and regressions:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
