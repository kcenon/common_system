---
doc_id: "COM-PERF-009"
doc_title: "kcenon 에코시스템 성능 테스트 표준"
doc_version: "1.0.0"
doc_date: "2026-12-22"
doc_status: "Released"
project: "common_system"
category: "PERF"
---

# kcenon 에코시스템 성능 테스트 표준

> **SSOT**: [kcenon-performance-standard.md](./kcenon-performance-standard.md)가 공식 영문 SSOT이며, 이 문서는 한국어 공식 표준 문서입니다.

**언어:** [English](kcenon-performance-standard.md) | **한국어**

| 항목 | 값 |
| :--- | :--- |
| **버전** | `1.0.0` |
| **상태** | Released |
| **우선 적용 범위** | Core 8 C++20 시스템 (`common_system` ~ `pacs_system`) |
| **확장 적용 범위** | Outer 4 시스템 (`messaging_system`, `file_trans_system`, `pacs_bridge`, `dicom_viewer`) |
| **관리 주체** | `common_system` (Tier 0) |

---

## 1. 목적, 적용 범위 및 거버넌스

본 문서는 kcenon 에코시스템 전반의 성능 테스트 계층 구조, 기준 빌드·실행 환경, JSON 출력 스키마, 통계 검정 방법론, 이원화 회귀 게이트 정책, 기준선 문서 관리 규칙을 정의하는 공식 표준입니다. 구조 규격인 [kcenon System Layout Standard](kcenon-system-layout.md)를 보완하며 [ECOSYSTEM_OVERVIEW.md](ECOSYSTEM_OVERVIEW.md)에 등재된 전체 저장소에 적용됩니다.

- **Phase 0–3 우선 대상 (Core 8):** `common_system`, `thread_system`, `container_system`, `logger_system`, `monitoring_system`, `database_system`, `network_system`, `pacs_system`.
- **Phase 4 확장 대상 (Outer 4):** `messaging_system`, `file_trans_system`, `pacs_bridge`, `dicom_viewer`.
- **버전 정책 (SemVer):**
  - `MAJOR`: 스키마, 게이트 판정 의미, 필수 카운터의 호환성 깨짐 변경.
  - `MINOR`: 하위 호환 계층, 선택 필드, 비차단 준수 검사 규칙 추가.
  - `PATCH`: 문구 보완, 오탈자 수정, 예외 테이블 갱신.

---

## 2. 5계층 성능 테스트 분류 체계 (L0–L4)

마이크로벤치마크, 디스크·네트워크 I/O, 장시간 소크 테스트에 단일 임계치를 적용하면 I/O 구간에서는 거짓 양성이 발생하고 핫패스 힙 할당 누락을 놓치게 됩니다. 따라서 모든 시스템은 성능 검증을 아래 5개 계층으로 분리해 운영해야 합니다.

| 계층 | 명칭 | 측정 대상 | 필수 지표 | 실행 주기 |
| :---: | :--- | :--- | :--- | :--- |
| **L0** | **결정적 리소스 프로파일** | 핫패스 힙 할당 횟수·바이트, 최대 RSS | `allocs_per_op`, `bytes_per_op`, `peak_rss_bytes`, `zero_alloc_expected` | 매 PR (필수) |
| **L1** | **컴포넌트 마이크로** | 단일 클래스·알고리즘 핫패스 (CPU-bound) | `real_time` / `cpu_time` 중앙값, `items_per_second`, `bytes_per_second` | 매 PR (필수) |
| **L2** | **서브시스템·동시성·I/O** | 스레드풀 경합, SQLite WAL, 루프백 전송, 비동기 로거 | 중앙값 + `p95_ns` / `p99_ns`, 스케일링 효율, `peak_rss_bytes` | 매 PR (경량) + 야간 (전체) |
| **L3a** | **인터페이스 경계 E2E (Mock)** | `common_system` 가상 경계 및 EventBus 오버헤드 ([ECOSYSTEM_BENCHMARKS.md](ECOSYSTEM_BENCHMARKS.md)) | Tier 0–5 인터페이스 경유 엔드투엔드 나노초 비용 | `common_system` PR / 수동 실행 |
| **L3b** | **실구현 크로스시스템 E2E** | Core 8 실구현 통합 파이프라인 ([E2E_BENCHMARKS.md](performance/E2E_BENCHMARKS.md)) | 종단 간 처리량, 지연, 시스템 추가당 오버헤드(%) | 주간 + 릴리스 전 |
| **L4** | **Soak · Stress** | 장시간 지속 부하, 연결 폭주, 리소스 누수 탐지 | RSS 기울기/증가량, FD 기울기/증가량, `CLOSE_WAIT` 증가, 에러율 | 주간 + 릴리스 전 |

