---
doc_id: "COM-PERF-008"
doc_title: "kcenon Ecosystem Performance Testing Standard"
doc_version: "1.0.0"
doc_date: "2026-12-22"
doc_status: "Released"
project: "common_system"
category: "PERF"
---

# kcenon Ecosystem Performance Testing Standard

> **SSOT**: This document is the single source of truth for **kcenon Ecosystem Performance Testing Standard**.

**Language:** **English** | [한국어](kcenon-performance-standard.kr.md)

| Field | Value |
|-------|-------|
| **Version** | `1.0.0` |
| **Status** | Released |
| **Primary Scope** | Core 8 C++20 systems (`common_system` through `pacs_system`) |
| **Expansion Scope** | Outer 4 systems (`messaging_system`, `file_trans_system`, `pacs_bridge`, `dicom_viewer`) |
| **Owner** | `common_system` (Tier 0) |

---

## 1. Purpose, Scope, and Governance

This standard defines the canonical testing taxonomy, reference build and runner environment, JSON output schema, statistical methodology, two-track regression gate policy, and baseline documentation rules across the kcenon ecosystem. It complements the structural rules in [kcenon System Layout Standard](kcenon-system-layout.md) and covers the repositories cataloged in [ECOSYSTEM_OVERVIEW.md](ECOSYSTEM_OVERVIEW.md).

- **Phase 0–3 priority (Core 8):** `common_system`, `thread_system`, `container_system`, `logger_system`, `monitoring_system`, `database_system`, `network_system`, `pacs_system`.
- **Phase 4 expansion (Outer 4):** `messaging_system`, `file_trans_system`, `pacs_bridge`, `dicom_viewer`.
- **Versioning (SemVer):**
  - `MAJOR`: breaking changes to the schema, gate semantics, or required counters.
  - `MINOR`: additive layers, optional fields, or non-breaking conformance checks.
  - `PATCH`: clarifications, typo fixes, and exception table updates.

---

## 2. Five-Layer Testing Taxonomy (L0–L4)

Applying one regression threshold to microbenchmarks, disk/network I/O, and multi-hour soak tests produces either false positives on noisy I/O paths or blind spots on heap allocations. Every system MUST organize performance verification into five distinct layers:

| Layer | Name | Target Scope | Required Metrics | Execution Cadence |
| :---: | :--- | :--- | :--- | :--- |
| **L0** | **Deterministic Resource Profile** | Hot-path heap allocations, bytes allocated, peak RSS | `allocs_per_op`, `bytes_per_op`, `peak_rss_bytes`, `zero_alloc_expected` | Every PR (mandatory) |
| **L1** | **Component Microbenchmarks** | Single class or algorithm hot paths (CPU-bound) | `real_time` / `cpu_time` median, `items_per_second`, `bytes_per_second` | Every PR (mandatory) |
| **L2** | **Subsystem, Concurrency & I/O** | Thread pool contention, SQLite WAL, loopback transport, async logger sinks | Median + `p95_ns` / `p99_ns`, scaling efficiency, `peak_rss_bytes` | Every PR (smoke subset) + Nightly (full) |
| **L3a** | **Interface Boundary E2E (Mock)** | `common_system` virtual boundary & EventBus overhead ([ECOSYSTEM_BENCHMARKS.md](ECOSYSTEM_BENCHMARKS.md)) | End-to-end nanoseconds across Tiers 0–5 interfaces | `common_system` PR / `workflow_dispatch` |
| **L3b** | **Real-Stack Cross-System E2E** | Integrated Core 8 pipelines ([E2E_BENCHMARKS.md](performance/E2E_BENCHMARKS.md)) | End-to-end throughput, latency, per-system overhead (%) | Weekly + Pre-release |
| **L4** | **Soak & Stress** | Sustained load, connection churn, resource leak detection | RSS slope/growth, FD slope/growth, `CLOSE_WAIT` growth, error rate | Weekly + Pre-release |

### L4 Soak Limits (Canonical Reference)

L4 soak verification MUST execute via [reusable-soak.yml](../.github/workflows/reusable-soak.yml) and [soak_harness.py](../tools/soak/soak_harness.py), enforcing the ecosystem limits:

