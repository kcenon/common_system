---
doc_id: "COM-PERF-006"
doc_title: "Common System - Performance Baseline"
doc_version: "1.0.0"
doc_date: "2026-12-20"
doc_status: "Released"
project: "common_system"
category: "PERF"
---

# Performance Baseline

**Language:** **English** | [한국어](BASELINE.kr.md)

Canonical recorded performance baseline for `common_system`, consolidated from the
CI benchmark snapshot and provenance record.

## Recorded Snapshot

- **Measurement date:** `2026-09-12T10:00:09+00:00`
- **Source revision:** [`8558128033`](https://github.com/kcenon/common_system/commit/8558128033457ffb4635f564b0d495dddd6f8807)
- **Actions run:** [`34687250283`](https://github.com/kcenon/common_system/actions/runs/34687250283)
- **Environment:** GitHub Actions Ubuntu 22.04.5 (`runnervm7g52i`, 4 logical CPUs @ 3245 MHz), GCC 11.4.0, Google Benchmark 1.6.1, Release (`-O3 -DNDEBUG -fno-lto`)
- **Raw artifact:** [benchmark_results.json](../benchmarks/2026-09-12-8558128/benchmark_results.json)
- **Provenance & commands:** [2026-09-12-8558128/README.md](../benchmarks/2026-09-12-8558128/README.md)

| Workload (`real_time` median, 3 repetitions) | Median (ns) |
| --- | ---: |
| `BM_ResultOkCreation_median` | 1.558 |
| `BM_ResultErrorCreation_median` | 19.385 |
| `BM_EventBusPublishNoSubscribers_median` | 17.796 |
| `BM_EventBusPublishSingleSubscriber_median` | 56.777 |

See [BENCHMARKS.md](../BENCHMARKS.md) for methodology, workload details, and interpretation limits.