### L4 Soak 한계 기준

L4 소크 테스트는 [reusable-soak.yml](../.github/workflows/reusable-soak.yml) 및 [soak_harness.py](../tools/soak/soak_harness.py)를 통해 아래 표준 한계를 검증해야 합니다.

| 한계 키 | 허용 기준 | 설명 |
| :--- | ---: | :--- |
| `rss_growth_mb_after_warmup` | `<= 64.0 MB` | 워밍업 이후 순 RSS 증가 상한 |
| `rss_slope_mb_per_hour` | `<= 1.0 MB/hr` | 최소자승법 기반 시간당 RSS 기울기 |
| `fd_growth_after_warmup` | `<= 16` | 워밍업 이후 열린 파일 디스크립터 증가 상한 |
| `fd_slope_per_hour` | `<= 0.2 FD/hr` | 시간당 파일 디스크립터 증가율 |
| `close_wait_growth` | `0` | 순 신규 `CLOSE_WAIT` 소켓 수 (엄격한 0) |

---

## 3. 기준 실행 환경, 레이아웃 및 빌드 규격

### 3.1 CI 기준 프로파일 (Core 8)

모든 공식 기준선 스냅샷과 Core 8 PR A/B 비교는 아래 단일 Linux 프로파일을 기준으로 통일합니다.

| 항목 | 표준 규격 | 비고 |
| :--- | :--- | :--- |
| **CI 러너** | `ubuntu-24.04` (x86_64) | 단일 공식 기준선 (macOS ARM64는 보조 프로파일) |
| **컴파일러** | **GCC 13** (`ubuntu-24.04` 기본 `g++`) | Core 8 단일 기준 컴파일러 (`CMAKE_CXX_COMPILER=g++`) |
| **빌드 타입 및 플래그** | `Release`, `-O3 -DNDEBUG -fno-lto` | MSVC 보조 환경: `/O2 /DNDEBUG` |
| **동시성 스레드 상한** | `min(requested, hardware_concurrency())` | CI 다중 스레드 벤치마크는 vCPU 과구독 노이즈 방지를 위해 상한 강제 |

### 3.2 디렉터리 구조 및 CMake 옵션

- **L0/L1 마이크로벤치마크:** `<repo>/benchmarks/`
- **L2 서브시스템·스트레스 성능 테스트:** `<repo>/integration_tests/performance/`
- **CMake 토글:** `<PREFIX>_BUILD_BENCHMARKS` (`COMMON_`, `THREAD_`, `CONTAINER_`, `LOGGER_`, `MONITORING_`, `DATABASE_`, `NETWORK_`, `PACS_`). 기존 `BUILD_BENCHMARKS`는 1개 마이너 릴리스 동안 deprecation alias로 유지합니다.
- **직접 컴파일 금지:** 워크플로 내 임시 `g++` 직접 호출을 금지하고, 반드시 CMake 프리셋 및 타깃으로 빌드해야 합니다.

---

## 4. 벤치마크 프레임워크, JSON 스키마 v1 및 L0 계측

### 4.1 프레임워크 및 출력 계약

