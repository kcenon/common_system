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
import re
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

VALID_LAYERS = ("L0", "L1", "L2", "L3a", "L3b", "L4")
VALID_RUN_TYPES = ("iteration", "aggregate")

STICKY_MARKER = "<!-- kcenon-perf-report -->"


@dataclass
class BenchSeries:
    name: str
    times_ns: List[float] = field(default_factory=list)
    cpu_times_ns: List[float] = field(default_factory=list)
    p99_ns: List[float] = field(default_factory=list)
    counters: Dict[str, List[float]] = field(default_factory=dict)
    bytes_per_sec: List[float] = field(default_factory=list)
    items_per_sec: List[float] = field(default_factory=list)
    zero_alloc_expected: bool = False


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
    det_regressed: bool = False
    wall_regressed: bool = False
    p99_delta_pct: Optional[float] = None
    ci_low_pct: Optional[float] = None
    ci_high_pct: Optional[float] = None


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


def _is_nonneg_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
        and float(value) >= 0.0
    )


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_benchmark_json(data: Any, source: str = "<input>") -> List[str]:
    """Validate a benchmark JSON payload against benchmark-result.schema.json."""
    errors: List[str] = []
    if not isinstance(data, dict):
        return [f"{source}: top-level JSON value must be an object"]

    if "schema_version" in data:
        sv = data["schema_version"]
        if not _is_int(sv) or sv < 1:
            errors.append(f"{source}: 'schema_version' must be an integer >= 1")

    if "context" in data:
        ctx = data["context"]
        if not isinstance(ctx, dict):
            errors.append(f"{source}: 'context' must be an object")
        else:
            if "num_cpus" in ctx and (not _is_int(ctx["num_cpus"]) or ctx["num_cpus"] < 1):
                errors.append(f"{source}: 'context.num_cpus' must be an integer >= 1")
            if "layer" in ctx and ctx["layer"] not in VALID_LAYERS:
                errors.append(
                    f"{source}: 'context.layer' must be one of {', '.join(VALID_LAYERS)}"
                )

    if "benchmarks" not in data or not isinstance(data["benchmarks"], list):
        errors.append(f"{source}: missing or non-array 'benchmarks' field")
        return errors

    nonneg_fields = (
        "real_time",
        "cpu_time",
        "items_per_second",
        "bytes_per_second",
        "p50_ns",
        "p95_ns",
        "p99_ns",
        *DETERMINISTIC_COUNTERS,
    )
    for idx, entry in enumerate(data["benchmarks"]):
        prefix = f"{source}: benchmarks[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{prefix} must be an object")
            continue
        name = entry.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"{prefix}.name must be a non-empty string")
        if "real_time" not in entry or not _is_nonneg_number(entry["real_time"]):
            errors.append(f"{prefix}.real_time must be a finite non-negative number")
        if "time_unit" in entry and entry["time_unit"] not in TIME_UNIT_TO_NS:
            errors.append(
                f"{prefix}.time_unit must be one of {', '.join(TIME_UNIT_TO_NS)}"
            )
        if "run_type" in entry and entry["run_type"] not in VALID_RUN_TYPES:
            errors.append(
                f"{prefix}.run_type must be one of {', '.join(VALID_RUN_TYPES)}"
            )
        for fld in nonneg_fields[1:]:
            if fld in entry and not _is_nonneg_number(entry[fld]):
                errors.append(f"{prefix}.{fld} must be a finite non-negative number")
        for int_fld, min_val in (
            ("repetitions", 1),
            ("threads", 1),
            ("repetition_index", 0),
            ("iterations", 0),
        ):
            if int_fld in entry and (
                not _is_int(entry[int_fld]) or entry[int_fld] < min_val
            ):
                errors.append(f"{prefix}.{int_fld} must be an integer >= {min_val}")
        if "zero_alloc_expected" in entry:
            z = entry["zero_alloc_expected"]
            if not (isinstance(z, bool) or _is_nonneg_number(z)):
                errors.append(
                    f"{prefix}.zero_alloc_expected must be a boolean or non-negative number"
                )

    return errors


def _normalize_name(entry: Dict[str, Any]) -> str:
    run_name = entry.get("run_name") or entry.get("name") or "unknown"
    return str(run_name)


