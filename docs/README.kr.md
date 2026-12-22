---
doc_id: "COM-GUID-006"
doc_title: "Common System 문서"
doc_version: "1.1.0"
doc_date: "2026-12-20"
doc_status: "Released"
project: "common_system"
category: "GUID"
---

# Common System 문서

> **SSOT**: [README.md](./README.md)가 문서 SSOT 레지스트리이며, 이 문서는 한국어 안내 허브입니다.

> **Language:** [English](README.md) | **한국어**

`common_system` 문서에 오신 것을 환영합니다. 이 디렉토리에는 C++20 기반 인터페이스 라이브러리 `common_system`과 14개 kcenon 생태계 저장소의 통합 가이드, API 레퍼런스, 성능 기준선 및 모범 사례가 정리되어 있습니다.

## 목차

### 아키텍처 및 생태계

- **[시스템 아키텍처](ARCHITECTURE.kr.md)** / **[English](ARCHITECTURE.md)**
  - 14개 저장소 생태계 계층 구조, 의존성 그래프 및 C++20 모듈 빌드 구조
- **[생태계 개요](ECOSYSTEM_OVERVIEW.md)** / **[생태계 통합](ECOSYSTEM.md)**
  - 전체 14개 저장소 계층, 상태, 버전 매트릭스 및 `vcpkg-registry` 기준선
- **[구조](advanced/STRUCTURE.md)** / **[프로젝트 구조](PROJECT_STRUCTURE.kr.md)**
  - 프로젝트 디렉터리 레이아웃 및 네임스페이스 구성
- **[런타임 바인딩 아키텍처](architecture/RUNTIME_BINDING.md)**
  - `GlobalLoggerRegistry` 및 `SystemBootstrapper` 런타임 로거 바인딩

### 에러 처리 및 API

- **[API 레퍼런스](API_REFERENCE.kr.md)** / **[English](API_REFERENCE.md)** / **[빠른 요약](API_QUICK_REFERENCE.md)**
  - `Result<T>`, `IExecutor`, `ILogger`, `service_container`, `simple_event_bus`, `circuit_breaker`
- **[에러 처리 가이드라인](guides/ERROR_HANDLING.kr.md)** / **[English](guides/ERROR_HANDLING.md)**
  - `Result<T>` 모나딕 연산 (`map`, `and_then`, `or_else`) 및 에러 전파 패턴
- **[에러 코드 레지스트리](ERROR_CODE_REGISTRY.kr.md)** / **[English](ERROR_CODE_REGISTRY.md)**
  - 생태계 시스템별 에러 코드 범위 및 할당

### 통합 및 마이그레이션

- **[호환성 매트릭스](COMPATIBILITY.kr.md)** / **[English](COMPATIBILITY.md)**
  - 생태계 버전 호환성 및 업그레이드 가이드라인
- **[통합 가이드](guides/INTEGRATION.kr.md)** / **[English](guides/INTEGRATION.md)**
  - 시스템 통합 예제 및 패턴
- **[통합 정책](guides/INTEGRATION_POLICY.kr.md)** / **[English](guides/INTEGRATION_POLICY.md)**
  - 필수/선택 의존성 계층 및 CMake 구성 정책
- **[C++20 모듈 마이그레이션](guides/MODULE_MIGRATION.kr.md)** / **[English](guides/MODULE_MIGRATION.md)**
  - 헤더에서 C++20 명명된 모듈로 전환
- **[마이그레이션 가이드](advanced/MIGRATION.kr.md)** / **[English](advanced/MIGRATION.md)**
  - `common_system` 통합 및 버전별 마이그레이션

### 개발 가이드라인

- **[RAII 가이드라인](guides/RAII_GUIDELINES.kr.md)** / **[English](guides/RAII_GUIDELINES.md)**
- **[스마트 포인터 가이드라인](guides/SMART_POINTER_GUIDELINES.kr.md)** / **[English](guides/SMART_POINTER_GUIDELINES.md)**
- **[싱글톤 패턴 가이드라인](SINGLETON_GUIDELINES.kr.md)** / **[English](SINGLETON_GUIDELINES.md)**
- **[에러 코드 가이드라인](guides/ERROR_CODE_GUIDELINES.md)**

### 성능 및 품질

- **[에코시스템 성능 테스트 표준](kcenon-performance-standard.kr.md)** / **[English](kcenon-performance-standard.md)**
  - L0–L4 성능 테스트 계층, JSON Schema v1, 통계 회귀 판정 및 이원화 CI 게이트 표준
- **[성능 베이스라인](performance/BASELINE.kr.md)** / **[English](performance/BASELINE.md)**
  - 보존된 CI 벤치마크 기준선 스냅샷 (`2026-09-12`)
- **[벤치마크 근거](BENCHMARKS.kr.md)** / **[English](BENCHMARKS.md)**
  - 측정 환경, 명령, 원본 결과 및 해석 한계
- **[프로덕션 품질](PRODUCTION_QUALITY.kr.md)** / **[English](PRODUCTION_QUALITY.md)**
  - 테스트, 정적 분석, 커버리지 및 품질 기준
- **[의존성 매트릭스](../DEPENDENCY_MATRIX.md)** / **[생태계 개요](ECOSYSTEM_OVERVIEW.md)**
- **[변경 이력](CHANGELOG.kr.md)** / **[English](../CHANGELOG.md)**

---

**버전:** 1.0.0
**마지막 업데이트:** 2026-12-20
**관리자:** kcenon