- **기본 프레임워크:** Google Benchmark (`benchmark::benchmark`).
- **필수 JSON Schema v1:** 모든 CI 벤치마크 바이너리는 [benchmark-result.schema.json](../schemas/benchmark-result.schema.json) 규격의 JSON을 직접 출력해야 합니다. 워크플로에서 `stdout`을 정규식으로 파싱하는 방식은 금지합니다.
- **필수 항목 필드:** `name` (비어 있지 않은 문자열), `real_time` (유한 비음수), `time_unit` (`{ns, us, ms, s}`).
- **`context` 출처 메타데이터:** `date`, `git_sha`, `runner`, `compiler`, `compiler_version`, `build_flags`, `num_cpus`, `layer`, `system`.
- **선택 꼬리 지연 및 처리량 필드:** `cpu_time`, `p50_ns`, `p95_ns`, `p99_ns`, `items_per_second`, `bytes_per_second`.
- **결정적 카운터 필드:** `allocs_per_op`, `bytes_per_op`, `cpu_instructions`, `syscalls_per_op`, `peak_rss_bytes`, `zero_alloc_expected`.

### 4.2 벤치마크 전용 할당 계측기 (L0)

프로덕션 라이브러리 바이너리에는 전역 할당자 후킹을 포함해서는 안 됩니다. L0 결정적 계측을 위해 `common_system`은 `benchmarks/common/` 경로에만 [alloc_counter.h](../benchmarks/common/alloc_counter.h)와 [alloc_hooks.cpp](../benchmarks/common/alloc_hooks.cpp)를 제공합니다.

- 벤치마크 실행 파일 타깃에만 `alloc_hooks.cpp`를 링크합니다.
- 핫패스 벤치마크는 `for (auto _ : state)` 직전에 `kcenon::bench::scoped_alloc_counter alloc_guard(state, zero_alloc_expected);`를 선언합니다.
- `scoped_alloc_counter` 소멸자는 `state.counters`를 기록하기 **전에** 먼저 스레드 로컬 추적을 중단하여 Google Benchmark 내부 맵 할당이 측정치에 섞이지 않도록 보장합니다([result_benchmark.cpp](../benchmarks/result_benchmark.cpp) 참고).

---

## 5. 통계 검정 방법론 (`compare_benchmarks.py`)

공유 클라우드 러너의 호스트 CPU 편차와 이웃 VM 간섭을 배제하기 위해 모든 PR 비교는 [reusable-perf-regression.yml](../.github/workflows/reusable-perf-regression.yml)과 [compare_benchmarks.py](../ci/perf/compare_benchmarks.py)를 통해 동일 러너 교차(Interleaved) A/B 실행으로 수행합니다.

1. **워밍업 폐기:** `base`와 `head`를 각 1회 사전 실행하고 결과는 폐기합니다.
2. **교차 라운드 실행:** 홀수 라운드는 `base -> head`, 짝수 라운드는 `head -> base` 순으로 교차 실행합니다.
3. **반복 횟수 기준 (`repetitions >= 7` 권장, 최소 `5`, `5 미만` 금지):**
   - `n = 3`에서는 양측 Mann-Whitney U 최소 p-value가 `2 / C(6,3) = 0.10`(정규근사 약 `0.08`)이므로 `p < 0.05` 판정이 구조적으로 불가능합니다.
   - `n = 5`에서는 정확 양측 최소 p-value가 `2 / C(10,5) = 0.00794`입니다.
   - `n = 7`(Core 8 표준)에서는 최소 p-value가 `2 / C(14,7) = 0.000583`이며 Hodges-Lehmann 95% 신뢰구간 산출이 가능합니다.
4. **정확(Exact) Mann-Whitney U 검정:** 동률이 없고 `n1 + n2 <= 20`인 경우 동적 계획법으로 정확한 양측 p-value를 계산하며, 그 외에는 동률 보정 및 연속성 보정 정규근사를 적용합니다.
5. **노이즈 판정:** `max(CV_base, CV_head) > 15%`인 경우 `p < 0.01`의 강유의가 아니면 `NOISY`로 분류합니다.
6. **확인 재실행(Confirmation Rerun):** `confirmation-rerun: true` 활성화 시 Track B 회귀(`wall_regressed`)가 탐지된 벤치마크만 `PERF_FILTER`로 추려 2차 교차 A/B 재실행을 즉시 수행합니다. 양쪽 모두에서 재현된 항목만 `REGRESSION`을 유지하고 미재현 항목은 `NOISY`로 강등합니다. Track A 결정적 회귀는 강등 대상에서 제외됩니다.

