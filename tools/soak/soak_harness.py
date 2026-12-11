#!/usr/bin/env python3
"""Ecosystem-standard soak test harness for kcenon C++20 repositories.

Monitors a target process (and optional external workload command) over a
configured duration, sampling resident memory (VmRSS/RssAnon), open file
descriptors, thread count, and TCP CLOSE_WAIT sockets.

Conservative judging policy:
  - Diagnostic runs (ran < configured full duration, e.g. 30-60 min CI runs):
      * Hard-fail on target crash/non-zero exit, workload failure, monotonic
        FD growth above limit, or CLOSE_WAIT socket leaks.
      * Warn (non-fatal) on RSS growth or RSS slope to avoid false positives
        from glibc malloc arena warm-up expansion.
  - Full runs (ran >= configured full duration, e.g. 24h local/Docker soak):
      * Hard-fail on all hard limits including RSS growth and RSS slope.

Exit codes:
  0 - Full run passed all limits
  1 - Hard limit violation or process failure
  3 - Diagnostic run passed all hard limits (with zero or more RSS warnings)
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import shlex
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any


DEFAULT_CONFIG: dict[str, Any] = {
    "schema_version": 1,
    "duration_seconds": 86400,
    "warmup_seconds": 600,
    "sample_seconds": 10,
    "shutdown_timeout_seconds": 30,
    "limits": {
        "rss_growth_mb_after_warmup": 64.0,
        "rss_slope_mb_per_hour": 1.0,
        "fd_growth_after_warmup": 16,
        "fd_slope_per_hour": 0.2,
        "close_wait_growth": 0,
    },
}


@dataclass
class Sample:
    at: float
    rss_mb: float
    rss_anon_mb: float
    fds: int
    threads: int
    close_wait: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "at": round(self.at, 2),
            "rss_mb": round(self.rss_mb, 3),
            "rss_anon_mb": round(self.rss_anon_mb, 3),
            "fds": self.fds,
            "threads": self.threads,
            "close_wait": self.close_wait,
        }


def linear_slope_per_hour(xs_seconds: list[float], ys: list[float]) -> float | None:
    """Compute ordinary least-squares slope in units per hour."""
    n = len(xs_seconds)
    if n < 2:
        return None
    x_mean = sum(xs_seconds) / n
    y_mean = sum(ys) / n
    denom = sum((x - x_mean) ** 2 for x in xs_seconds)
    if denom <= 0.0:
        return 0.0
    numer = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs_seconds, ys))
    slope_per_sec = numer / denom
    return slope_per_sec * 3600.0


def _count_linux_close_wait(pid: int) -> int:
    """Count TCP sockets in CLOSE_WAIT (state 08) for a process on Linux."""
    fd_dir = Path(f"/proc/{pid}/fd")
    socket_inodes: set[str] = set()
    try:
        for entry in fd_dir.iterdir():
            try:
                target = os.readlink(entry)
                if target.startswith("socket:[") and target.endswith("]"):
                    socket_inodes.add(target[8:-1])
            except OSError:
                continue
    except OSError:
        return 0

    if not socket_inodes:
        return 0

    close_wait = 0
    for proto in ("tcp", "tcp6"):
        path = Path(f"/proc/{pid}/net/{proto}")
        if not path.exists():
            continue
        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()[1:]
        except OSError:
            continue
        for line in lines:
            parts = line.split()
            if len(parts) < 10:
                continue
            state = parts[3]
            inode = parts[9]
            if state == "08" and inode in socket_inodes:
                close_wait += 1
    return close_wait


def sample_process(pid: int, elapsed: float) -> Sample | None:
    """Collect a resource snapshot for pid (Linux /proc primary, macOS fallback)."""
    if platform.system() == "Linux":
        status_path = Path(f"/proc/{pid}/status")
        fd_dir = Path(f"/proc/{pid}/fd")
        try:
            status_text = status_path.read_text(encoding="utf-8", errors="ignore")
            fds = len(os.listdir(fd_dir))
        except OSError:
            return None

        rss_kb = 0
        rss_anon_kb = 0
        threads = 0
        for line in status_text.splitlines():
            if line.startswith("VmRSS:"):
                rss_kb = int(line.split()[1])
            elif line.startswith("RssAnon:"):
                rss_anon_kb = int(line.split()[1])
            elif line.startswith("Threads:"):
                threads = int(line.split()[1])

        close_wait = _count_linux_close_wait(pid)
        return Sample(
            at=elapsed,
            rss_mb=rss_kb / 1024.0,
            rss_anon_mb=rss_anon_kb / 1024.0,
            fds=fds,
            threads=threads,
            close_wait=close_wait,
        )

    # macOS / POSIX fallback using ps and lsof
    ps = subprocess.run(
        ["ps", "-p", str(pid), "-o", "rss="],
        capture_output=True,
        text=True,
        check=False,
    )
    if ps.returncode != 0 or not ps.stdout.strip():
        return None
    try:
        rss_kb = int(ps.stdout.strip())
    except ValueError:
        return None

    fds = 0
    close_wait = 0
    lsof = subprocess.run(
        ["lsof", "-n", "-P", "-p", str(pid)],
        capture_output=True,
        text=True,
        check=False,
    )
    if lsof.returncode == 0:
        lines = lsof.stdout.splitlines()[1:]
        fds = len(lines)
        close_wait = sum(1 for ln in lines if "CLOSE_WAIT" in ln)

    return Sample(
        at=elapsed,
        rss_mb=rss_kb / 1024.0,
        rss_anon_mb=rss_kb / 1024.0,
        fds=fds,
        threads=1,
        close_wait=close_wait,
    )


def merge_config(config_path: str | None) -> dict[str, Any]:
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    if config_path:
        user_cfg = json.loads(Path(config_path).read_text(encoding="utf-8"))
        for key, value in user_cfg.items():
            if key == "limits" and isinstance(value, dict):
                cfg["limits"].update(value)
            else:
                cfg[key] = value
    return cfg


def judge_samples(
    samples: list[Sample],
    config: dict[str, Any],
    ran_seconds: float,
    warmup_seconds: float,
    target_exit: int | None,
    target_exited_early: bool,
    workload_exit: int | None,
) -> dict[str, Any]:
    limits = config["limits"]
    configured_duration = float(config["duration_seconds"])
    full_run = ran_seconds >= configured_duration

    after = [s for s in samples if s.at >= warmup_seconds]
    if not after and samples:
        after = [samples[-1]]

    violations: list[str] = []
    warnings: list[str] = []
    measured: dict[str, Any] = {}

    if target_exited_early:
        violations.append(f"target exited early with code {target_exit}")
    elif target_exit not in (0, None):
        violations.append(f"target exited with non-zero code {target_exit} on shutdown")

    if workload_exit not in (0, None):
        violations.append(f"workload exited with non-zero code {workload_exit}")

    if after:
        base = after[0]
        rss_growth = max(s.rss_mb for s in after) - base.rss_mb
        fd_growth = max(s.fds for s in after) - base.fds
        cw_growth = max(s.close_wait for s in after) - base.close_wait
        rss_slope = linear_slope_per_hour([s.at for s in after], [s.rss_mb for s in after])
        fd_slope = linear_slope_per_hour([s.at for s in after], [float(s.fds) for s in after])

        measured = {
            "rss_baseline_mb": round(base.rss_mb, 3),
            "rss_peak_mb": round(max(s.rss_mb for s in after), 3),
            "rss_growth_mb_after_warmup": round(rss_growth, 3),
            "rss_slope_mb_per_hour": round(rss_slope, 4) if rss_slope is not None else None,
            "fd_baseline": base.fds,
            "fd_peak": max(s.fds for s in after),
            "fd_growth_after_warmup": fd_growth,
            "fd_slope_per_hour": round(fd_slope, 4) if fd_slope is not None else None,
            "close_wait_growth": cw_growth,
        }

        if fd_growth > limits["fd_growth_after_warmup"]:
            violations.append(
                f"fd_growth_after_warmup {fd_growth} > {limits['fd_growth_after_warmup']}"
            )
        if cw_growth > limits["close_wait_growth"]:
            violations.append(
                f"close_wait_growth {cw_growth} > {limits['close_wait_growth']}"
            )
        if fd_slope is not None and fd_slope > limits["fd_slope_per_hour"] and fd_growth > 0:
            if full_run:
                violations.append(
                    f"fd_slope_per_hour {fd_slope:.4f} > {limits['fd_slope_per_hour']}"
                )
            else:
                warnings.append(
                    f"fd_slope_per_hour {fd_slope:.4f} > {limits['fd_slope_per_hour']}"
                )

        # RSS limits: hard-fail on full run, warning-only on short diagnostic run
        if rss_growth > limits["rss_growth_mb_after_warmup"]:
            msg = (
                f"rss_growth_mb_after_warmup {rss_growth:.2f} > "
                f"{limits['rss_growth_mb_after_warmup']}"
            )
            if full_run:
                violations.append(msg)
            else:
                warnings.append(msg)

        if rss_slope is not None and rss_slope > limits["rss_slope_mb_per_hour"]:
            msg = (
                f"rss_slope_mb_per_hour {rss_slope:.4f} > "
                f"{limits['rss_slope_mb_per_hour']}"
            )
            if full_run:
                violations.append(msg)
            else:
                warnings.append(msg)
    else:
        violations.append("no resource samples collected")

    if violations:
        status = "failed"
    elif full_run:
        status = "passed"
    else:
        status = "diagnostic"

    return {
        "schema_version": 1,
        "status": status,
        "mode": "full" if full_run else "diagnostic",
        "configured_seconds": configured_duration,
        "ran_seconds": round(ran_seconds, 2),
        "warmup_seconds": warmup_seconds,
        "samples": len(samples),
        "target_exit": target_exit,
        "workload_exit": workload_exit,
        "limits": limits,
        "measured": measured,
        "violations": violations,
        "warnings": warnings,
    }


def terminate_process_group(proc: subprocess.Popen[Any], timeout_s: float) -> int:
    if proc.poll() is not None:
        return proc.returncode
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except OSError:
        proc.terminate()
    try:
        return proc.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            proc.kill()
        return proc.wait(timeout=5)


def run_soak(args: argparse.Namespace) -> int:
    config = merge_config(args.config)
    duration = float(args.duration if args.duration is not None else config["duration_seconds"])
    warmup = float(args.warmup if args.warmup is not None else config["warmup_seconds"])
    sample_interval = float(
        args.sample_interval if args.sample_interval is not None else config["sample_seconds"]
    )
    shutdown_timeout = float(config.get("shutdown_timeout_seconds", 30))

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)

    target_argv = shlex.split(args.target_cmd)
    workload_argv = shlex.split(args.workload_cmd) if args.workload_cmd else None

    samples: list[Sample] = []
    target_exit: int | None = None
    target_exited_early = False
    workload_exit: int | None = None

    target_log = (output / "target.log").open("wb")
    workload_log = (output / "workload.log").open("wb") if workload_argv else None

    started = time.monotonic()
    target: subprocess.Popen[Any] | None = None
    workload: subprocess.Popen[Any] | None = None

    try:
        target = subprocess.Popen(
            target_argv,
            stdout=target_log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        if args.startup_delay > 0:
            time.sleep(args.startup_delay)

        if workload_argv is not None:
            workload = subprocess.Popen(
                workload_argv,
                stdout=workload_log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )

        started = time.monotonic()
        next_sample = 0.0
        while True:
            elapsed = time.monotonic() - started
            if elapsed >= duration:
                break

            if target.poll() is not None:
                target_exit = target.returncode
                if not args.allow_early_exit:
                    target_exited_early = True
                break

            if workload is not None and workload.poll() is not None:
                workload_exit = workload.returncode
                if workload_exit != 0:
                    break

            if elapsed >= next_sample:
                snap = sample_process(target.pid, elapsed)
                if snap is not None:
                    samples.append(snap)
                next_sample += sample_interval

            sleep_for = min(0.25, max(0.05, next_sample - (time.monotonic() - started)))
            time.sleep(sleep_for)

        # Final sample before shutdown
        if target.poll() is None:
            snap = sample_process(target.pid, time.monotonic() - started)
            if snap is not None:
                samples.append(snap)
    finally:
        if workload is not None:
            workload_exit = terminate_process_group(workload, shutdown_timeout)
        if target is not None:
            if target.poll() is None:
                target_exit = terminate_process_group(target, shutdown_timeout)
            else:
                target_exit = target.returncode
        target_log.close()
        if workload_log is not None:
            workload_log.close()

    ran_seconds = time.monotonic() - started
    summary = judge_samples(
        samples=samples,
        config=config,
        ran_seconds=ran_seconds,
        warmup_seconds=warmup,
        target_exit=target_exit,
        target_exited_early=target_exited_early,
        workload_exit=workload_exit,
    )

    (output / "soak-summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    if samples:
        rows = [s.as_dict() for s in samples]
        with (output / "samples.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    print(json.dumps(summary, indent=2))

    if summary["status"] == "passed":
        return 0
    if summary["status"] == "diagnostic":
        return 3
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-cmd", required=True, help="Command line for target process")
    parser.add_argument("--workload-cmd", default=None, help="Optional load generator command")
    parser.add_argument("--config", default=None, help="Path to soak-config.json")
    parser.add_argument("--output", required=True, help="Directory for summary and CSV logs")
    parser.add_argument("--duration", type=float, default=None, help="Override run duration (s)")
    parser.add_argument("--warmup", type=float, default=None, help="Override warmup duration (s)")
    parser.add_argument("--sample-interval", type=float, default=None, help="Sample period (s)")
    parser.add_argument("--startup-delay", type=float, default=0.5, help="Delay before workload")
    parser.add_argument(
        "--allow-early-exit",
        action="store_true",
        help="Allow target to exit cleanly before duration ends (e.g. finite churn binary)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return run_soak(args)


if __name__ == "__main__":
    raise SystemExit(main())
