---
doc_id: "COM-PERF-010"
doc_title: "Performance Baseline Document Template"
doc_version: "1.0.0"
doc_date: "2026-12-22"
doc_status: "Released"
project: "common_system"
category: "PERF"
---

# `<system_name>` Performance Baseline

> **Standard:** Follows [kcenon Ecosystem Performance Testing Standard](../kcenon-performance-standard.md) (`COM-PERF-008`).

**Language:** **English** | [한국어](BASELINE.kr.md)

## Recorded Baseline (`ubuntu-24.04`, GCC 13)

Canonical raw JSON artifact: `docs/performance/baseline.ubuntu-24.04.json` (validated against [benchmark-result.schema.json](../../schemas/benchmark-result.schema.json)).

Do not edit the table inside the markers manually. Regenerate and verify it with [sync_baseline_doc.py](../../ci/perf/sync_baseline_doc.py):

```bash
python3 ci/perf/sync_baseline_doc.py \
  --json docs/performance/baseline.ubuntu-24.04.json \
  --en docs/performance/BASELINE.md \
  --kr docs/performance/BASELINE.kr.md \
  --update
```

<!-- PERF-BASELINE-START -->

- **Measurement date**: `YYYY-MM-DDTHH:MM:SS+00:00`
- **Source revision**: `<git_sha>`
- **Runner**: `ubuntu-24.04`
- **Compiler**: `g++ 13.x`
- **Build flags**: `-O3 -DNDEBUG -fno-lto`
- **Logical CPUs**: `4`
- **Testing layer**: `L1`

| Benchmark | Median | CPU Time | Allocs/op | Bytes/op | Throughput |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `BM_Example` | 0.00 ns | 0.00 ns | 0.00 | 0.0 | - |

<!-- PERF-BASELINE-END -->

## Verification & Drift Check

```bash
python3 ci/perf/sync_baseline_doc.py \
  --json docs/performance/baseline.ubuntu-24.04.json \
  --en docs/performance/BASELINE.md \
  --kr docs/performance/BASELINE.kr.md \
  --check
```