---

## 6. 이원화 CI 게이트 정책 및 승격 기준

VM 지터가 메모리·할당 불변식을 약화시키지 않도록 결정적 지표와 시간 지표를 분리하여 게이트를 운영합니다.

| 트랙 | 대상 지표 | 회귀 임계치 | 초기 게이트 | Hard Gate 승격 및 적용 조건 |
| :--- | :--- | :--- | :---: | :--- |
| **Track A (결정적)** | `allocs_per_op`, `bytes_per_op`, `cpu_instructions`, `syscalls_per_op`, `peak_rss_bytes` | `zero_alloc_expected`: `allocs_per_op > 0` 즉시 실패<br>일반 카운터: `> +2%`<br>`peak_rss_bytes`: `> +5%` | **즉시 Hard Gate** (`det-fail-on-regression: true`) | 러너 노이즈 무관; L0 계측 적용 즉시 강제 |
| **Track B1 (L1 시간)** | L1 `real_time` / `cpu_time` 중앙값 | `> +10%` AND `p < 0.05` AND `CV <= 15%` AND 확인 재실행 통과 | Soft Gate (`wall-fail-on-regression: false`) | 최근 **20회 연속 `main` 실행**에서 `NOISY < 5%` 및 **거짓 양성 0건** 달성 시 Hard Gate 승격 |
| **Track B2 (L2 시간)** | L2 중앙값 및 `p99_ns` | 중앙값 `> +15%` 또는 `p99_ns > +25%` AND `p < 0.05` | **Soft Gate** + 추세 추적 | 변동성이 큰 I/O·동시성 스위트는 경고 및 리뷰 근거 제공 |
| **Track C (L3b / L4)** | 크로스시스템 E2E 및 Soak | 시나리오별 SLO / `> +15%` (L3b); 2장 Soak 한계 (L4) | **주간 + 릴리스 전 게이트** | `vcpkg-registry` 태그 릴리스 발행 전 필수 점검 |

### 의도적 회귀 예외 처리

보안 강화·정확성 개선·기능 추가를 위해 의도적으로 비용 증가를 감수해야 하는 경우(`ecosystem-cross-build.yml`의 `skip-cross-build`와 동일 패턴), PR에 **`perf-regression-accepted`** 라벨을 부여하고 PR 본문에 사유와 실측 영향을 반드시 명시하면 Hard Gate를 우회할 수 있습니다.

---

## 7. 기준선 문서 거버넌스, 워크플로 정리 및 적합성 린터

- **단일 원시 기준선 파일:** 각 저장소는 `docs/performance/baseline.ubuntu-24.04.json` 1개만 공식 기준선으로 보관합니다. `benchmarks/baselines/` 아래 날짜별 JSON 누적 방식은 폐기합니다.
- **영/한 기준선 문서 자동 동기화:** `docs/performance/BASELINE.md`와 `docs/performance/BASELINE.kr.md`의 표와 메타데이터는 `<!-- PERF-BASELINE-START -->` / `<!-- PERF-BASELINE-END -->` 마커([BASELINE_TEMPLATE.md](performance/BASELINE_TEMPLATE.md) 참고)로 감싸며 [sync_baseline_doc.py](../ci/perf/sync_baseline_doc.py) `--check`로 일치 여부를 검증합니다.
- **워크플로 단일화:** 저장소별 성능 워크플로는 아래 최대 2개로 통합합니다.
  1. `performance-regression.yml` (`common_system`은 `benchmark.yml`): `reusable-perf-regression.yml` 기반 PR 교차 A/B 및 `main` 스냅샷.
  2. `performance-nightly.yml` (선택 사항, L2/L4 전체 스위트용).
  개별 저장소에 복제된 구 `compare_benchmarks.py` 및 단일 실행형 구 `benchmarks.yml`은 제거합니다.
