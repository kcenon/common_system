#!/usr/bin/env python3
"""Synchronize and verify bilingual BASELINE(.kr).md tables from canonical JSON.

Usage:
  python3 ci/perf/sync_baseline_doc.py --json docs/performance/baseline.ubuntu-24.04.json \
      --en docs/performance/BASELINE.md --kr docs/performance/BASELINE.kr.md --check
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

PERF_DIR = Path(__file__).resolve().parent
if str(PERF_DIR) not in sys.path:
    sys.path.insert(0, str(PERF_DIR))

from compare_benchmarks import (  # noqa: E402
    BenchSeries,
    format_duration_ns,
    load_series,
    validate_benchmark_json,
)

START_MARKER = "<!-- PERF-BASELINE-START -->"
END_MARKER = "<!-- PERF-BASELINE-END -->"


def _format_throughput(series: BenchSeries) -> str:
    if series.bytes_per_sec:
        bps = statistics.median(series.bytes_per_sec)
        if bps >= 1024.0 * 1024.0 * 1024.0:
            return f"{bps / (1024.0 * 1024.0 * 1024.0):.2f} GiB/s"
        if bps >= 1024.0 * 1024.0:
            return f"{bps / (1024.0 * 1024.0):.2f} MiB/s"
        if bps >= 1024.0:
            return f"{bps / 1024.0:.2f} KiB/s"
        return f"{bps:.1f} B/s"
    if series.items_per_sec:
        ips = statistics.median(series.items_per_sec)
        if ips >= 1_000_000.0:
            return f"{ips / 1_000_000.0:.2f}M items/s"
        if ips >= 1_000.0:
            return f"{ips / 1_000.0:.2f}K items/s"
        return f"{ips:.1f} items/s"
    return "-"


def render_baseline_block(
    data: Dict[str, Any],
    series_map: Dict[str, BenchSeries],
    lang: str = "en",
) -> str:
    """Render provenance metadata and benchmark table for EN or KR docs."""
    ctx = data.get("context") if isinstance(data.get("context"), dict) else {}
    is_kr = lang == "kr"

    lines: List[str] = []
    prov_items: List[Tuple[str, str]] = []
    if ctx:
        labels = {
            "date": ("측정 일시", "Measurement date"),
            "git_sha": ("소스 리비전", "Source revision"),
            "runner": ("실행 러너", "Runner"),
            "compiler": ("컴파일러", "Compiler"),
            "build_flags": ("빌드 플래그", "Build flags"),
            "num_cpus": ("논리 CPU", "Logical CPUs"),
            "layer": ("테스트 계층", "Testing layer"),
        }
        for key in ("date", "git_sha", "runner", "compiler", "build_flags", "num_cpus", "layer"):
            if key in ctx and ctx[key] not in (None, ""):
                val = str(ctx[key])
                if key == "compiler" and ctx.get("compiler_version"):
                    val = f"{val} {ctx['compiler_version']}"
                label = labels[key][0] if is_kr else labels[key][1]
                prov_items.append((label, val))

    if prov_items:
        for label, val in prov_items:
            lines.append(f"- **{label}**: `{val}`")
        lines.append("")

    has_cpu = any(s.cpu_times_ns for s in series_map.values())
    has_allocs = any("allocs_per_op" in s.counters for s in series_map.values())
    has_bytes = any("bytes_per_op" in s.counters for s in series_map.values())
    has_tput = any(s.items_per_sec or s.bytes_per_sec for s in series_map.values())

    headers = ["벤치마크" if is_kr else "Benchmark", "중앙값" if is_kr else "Median"]
    aligns = [":---", "---:"]
    if has_cpu:
        headers.append("CPU 시간" if is_kr else "CPU Time")
        aligns.append("---:")
    if has_allocs:
        headers.append("할당/연산" if is_kr else "Allocs/op")
        aligns.append("---:")
    if has_bytes:
        headers.append("바이트/연산" if is_kr else "Bytes/op")
        aligns.append("---:")
    if has_tput:
        headers.append("처리량" if is_kr else "Throughput")
        aligns.append("---:")

    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join(aligns) + " |")

    for name in series_map:
        s = series_map[name]
        if not s.times_ns:
            continue
        row = [f"`{name}`", format_duration_ns(statistics.median(s.times_ns))]
        if has_cpu:
            row.append(
                format_duration_ns(statistics.median(s.cpu_times_ns))
                if s.cpu_times_ns
                else "-"
            )
        if has_allocs:
            vals = s.counters.get("allocs_per_op")
            row.append(f"{statistics.median(vals):.2f}" if vals else "-")
        if has_bytes:
            vals = s.counters.get("bytes_per_op")
            row.append(f"{statistics.median(vals):.1f}" if vals else "-")
        if has_tput:
            row.append(_format_throughput(s))
        lines.append("| " + " | ".join(row) + " |")

    return "\n".join(lines)


def replace_marker_block(doc_text: str, new_block: str, doc_path: Path) -> str:
    start_idx = doc_text.find(START_MARKER)
    end_idx = doc_text.find(END_MARKER)
    if start_idx == -1 or end_idx == -1 or end_idx < start_idx:
        raise ValueError(
            f"{doc_path}: missing or malformed '{START_MARKER}' / '{END_MARKER}' markers"
        )
    before = doc_text[: start_idx + len(START_MARKER)]
    after = doc_text[end_idx:]
    return f"{before}\n\n{new_block}\n\n{after}"


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sync or check baseline markdown docs against canonical JSON."
    )
    parser.add_argument("--json", type=Path, required=True, help="Canonical baseline JSON.")
    parser.add_argument("--en", type=Path, help="English BASELINE.md file.")
    parser.add_argument("--kr", type=Path, help="Korean BASELINE.kr.md file.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Verify docs match JSON.")
    mode.add_argument("--update", action="store_true", help="Update docs from JSON.")
    mode.add_argument(
        "--validate-only", action="store_true", help="Validate JSON schema only."
    )
    args = parser.parse_args(argv)

    if not args.json.is_file():
        print(f"Error: baseline JSON not found: {args.json}", file=sys.stderr)
        return 1

    try:
        data = json.loads(args.json.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"Error: failed to parse {args.json}: {exc}", file=sys.stderr)
        return 1

    errors = validate_benchmark_json(data, str(args.json))
    if errors:
        for err in errors:
            print(f"Schema error: {err}", file=sys.stderr)
        return 1

    if args.validate_only:
        return 0

    targets: List[Tuple[Path, str]] = []
    if args.en:
        targets.append((args.en, "en"))
    if args.kr:
        targets.append((args.kr, "kr"))

    if not targets:
        parser.error("--check and --update require at least one of --en or --kr")

    series_map = load_series([args.json], validate_schema=False)

    drift_found = False
    for path, lang in targets:
        if not path.is_file():
            print(f"Error: target document not found: {path}", file=sys.stderr)
            return 1
        current = path.read_text(encoding="utf-8")
        rendered = render_baseline_block(data, series_map, lang=lang)
        try:
            expected = replace_marker_block(current, rendered, path)
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

        if args.check:
            if current != expected:
                print(
                    f"Drift detected: {path} is out of sync with {args.json}. "
                    "Run sync_baseline_doc.py --update.",
                    file=sys.stderr,
                )
                drift_found = True
        elif args.update:
            if current != expected:
                path.write_text(expected, encoding="utf-8")

    return 1 if drift_found else 0


if __name__ == "__main__":
    raise SystemExit(main())
