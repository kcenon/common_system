---
doc_id: "COM-PROJ-001"
doc_title: "변경 이력"
doc_version: "1.0.0"
doc_date: "2026-12-20"
doc_status: "Released"
project: "common_system"
category: "PROJ"
---

# 변경 이력

> **SSOT**: 이 문서는 영문 정본 [CHANGELOG.md](../CHANGELOG.md)의 한국어 번역본입니다.

Common System 프로젝트의 모든 주요 변경 사항이 이 파일에 문서화됩니다.

이 문서는 [Keep a Changelog](https://keepachangelog.com/ko/1.0.0/) 형식을 따르며,
프로젝트는 [Semantic Versioning](https://semver.org/lang/ko/)을 준수합니다.

> **언어:** [English](../CHANGELOG.md) | **한국어**

---

## [Unreleased]

### 추가됨

- Python 표준 라이브러리 기반 선언적 SVG 생성기·린터(`tools/diagram-gen/`), 14개 저장소 `ecosystem-topology.json` SSOT, `ecosystem-table` 생성기 및 재사용 가능한 `.github/workflows/reusable-doc-audit.yml` 추가.

### 변경됨

- `doc-audit.yml` 및 `doc-audit-ecosystem.yml`에서 `--quick`·`tee` 종료코드 마스킹을 제거해 전체 감사 게이트를 강제하고, `tools/doc-audit/`의 GitHub 헤딩 슬러그·경로 이탈 검증 및 간결한 README 일관성 검사를 고도화하며 루트 `AGENTS.md` 추가.
- `common_system` 문서(`VCPKG_DEPLOYMENT.md`, `VERSIONING.md`, `docs/PRODUCTION_SECURITY.md`, `docs/ECOSYSTEM.md`, `docs/contributing/CONTRIBUTING.md`, 템플릿 앵커)를 최신 코드·생태계 기준으로 현행화하고 구형 `DEPENDENCY_MATRIX` 문서를 `docs/archive/`로 아카이브.

## [1.0.0] - 2026-12-15

### 추가됨

- 재사용 가능한 생태계 소크 테스트 하네스, 24시간 Docker 러너, `SOAK-E2E` 병원 파이프라인 스위트, 프로세스 트리 RSS/FD/CLOSE_WAIT 집계 추가 ([#774](https://github.com/kcenon/common_system/pull/774) - [#779](https://github.com/kcenon/common_system/pull/779)).
- 회귀 차단 옵션(`fail-on-regression`)을 갖춘 A/B 성능 벤치마크 하네스 추가 ([#773](https://github.com/kcenon/common_system/pull/773), [#778](https://github.com/kcenon/common_system/pull/778)).
- 일관성 검증기(`conformance`, `version-drift`, `tag-reality`) 및 표준 의존성 옵션 별칭 추가 ([#701](https://github.com/kcenon/common_system/issues/701)).
- `cmake/template/safety.cmake` 방어적 빌드 가드 및 `kcenon_template_add_build_interface_includes` 추가 ([#667](https://github.com/kcenon/common_system/issues/667), [#669](https://github.com/kcenon/common_system/issues/669)).
- 8개 코어 포트를 의존성 순서대로 검증하는 vcpkg 종단 간 통합 워크플로 추가 ([#604](https://github.com/kcenon/common_system/issues/604)).
- doxygen-awesome-css 테마 및 표준 메인페이지 적용 ([#581](https://github.com/kcenon/common_system/issues/581)).
- SemVer 기반 공개 API 안정성 보장 정책 적용 ([#640](https://github.com/kcenon/common_system/issues/640)).

### 변경됨

- 14개 저장소 생태계 허브(`docs/ECOSYSTEM_OVERVIEW.md`), 계층 그래프, 버전 매트릭스 통합 ([#780](https://github.com/kcenon/common_system/pull/780)).
- 라이선스를 `Apache-2.0 WITH LLVM-exception`으로 전환 ([#789](https://github.com/kcenon/common_system/pull/789)).
- Zero-Asio 교차 빌드 지원 및 레지스트리 기준선 갱신 ([#783](https://github.com/kcenon/common_system/pull/783)).

### 수정됨

- `macos-latest` 러너 전환 및 통합 테스트/Result 회귀 안정화 ([#758](https://github.com/kcenon/common_system/pull/758), [#760](https://github.com/kcenon/common_system/pull/760), [#762](https://github.com/kcenon/common_system/pull/762), [#770](https://github.com/kcenon/common_system/pull/770)).
- `circuit_breaker::get_stats()`의 `const_cast` 제거 및 동결된 `service_container::clear()` 오류 반환 수정 ([#492](https://github.com/kcenon/common_system/issues/492), [#494](https://github.com/kcenon/common_system/issues/494)).

## [0.2.0] - 2026-03-11

### 추가됨

- 재사용 가능한 릴리스 워크플로, FetchContent 핀 검증, Apache-2.0 NOTICE 수집, SOUP 버전 드리프트 탐지 추가 (#423, #424, #432, #433).

### 변경됨

- 패키지 관리를 vcpkg 중심으로 표준화하고 `fmt`를 제거하여 `std::format`으로 마이그레이션 완료 (#429, #434, #435).

## [0.1.0] - 2026-03-09

### 추가됨

- `Result<T>`, `IExecutor`, `EventBus`, 헬스 모니터링, 설정 로더/워처, DI 컨테이너, C++20 Concepts, 어댑터 프레임워크, 피처 플래그, 회복 패턴, SBOM/SOUP 준수 문서 구축.

---

## 라이선스

이 프로젝트는 Apache-2.0 WITH LLVM-exception 라이선스를 따릅니다. 자세한 내용은 [LICENSE](../LICENSE) 파일을 참조하세요.