def load_series(
    paths: Sequence[Path],
    metric: str = "real_time",
    validate_schema: bool = False,
) -> Dict[str, BenchSeries]:
    """Load benchmark samples from one or more Google Benchmark JSON files."""
    raw_iterations: Dict[str, BenchSeries] = {}
    agg_medians: Dict[str, BenchSeries] = {}
    validation_errors: List[str] = []

    for path in paths:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            msg = f"{path}: failed to parse JSON: {exc}"
            if validate_schema:
                validation_errors.append(msg)
            else:
                print(f"Warning: {msg}", file=sys.stderr)
            continue

        if validate_schema:
            validation_errors.extend(validate_benchmark_json(data, str(path)))

        entries = data.get("benchmarks", [])
        if not isinstance(entries, list):
            continue

        for entry in entries:
            if not isinstance(entry, dict):
                continue
            run_type = entry.get("run_type", "iteration")
            agg_name = entry.get("aggregate_name", "")
            name = _normalize_name(entry)

            metric_key = metric if metric in entry else "real_time"
            if metric_key not in entry or not _is_nonneg_number(entry[metric_key]):
                continue
            unit = str(entry.get("time_unit", "ns"))
            scale = TIME_UNIT_TO_NS.get(unit, 1.0)
            time_ns = float(entry[metric_key]) * scale

            if run_type == "aggregate":
                if agg_name != "median":
                    continue
                target_map = agg_medians
            else:
                target_map = raw_iterations

            series = target_map.setdefault(name, BenchSeries(name=name))
            series.times_ns.append(time_ns)

            if "cpu_time" in entry and _is_nonneg_number(entry["cpu_time"]):
                series.cpu_times_ns.append(float(entry["cpu_time"]) * scale)

            if "p99_ns" in entry and _is_nonneg_number(entry["p99_ns"]):
                series.p99_ns.append(float(entry["p99_ns"]))

            z = entry.get("zero_alloc_expected")
            if isinstance(z, bool) and z:
                series.zero_alloc_expected = True
            elif isinstance(z, (int, float)) and not isinstance(z, bool) and float(z) > 0.0:
                series.zero_alloc_expected = True

            for key in DETERMINISTIC_COUNTERS:
                if key in entry and isinstance(entry[key], (int, float)) and not isinstance(
                    entry[key], bool
                ):
                    series.counters.setdefault(key, []).append(float(entry[key]))

            if "bytes_per_second" in entry and isinstance(
                entry["bytes_per_second"], (int, float)
            ):
                series.bytes_per_sec.append(float(entry["bytes_per_second"]))
            if "items_per_second" in entry and isinstance(
                entry["items_per_second"], (int, float)
            ):
                series.items_per_sec.append(float(entry["items_per_second"]))

    if validation_errors:
        raise ValueError("\n".join(validation_errors))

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


def _exact_mann_whitney_u_distribution(n1: int, n2: int) -> List[int]:
    """Return exact counts dp[u] of combinations of size n1 from n1+n2 having U == u."""
    n = n1 + n2
    max_u = n1 * n2
    dp: List[List[int]] = [[0] * (max_u + 1) for _ in range(n1 + 1)]
    dp[0][0] = 1
    for m in range(n):
        k_max = min(n1 - 1, m)
        for k in range(k_max, -1, -1):
            ones_so_far = m - k
            if ones_so_far > n2:
                continue
            row_cur = dp[k]
            row_next = dp[k + 1]
            for u in range(max_u - ones_so_far + 1):
                cnt = row_cur[u]
                if cnt:
                    row_next[u + ones_so_far] += cnt
    return dp[n1]


def mann_whitney_u_pvalue(xs: Sequence[float], ys: Sequence[float]) -> Optional[float]:
    """Two-sided Mann-Whitney U p-value.

    Uses exact dynamic programming when there are no ties and n1 + n2 <= 20;
    otherwise uses normal approximation with tie and continuity correction.
    """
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

    if not tie_counts and n <= 20:
        dist = _exact_mann_whitney_u_distribution(n1, n2)
        u_int = int(round(u))
        cum_ways = sum(dist[: u_int + 1])
        total_ways = math.comb(n, n1)
        return min(1.0, (2.0 * cum_ways) / total_ways)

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