| Limit Key | Threshold | Description |
| :--- | ---: | :--- |
| `rss_growth_mb_after_warmup` | `<= 64.0 MB` | Post-warmup RSS increase ceiling |
| `rss_slope_mb_per_hour` | `<= 1.0 MB/hr` | Ordinary least-squares RSS drift rate |
| `fd_growth_after_warmup` | `<= 16` | Open file descriptor increase ceiling |
| `fd_slope_per_hour` | `<= 0.2 FD/hr` | Open file descriptor drift rate |
| `close_wait_growth` | `0` | Net new `CLOSE_WAIT` sockets (strict zero) |

---

## 3. Reference Environment, Layout, and Build Conventions

### 3.1 CI Reference Profile (Core 8)

All canonical baseline snapshots and Core 8 PR A/B comparisons MUST standardize on a single Linux baseline profile:

| Setting | Normative Standard | Notes |
| :--- | :--- | :--- |
| **CI Runner** | `ubuntu-24.04` (x86_64) | Single reference baseline (macOS ARM64 is auxiliary) |
| **Compiler** | **GCC 13** (`g++` on `ubuntu-24.04`) | Single Core 8 baseline compiler (`CMAKE_CXX_COMPILER=g++`) |
| **Build Type & Flags** | `Release`, `-O3 -DNDEBUG -fno-lto` | MSVC auxiliary profile: `/O2 /DNDEBUG` |
| **Thread Cap** | `min(requested, hardware_concurrency())` | Multi-threaded CI benchmarks MUST cap workers to physical/vCPU count to avoid oversubscription noise |

### 3.2 Directory Layout and CMake Options

- **L0/L1 benchmarks:** `<repo>/benchmarks/`
- **L2 subsystem/stress performance tests:** `<repo>/integration_tests/performance/`
- **CMake toggle:** `<PREFIX>_BUILD_BENCHMARKS` (`COMMON_`, `THREAD_`, `CONTAINER_`, `LOGGER_`, `MONITORING_`, `DATABASE_`, `NETWORK_`, `PACS_`). Existing generic `BUILD_BENCHMARKS` options remain supported as deprecation aliases for one minor release.
- **Direct compiler invocation prohibition:** Benchmark targets MUST be built through CMake presets/targets rather than ad-hoc `g++` commands in workflow files.

---

## 4. Benchmark Framework, JSON Schema v1, and L0 Instrumentation

### 4.1 Framework & Output Contract

- **Default framework:** Google Benchmark (`benchmark::benchmark`).
- **Mandatory JSON Schema v1:** Every CI benchmark executable MUST emit JSON conforming to [benchmark-result.schema.json](../schemas/benchmark-result.schema.json). Parsing human-readable `stdout` with regular expressions in CI workflows is prohibited.
- **Required fields per entry:** `name` (non-empty string) and `real_time` (finite non-negative number), with `time_unit` in `{ns, us, ms, s}`.
- **Provenance fields in `context`:** `date`, `git_sha`, `runner`, `compiler`, `compiler_version`, `build_flags`, `num_cpus`, `layer`, `system`.
- **Optional tail and throughput fields:** `cpu_time`, `p50_ns`, `p95_ns`, `p99_ns`, `items_per_second`, `bytes_per_second`.
- **Deterministic counter fields:** `allocs_per_op`, `bytes_per_op`, `cpu_instructions`, `syscalls_per_op`, `peak_rss_bytes`, and `zero_alloc_expected`.

### 4.2 Benchmark-Only Allocation Counter (L0)

Production libraries MUST NOT link global allocator overrides. For L0 deterministic tracking, `common_system` provides [alloc_counter.h](../benchmarks/common/alloc_counter.h) and [alloc_hooks.cpp](../benchmarks/common/alloc_hooks.cpp) strictly under `benchmarks/common/`.

- Benchmarks link `alloc_hooks.cpp` into benchmark executables only.
- Hot paths declare `kcenon::bench::scoped_alloc_counter alloc_guard(state, zero_alloc_expected);` before `for (auto _ : state)`.
- `scoped_alloc_counter` stops thread-local tracking before writing to `state.counters`, ensuring Google Benchmark's internal map allocations are never counted (see [result_benchmark.cpp](../benchmarks/result_benchmark.cpp)).

---

