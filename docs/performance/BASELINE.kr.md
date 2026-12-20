---
doc_id: "COM-PERF-007"
doc_title: "Common System - 성능 베이스라인"
doc_version: "1.0.0"
doc_date: "2026-12-20"
doc_status: "Released"
project: "common_system"
category: "PERF"
---

# 성능 베이스라인

**언어:** [English](BASELINE.md) | **한국어**

CI 벤치마크 스냅샷 및 출처 기록을 통합한 `common_system`의 공식 성능 기준선입니다.

## 기록된 기준선 스냅샷

- **측정 일시:** `2026-09-12T10:00:09+00:00`
- **소스 리비전:** [`8558128033`](https://github.com/kcenon/common_system/commit/8558128033457ffb4635f564b0d495dddd6f8807)
- **Actions 실행:** [`34687250283`](https://github.com/kcenon/common_system/actions/runs/34687250283)
- **환경:** GitHub Actions Ubuntu 22.04.5 (`runnervm7g52i`, 논리 CPU 4개 @ 3245 MHz), GCC 11.4.0, Google Benchmark 1.6.1, Release (`-O3 -DNDEBUG -fno-lto`)
- **원본 결과:** [benchmark_results.json](../benchmarks/2026-09-12-8558128/benchmark_results.json)
- **출처 및 실행 명령:** [2026-09-12-8558128/README.md](../benchmarks/2026-09-12-8558128/README.md)

| 작업 부하 (`real_time` 중앙값, 3회 반복) | 중앙값 (ns) |
| --- | ---: |
| `BM_ResultOkCreation_median` | 1.558 |
| `BM_ResultErrorCreation_median` | 19.385 |
| `BM_EventBusPublishNoSubscribers_median` | 17.796 |
| `BM_EventBusPublishSingleSubscriber_median` | 56.777 |

측정 방법, 작업 부하 세부 정보 및 해석 한계는 [BENCHMARKS.kr.md](../BENCHMARKS.kr.md)를 참고하세요.