def hodges_lehmann_ci_pct(
    xs: Sequence[float],
    ys: Sequence[float],
    alpha: float = 0.05,
) -> Tuple[Optional[float], Optional[float]]:
    """Compute exact (or asymptotic) rank-order 95% CI for percentage shift."""
    n1, n2 = len(xs), len(ys)
    if n1 < 5 or n2 < 5:
        return None, None
    if any(b <= 0.0 for b in xs):
        return None, None

    diffs = sorted(((h - b) / b) * 100.0 for b in xs for h in ys)
    total_pairs = len(diffs)
    n = n1 + n2

    k_crit: Optional[int] = None
    if n <= 20:
        dist = _exact_mann_whitney_u_distribution(n1, n2)
        total_ways = math.comb(n, n1)
        cum = 0
        for u_val, ways in enumerate(dist):
            cum += ways
            if (2.0 * cum) / total_ways <= alpha:
                k_crit = u_val
            else:
                break
    else:
        # Normal approximation for two-sided alpha (z_0.975 ~ 1.959964)
        mean_u = total_pairs / 2.0
        sd_u = math.sqrt(n1 * n2 * (n + 1) / 12.0)
        z = 1.959963984540054
        k_crit = max(0, int(math.floor(mean_u - z * sd_u - 0.5)))

    if k_crit is None or k_crit < 0 or k_crit >= total_pairs // 2:
        return None, None

    return diffs[k_crit], diffs[total_pairs - 1 - k_crit]


def format_duration_ns(ns: float) -> str:
    if ns >= 1_000_000_000.0:
        return f"{ns / 1_000_000_000.0:.3f} s"
    if ns >= 1_000_000.0:
        return f"{ns / 1_000_000.0:.3f} ms"
    if ns >= 1_000.0:
        return f"{ns / 1_000.0:.2f} us"
    return f"{ns:.2f} ns"


def _escape_benchmark_regex(name: str) -> str:
    return re.sub(r"([\\.^$*+?{}[\]()|])", r"\\\1", name)


def compare_series(
    base_map: Dict[str, BenchSeries],
    head_map: Dict[str, BenchSeries],
    threshold_pct: float = 10.0,
    det_threshold_pct: float = 2.0,
    noise_cv_pct: float = 15.0,
    alpha: float = 0.05,
    rss_threshold_pct: float = 5.0,
    p99_threshold_pct: float = 25.0,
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
        ci_low, ci_high = hodges_lehmann_ci_pct(b.times_ns, h.times_ns, alpha=alpha)

        # Track A: Deterministic counters & zero-allocation contract
        det_notes: List[str] = []
        det_regressed = False
        zero_alloc = b.zero_alloc_expected or h.zero_alloc_expected

        for key in DETERMINISTIC_COUNTERS:
            thresh = rss_threshold_pct if key == "peak_rss_bytes" else det_threshold_pct
            if key in b.counters and key in h.counters:
                bm = statistics.median(b.counters[key])
                hm = statistics.median(h.counters[key])
                if key == "allocs_per_op" and zero_alloc and hm > 0.0:
                    det_regressed = True
                    det_notes.append(f"zero_alloc_expected violated: allocs_per_op={hm:.2f}")
                elif bm > 0.0:
                    d_pct = (hm - bm) / bm * 100.0
                    if d_pct > thresh:
                        det_regressed = True
                        det_notes.append(f"{key}: {bm:.1f} -> {hm:.1f} (+{d_pct:.1f}%)")
                elif hm > 0.0:
                    det_regressed = True
                    det_notes.append(f"{key}: 0 -> {hm:.1f}")
            elif (
                key == "allocs_per_op"
                and zero_alloc
                and key in h.counters
                and statistics.median(h.counters[key]) > 0.0
            ):
                hm = statistics.median(h.counters[key])
                det_regressed = True
                det_notes.append(f"zero_alloc_expected violated: allocs_per_op={hm:.2f}")

        # Track B: Wall-clock / CPU time median & P99
        is_noisy = max(cv_b, cv_h) > noise_cv_pct
        is_sig = (p_val is not None and p_val < alpha) or (
            p_val is None and abs(delta_pct) > threshold_pct * 1.5
        )
        strongly_sig = p_val is not None and p_val < 0.01

        p99_delta_pct: Optional[float] = None
        p99_hit = False
        if b.p99_ns and h.p99_ns:
            b_p99 = statistics.median(b.p99_ns)
            h_p99 = statistics.median(h.p99_ns)
            p99_delta_pct = ((h_p99 - b_p99) / b_p99 * 100.0) if b_p99 > 0.0 else 0.0
            p99_pval = mann_whitney_u_pvalue(b.p99_ns, h.p99_ns)
            p99_sig = (p99_pval is not None and p99_pval < alpha) or (
                p99_pval is None and p99_delta_pct > p99_threshold_pct * 1.5
            )
            p99_strong = p99_pval is not None and p99_pval < 0.01
            p99_hit = (
                p99_delta_pct > p99_threshold_pct
                and p99_sig
                and (not is_noisy or p99_strong)
            )

        median_hit = (
            delta_pct > threshold_pct
            and is_sig
            and (not is_noisy or strongly_sig)
        )
        wall_regressed = median_hit or p99_hit

        if det_regressed:
            status = "REGRESSION"
            reason = "deterministic counter regression: " + "; ".join(det_notes)
        elif wall_regressed:
            status = "REGRESSION"
            if median_hit and p99_hit and p99_delta_pct is not None:
                reason = f"+{delta_pct:.1f}% slower; P99 +{p99_delta_pct:.1f}%"
            elif p99_hit and p99_delta_pct is not None:
                reason = f"P99 +{p99_delta_pct:.1f}% slower"
            else:
                reason = f"+{delta_pct:.1f}% slower"
        elif is_noisy and not strongly_sig:
            status = "NOISY"
            reason = f"high variance (CV {cv_b:.1f}% / {cv_h:.1f}%)"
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
                det_regressed=det_regressed,
                wall_regressed=wall_regressed,
                p99_delta_pct=p99_delta_pct,
                ci_low_pct=ci_low,
                ci_high_pct=ci_high,
            )
        )

    order = {"REGRESSION": 0, "IMPROVEMENT": 1, "NOISY": 2, "NEUTRAL": 3}
    rows.sort(key=lambda r: (order.get(r.status, 9), -abs(r.delta_pct), r.name))
    return rows