## 5. Statistical Methodology (`compare_benchmarks.py`)

Cloud runners exhibit cross-host CPU SKU variance and neighbor interference. All PR comparisons MUST run through [reusable-perf-regression.yml](../.github/workflows/reusable-perf-regression.yml) and [compare_benchmarks.py](../ci/perf/compare_benchmarks.py) using same-runner interleaved A/B execution:

1. **Discarded warmup:** Execute 1 warmup pass on both `base` and `head` and discard outputs.
2. **Interleaved rounds:** Alternate execution order (`base -> head` on odd rounds, `head -> base` on even rounds).
3. **Sample count rule (`repetitions >= 7` recommended, `5` minimum, `< 5` prohibited):**
   - With `n = 3`, the minimum two-sided Mann-Whitney U p-value is `2 / C(6,3) = 0.10` (`~0.08` with normal approximation), making `p < 0.05` mathematically unreachable.
   - With `n = 5`, the minimum exact two-sided p-value is `2 / C(10,5) = 0.00794`.
   - With `n = 7` (Core 8 standard), the minimum exact two-sided p-value is `2 / C(14,7) = 0.000583`, yielding robust statistical power and a 95% Hodges-Lehmann confidence interval.
4. **Exact Mann-Whitney U Test:** When there are no ties and `n1 + n2 <= 20`, `compare_benchmarks.py` computes the exact two-sided p-value via dynamic programming; larger or tied samples use tie-corrected normal approximation with continuity correction.
5. **Noise classification:** Benchmarks with `max(CV_base, CV_head) > 15%` are classified `NOISY` unless `p < 0.01`.
6. **Confirmation Rerun:** When `confirmation-rerun: true` is enabled, any benchmark flagged on Track B (`wall_regressed`) is re-executed in a targeted second interleaved A/B pass (`PERF_FILTER`); only regressions reproduced across both passes remain `REGRESSION` (unconfirmed spikes downgrade to `NOISY`). Track A deterministic regressions are never downgraded.

---

## 6. Two-Track CI Gate Policy and Graduation Criteria

Deterministic counters and wall-clock timings are gated separately so hardware jitter never weakens memory/allocation invariants:

| Track | Metrics Covered | Regression Threshold | Initial Gate Mode | Hard-Gate Graduation / Rule |
| :--- | :--- | :--- | :---: | :--- |
| **Track A (Deterministic)** | `allocs_per_op`, `bytes_per_op`, `cpu_instructions`, `syscalls_per_op`, `peak_rss_bytes` | `zero_alloc_expected`: any `allocs_per_op > 0`<br>General counters: `> +2%`<br>`peak_rss_bytes`: `> +5%` | **Immediate Hard Gate** (`det-fail-on-regression: true`) | Immune to VM jitter; enforce immediately upon L0 instrumentation |
| **Track B1 (L1 Wall-Clock)** | L1 `real_time` / `cpu_time` median | `> +10%` AND `p < 0.05` AND `CV <= 15%` AND rerun confirmed | Soft Gate (`wall-fail-on-regression: false`) | Graduates to Hard Gate after **20 consecutive `main` runs** with `NOISY < 5%` and **0 false positives** |
| **Track B2 (L2 Wall-Clock)** | L2 median & `p99_ns` | Median `> +15%` or `p99_ns > +25%` AND `p < 0.05` | **Soft Gate** + trend tracking | Advisory warning on I/O & concurrency suites |
| **Track C (L3b / L4)** | Cross-system E2E & Soak | Scenario SLO / `> +15%` (L3b); Section 2 soak limits (L4) | **Weekly + Pre-Release Gate** | Required before publishing tagged releases to `vcpkg-registry` |

### Intentional Regression Bypass

If a change intentionally trades performance or allocations for security, correctness, or functionality (mirroring `skip-cross-build` in `ecosystem-cross-build.yml`), maintainers MAY apply the PR label **`perf-regression-accepted`** and MUST document the justification and measured impact in the PR description.

---

## 7. Baseline Governance, Workflow Hygiene, and Conformance Lint