- **자동 적합성 검사:** [conformance_lint.py](../scripts/conformance_lint.py)의 `perf` 검사가 다음 5가지를 자동 검증합니다.
  1. `benchmarks/`, `tests/benchmarks/`, `tests/bench/` 중 하나 존재 여부.
  2. CMake 옵션 `<PREFIX>_BUILD_BENCHMARKS` 또는 `BUILD_BENCHMARKS` 정의 여부.
  3. `reusable-perf-regression.yml`을 호출하고 `repetitions >= 5`이며, `src/`에 소스가 있고 `pull_request.paths` 필터가 있을 때 `src/**` 포함 여부.
  4. `docs/BENCHMARKS.md`, `docs/performance/BASELINE.md`, `docs/performance/BASELINE.kr.md` 존재 여부.
  5. `docs/performance/baseline.ubuntu-24.04.json` 존재 시 스키마 유효성.

---

## 8. 문서화된 예외 목록

Core 8 시스템의 기존 구조적 편차는 예정된 마이그레이션 시점까지 아래 표를 통해 공식 예외로 인정합니다.

| 시스템 | 예외 사항 | 사유 | 정리 일정 |
| :--- | :--- | :--- | :--- |
| `thread_system` | 벤치마크가 `benchmarks/` 대신 `tests/benchmarks/`에 위치 | 레이아웃 표준화 이전 레거시 구조 | 차기 레이아웃 정합 단계 |
| `network_system` | Google Benchmark 대신 무의존 C++20 `chrono` 하네스(`tests/bench/`) 사용 | 최소 의존 Zero-Asio 설계(이미 호환 JSON 출력) | Phase 1: `NETWORK_BUILD_BENCHMARKS` CMake 타깃 편입 |
| `pacs_system` | Catch2 `BENCHMARK` 스위트(`simd_performance`, `thread_performance`) 사용 | [kcenon System Layout Standard](kcenon-system-layout.md)에 등록된 Catch2 예외 | Phase 1: JSON Schema v1 직접 출력 및 stdout 정규식 제거 |

신규 예외 추가는 `common_system/docs/kcenon-performance-standard.md` 및 `kcenon-performance-standard.kr.md`를 갱신하는 PR로 등록해야 합니다.

---

## 9. Core 8 단계별 로드맵

| 단계 | 대상 | 주요 산출물 |
| :---: | :--- | :--- |
| **Phase 0** *(완료)* | `common_system` | `COM-PERF-008/009/010`, JSON Schema v1, `compare_benchmarks.py` v2, `reusable-perf-regression.yml` v2, `alloc_counter.h`, `sync_baseline_doc.py`, `conformance_lint.py` `perf` 검사 |
| **Phase 1** | Core 8 CI·계약 정비 | 누락된 `src/**` 트리거 수정(`container_system`, `database_system`), `repetitions: 7` 및 GCC 13 통일, `network_system` CMake 타깃화, `pacs_system` 네이티브 JSON 전환, 중복 워크플로 정리 |
| **Phase 2** | Core 8 Track A | Core 8 핫패스에 `alloc_counter.h` 적용 및 `det-fail-on-regression: true` 전면 활성화 |
| **Phase 3** | Core 8 Track B1 | `confirmation-rerun: true` 활성화, 20회 연속 안정성 지표 수집 후 Tier별 Hard Gate 승격, `baseline.ubuntu-24.04.json` 및 `BASELINE(.kr).md` 일괄 갱신 |
| **Phase 4** | L3b / L4 및 Outer 4 | `ecosystem_build.py` 스냅샷 기반 Core 8 실구현 E2E 파이프라인 자동화 및 `messaging_system`, `file_trans_system`, `pacs_bridge`, `dicom_viewer` 온보딩 |