def reconcile_with_prior_summary(
    prior_summary_path: Path,
    confirm_rows: Sequence[ComparisonRow],
) -> List[ComparisonRow]:
    """Reconcile initial A/B comparison rows with a targeted confirmation rerun."""
    raw = json.loads(prior_summary_path.read_text(encoding="utf-8"))
    prior_items = raw.get("benchmarks", [])
    confirm_by_name = {r.name: r for r in confirm_rows}

    reconciled: List[ComparisonRow] = []
    for item in prior_items:
        row = ComparisonRow(
            name=item["name"],
            base_median_ns=float(item["base_median_ns"]),
            head_median_ns=float(item["head_median_ns"]),
            delta_pct=float(item["delta_pct"]),
            p_value=item.get("p_value"),
            cv_base_pct=float(item["cv_base_pct"]),
            cv_head_pct=float(item["cv_head_pct"]),
            n_base=int(item["n_base"]),
            n_head=int(item["n_head"]),
            status=str(item["status"]),
            reason=str(item["reason"]),
            det_notes=list(item.get("det_notes", [])),
            det_regressed=bool(item.get("det_regressed", False)),
            wall_regressed=bool(item.get("wall_regressed", False)),
            p99_delta_pct=item.get("p99_delta_pct"),
            ci_low_pct=item.get("ci_low_pct"),
            ci_high_pct=item.get("ci_high_pct"),
        )
        cr = confirm_by_name.get(row.name)
        if row.wall_regressed:
            if cr is not None and cr.wall_regressed:
                row.reason = f"{row.reason} (confirmed on rerun)"
                row.status = "REGRESSION"
            else:
                row.wall_regressed = False
                if row.det_regressed:
                    row.status = "REGRESSION"
                else:
                    row.status = "NOISY"
                    row.reason = "unconfirmed on rerun"
        if cr is not None and cr.det_regressed and not row.det_regressed:
            row.det_regressed = True
            row.det_notes = cr.det_notes
            row.status = "REGRESSION"
            row.reason = cr.reason
        reconciled.append(row)

    order = {"REGRESSION": 0, "IMPROVEMENT": 1, "NOISY": 2, "NEUTRAL": 3}
    reconciled.sort(key=lambda r: (order.get(r.status, 9), -abs(r.delta_pct), r.name))
    return reconciled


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
    rss_threshold_pct: float = 5.0,
    gate_label: str = "soft gate",
) -> str:
    regressions = [r for r in rows if r.status == "REGRESSION"]
    det_regressions = [r for r in rows if r.det_regressed]
    wall_regressions = [r for r in rows if r.wall_regressed]
    improvements = [r for r in rows if r.status == "IMPROVEMENT"]
    noisy = [r for r in rows if r.status == "NOISY"]
    neutral = [r for r in rows if r.status == "NEUTRAL"]

    lines: List[str] = [
        STICKY_MARKER,
        f"## {title}",
        "",
        f"- **Runner**: `{runner}` | **Interleaved rounds**: `{repetitions}` | "
        f"**Thresholds**: wall-clock `>{threshold_pct:.0f}%` (`p < 0.05`), "
        f"deterministic `>{det_threshold_pct:.0f}%` (RSS `>{rss_threshold_pct:.0f}%`), "
        f"noise CV `>{noise_cv_pct:.0f}%`",
        f"- **Summary**: **{len(regressions)} regression(s)** "
        f"(Track A det: `{len(det_regressions)}`, Track B wall: `{len(wall_regressions)}`), "
        f"**{len(improvements)} improvement(s)**, "
        f"**{len(noisy)} noisy**, **{len(neutral)} neutral** (total `{len(rows)}` benchmarks)",
        "",
    ]

    min_samples = min((min(r.n_base, r.n_head) for r in rows), default=repetitions)
    if rows and min_samples < 5:
        lines.extend(
            [
                "> [!NOTE]",
                f"> Sample count (`n={min_samples}`) is below 5; Mann-Whitney U cannot reach "
                "`p < 0.05` on small samples. Use `repetitions >= 7` per `COM-PERF-008`.",
                "",
            ]
        )

    if regressions:
        lines.extend(
            [
                "> [!WARNING]",
                f"> Detected **{len(regressions)} performance regression(s)** "
                f"(Track A deterministic: `{len(det_regressions)}`, Track B wall-clock: `{len(wall_regressions)}`; {gate_label}).",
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
        has_ci = any(r.ci_low_pct is not None and r.ci_high_pct is not None for r in subset)
        if has_ci:
            tbl = [
                "| Benchmark | Base (median) | Head (median) | Delta | 95% CI | p-value | CV (B / H) | Status |",
                "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
            ]
        else:
            tbl = [
                "| Benchmark | Base (median) | Head (median) | Delta | p-value | CV (B / H) | Status |",
                "| :--- | ---: | ---: | ---: | ---: | ---: | :--- |",
            ]
        for r in subset:
            p_str = f"{r.p_value:.4f}" if r.p_value is not None else "n/a"
            sign = "+" if r.delta_pct > 0 else ""
            cv_str = f"{r.cv_base_pct:.1f}% / {r.cv_head_pct:.1f}%"
            note_parts = list(r.det_notes)
            if r.p99_delta_pct is not None:
                p99_sign = "+" if r.p99_delta_pct > 0 else ""
                note_parts.append(f"P99 {p99_sign}{r.p99_delta_pct:.1f}%")
            if r.reason.endswith("(confirmed on rerun)"):
                note_parts.append("confirmed")
            elif r.reason == "unconfirmed on rerun":
                note_parts.append("unconfirmed on rerun")
            note = f" ({'; '.join(note_parts)})" if note_parts else ""
            if has_ci:
                ci_str = (
                    f"[{r.ci_low_pct:+.1f}%, {r.ci_high_pct:+.1f}%]"
                    if r.ci_low_pct is not None and r.ci_high_pct is not None
                    else "n/a"
                )
                tbl.append(
                    f"| `{r.name}` | {format_duration_ns(r.base_median_ns)} | "
                    f"{format_duration_ns(r.head_median_ns)} | "
                    f"**{sign}{r.delta_pct:.1f}%** | {ci_str} | {p_str} | {cv_str} | "
                    f"{_status_badge(r.status)}{note} |"
                )
            else:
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
        f"(Mann-Whitney U test, {gate_label})._"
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
    parser.add_argument(
        "--validate-schema",
        nargs="*",
        help="Validate inputs against benchmark-result.schema.json (optionally pass file patterns).",
    )
    parser.add_argument("--metric", choices=("real_time", "cpu_time"), default="real_time")
    parser.add_argument("--threshold-pct", type=float, default=10.0)
    parser.add_argument("--det-threshold-pct", type=float, default=2.0)
    parser.add_argument("--rss-threshold-pct", type=float, default=5.0)
    parser.add_argument("--p99-threshold-pct", type=float, default=25.0)
    parser.add_argument("--noise-cv-pct", type=float, default=15.0)
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--runner", default="ubuntu-24.04")
    parser.add_argument("--title", default="Performance A/B Report")
    parser.add_argument("--gate-label", default="soft gate")
    parser.add_argument("--prior-summary", type=Path)
    parser.add_argument("--markdown-out", type=Path)
    parser.add_argument("--json-out", type=Path)
    parser.add_argument("--github-output", type=Path)
    parser.add_argument("--fail-on-regression", action="store_true")
    parser.add_argument("--fail-on-det-regression", action="store_true")
    parser.add_argument("--fail-on-wall-regression", action="store_true")
    args = parser.parse_args(argv)

    validate_schema = args.validate_schema is not None

    if args.validate_schema:
        paths = expand_inputs(args.validate_schema)
        if not paths:
            print("Error: no matching files found for --validate-schema", file=sys.stderr)
            return 1
        all_errors: List[str] = []
        for p in paths:
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
            except Exception as exc:
                all_errors.append(f"{p}: failed to parse JSON: {exc}")
                continue
            all_errors.extend(validate_benchmark_json(data, str(p)))
        if all_errors:
            for err in all_errors:
                print(f"Schema error: {err}", file=sys.stderr)
            return 1
        if not args.summarize and not (args.base and args.head) and not args.merge_json:
            return 0

    if args.merge_json:
        if len(args.merge_json) < 2:
            parser.error("--merge-json requires OUT and at least one IN file")
        return merge_json_files(Path(args.merge_json[0]), args.merge_json[1:])

    if args.summarize:
        paths = expand_inputs(args.summarize)
        try:
            series_map = load_series(
                paths, metric=args.metric, validate_schema=validate_schema
            )
        except ValueError as exc:
            print(f"Schema validation failed:\n{exc}", file=sys.stderr)
            return 1
        md = render_single_summary(series_map, args.title, args.runner, args.repetitions)
        if args.markdown_out:
            args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
            args.markdown_out.write_text(md, encoding="utf-8")
        else:
            sys.stdout.write(md)
        return 0

    if not args.base or not args.head:
        parser.error(
            "Either --merge-json, --summarize, --validate-schema <files>, or both --base and --head are required."
        )

    try:
        base_map = load_series(
            expand_inputs(args.base), metric=args.metric, validate_schema=validate_schema
        )
        head_map = load_series(
            expand_inputs(args.head), metric=args.metric, validate_schema=validate_schema
        )
    except ValueError as exc:
        print(f"Schema validation failed:\n{exc}", file=sys.stderr)
        return 1

    rows = compare_series(
        base_map,
        head_map,
        threshold_pct=args.threshold_pct,
        det_threshold_pct=args.det_threshold_pct,
        noise_cv_pct=args.noise_cv_pct,
        rss_threshold_pct=args.rss_threshold_pct,
        p99_threshold_pct=args.p99_threshold_pct,
    )

    if args.prior_summary:
        rows = reconcile_with_prior_summary(args.prior_summary, rows)

    md = render_markdown(
        rows=rows,
        title=args.title,
        threshold_pct=args.threshold_pct,
        det_threshold_pct=args.det_threshold_pct,
        noise_cv_pct=args.noise_cv_pct,
        repetitions=args.repetitions,
        runner=args.runner,
        rss_threshold_pct=args.rss_threshold_pct,
        gate_label=args.gate_label,
    )

    if args.markdown_out:
        args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_out.write_text(md, encoding="utf-8")
    else:
        sys.stdout.write(md)

    regressions = [r for r in rows if r.status == "REGRESSION"]
    det_regressions = [r for r in rows if r.det_regressed]
    wall_regressions = [r for r in rows if r.wall_regressed]
    improvements = [r for r in rows if r.status == "IMPROVEMENT"]
    noisy = [r for r in rows if r.status == "NOISY"]

    regressed_filter = (
        "^(" + "|".join(_escape_benchmark_regex(r.name) for r in wall_regressions) + ")$"
        if wall_regressions
        else ""
    )

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "summary": {
                "total": len(rows),
                "regressions": len(regressions),
                "det_regressions": len(det_regressions),
                "wall_regressions": len(wall_regressions),
                "improvements": len(improvements),
                "noisy": len(noisy),
            },
            "benchmarks": [r.__dict__ for r in rows],
        }
        args.json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as fh:
            fh.write(f"regression_count={len(regressions)}\n")
            fh.write(f"det_regression_count={len(det_regressions)}\n")
            fh.write(f"wall_regression_count={len(wall_regressions)}\n")
            fh.write(f"regressed_filter={regressed_filter}\n")
            fh.write(f"improvement_count={len(improvements)}\n")
            fh.write(f"noisy_count={len(noisy)}\n")
            fh.write(f"total_count={len(rows)}\n")
            fh.write(f"status={'warn' if regressions else 'ok'}\n")

    if args.fail_on_regression and regressions:
        return 1
    if args.fail_on_det_regression and det_regressions:
        return 1
    if args.fail_on_wall_regression and wall_regressions:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