- **Single canonical raw baseline:** Each repository stores at most one canonical raw baseline JSON at `docs/performance/baseline.ubuntu-24.04.json`. Timestamped accumulation directories under `benchmarks/baselines/` are deprecated.
- **Automated bilingual doc sync:** Baseline tables and provenance in `docs/performance/BASELINE.md` and `docs/performance/BASELINE.kr.md` MUST use `<!-- PERF-BASELINE-START -->` / `<!-- PERF-BASELINE-END -->` markers (see [BASELINE_TEMPLATE.md](performance/BASELINE_TEMPLATE.md)) and be verified via [sync_baseline_doc.py](../ci/perf/sync_baseline_doc.py) `--check`.
- **Workflow consolidation:** Each repository maintains at most two performance workflows:
  1. `performance-regression.yml` (or `benchmark.yml` in `common_system`): PR interleaved A/B + `main` snapshot via `reusable-perf-regression.yml`.
  2. `performance-nightly.yml` (optional, for L2/L4 full suites).
  Legacy per-repo `compare_benchmarks.py` copies and single-shot `benchmarks.yml` workflows MUST be retired in favor of the central harness.
- **Automated structural enforcement:** [conformance_lint.py](../scripts/conformance_lint.py) enforces the `perf` check across all compliant repositories:
  1. Presence of `benchmarks/`, `tests/benchmarks/`, or `tests/bench/`.
  2. Presence of `<PREFIX>_BUILD_BENCHMARKS` / `BUILD_BENCHMARKS` in CMake options.
  3. Workflow calling `reusable-perf-regression.yml` with `repetitions >= 5` and `src/**` included whenever `pull_request.paths` is filtered and `src/` contains sources.
  4. Presence of `docs/BENCHMARKS.md`, `docs/performance/BASELINE.md`, and `docs/performance/BASELINE.kr.md`.
  5. Schema sanity of `docs/performance/baseline.ubuntu-24.04.json` when present.

---

## 8. Documented Exceptions

The following pre-existing deviations are officially recognized for Core 8 systems until their scheduled migration milestones:

| System | Exception | Rationale | Remediation Target |
| :--- | :--- | :--- | :--- |
| `thread_system` | Benchmarks reside in `tests/benchmarks/` instead of `benchmarks/` | Legacy directory structure prior to layout migration | Next layout alignment phase |
| `network_system` | Zero-dependency C++20 `chrono` harness in `tests/bench/` instead of Google Benchmark | Minimal-dependency Zero-Asio design; already emits compatible JSON | Phase 1: wrap via `NETWORK_BUILD_BENCHMARKS` CMake option |
| `pacs_system` | Catch2 `BENCHMARK` suite (`simd_performance`, `thread_performance`) | Documented Catch2 exception in [kcenon System Layout Standard](kcenon-system-layout.md) | Phase 1: emit JSON Schema v1 directly and remove stdout regex parsing |

New exceptions MUST be registered by submitting a PR updating this table in `common_system/docs/kcenon-performance-standard.md` and `kcenon-performance-standard.kr.md`.

---

## 9. Core 8 Phased Rollout Roadmap

| Phase | Scope | Key Deliverables |
| :---: | :--- | :--- |
| **Phase 0** *(Complete)* | `common_system` | `COM-PERF-008/009/010`, JSON Schema v1, `compare_benchmarks.py` v2, `reusable-perf-regression.yml` v2, `alloc_counter.h`, `sync_baseline_doc.py`, `conformance_lint.py` `perf` check |
| **Phase 1** | Core 8 CI & Contract | Fix missing `src/**` path filters (`container_system`, `database_system`), enforce `repetitions: 7` & GCC 13, CMake-ify `network_system`, native JSON in `pacs_system`, retire duplicate workflows |
| **Phase 2** | Core 8 Track A | Instrument Core 8 hot paths with `alloc_counter.h`; enable `det-fail-on-regression: true` |
| **Phase 3** | Core 8 Track B1 | Enable `confirmation-rerun: true`, collect 20-run stability telemetry, graduate L1 Hard Gate tier-by-tier, regenerate `baseline.ubuntu-24.04.json` + `BASELINE(.kr).md` |
| **Phase 4** | L3b / L4 & Outer 4 | Automate real-stack Core 8 E2E suite on `ecosystem_build.py` snapshot and onboard `messaging_system`, `file_trans_system`, `pacs_bridge`, `dicom_viewer` |
