# Changelog

<!-- SSOT: This root CHANGELOG.md is the single source of truth for the
     English changelog. The Korean translation lives at docs/CHANGELOG.kr.md. -->

> **SSOT:** This file is the single source of truth for the English changelog.
> **Language:** **English** | [한국어](docs/CHANGELOG.kr.md)

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.0.0] - 2026-12-26

### Added

- Add unified `2.0.0` ecosystem versioning manifest (`ci/ecosystem-versions.json`), SSOT consistency validator (`scripts/check_version_consistency.py`), and unit tests (`scripts/tests/test_version_consistency.py`) under the Minor-Lockstep / Patch-Independent policy.
- Add pure Python standard-library declarative SVG generator and linter (`tools/diagram-gen/`), 14-repository `ecosystem-topology.json` SSOT, `ecosystem-table` Markdown table generator, and `.github/workflows/reusable-doc-audit.yml`.

### Changed

- Enforce full documentation audit gates in `doc-audit.yml` and `doc-audit-ecosystem.yml` (remove `--quick` and `| tee` status masking), fix GitHub heading slugging and escaping-path checks in `tools/doc-audit/`, align `checker_structure.py` with concise README parity rules, and add tool-neutral `AGENTS.md`.
- Modernize documentation across `common_system` (`VCPKG_DEPLOYMENT.md`, `VERSIONING.md`, `docs/RELEASING.md`, `docs/PRODUCTION_SECURITY.md`, `docs/ECOSYSTEM.md`, `docs/contributing/CONTRIBUTING.md`, template heading anchors), archive `docs/advanced/DEPENDENCY_MATRIX.{md,kr.md}`, and replace active Mermaid blocks with Light/Dark SVG pairs.
- Strip SemVer pre-release and build suffixes before `project(common_system VERSION ...)` in `CMakeLists.txt` and update `release-template.yml` to validate `VERSION`, multiline `CMakeLists.txt`, and `vcpkg.json` (`version-semver` / `version`).
- Pin `on-release-sync-registry.yml` and `sync-vcpkg-registry.yml` defaults to the unified `2.0.0` tooling revision.

### Fixed

- Run `ecosystem-vcpkg-integration.yml` across all 8 topological layers per OS runner (`ubuntu-24.04` and `macos-latest`) and update consumer `vcpkg-configuration.json` baseline to `69cab97d` and `container_system::container_system` ([#755](https://github.com/kcenon/common_system/issues/755)).

## [1.0.0] - 2026-12-15

### Added

- Add reusable ecosystem soak harness, 24h Docker runner, `SOAK-E2E` hospital pipeline suite, process-tree RSS/FD/CLOSE_WAIT aggregation, and SIGTERM/SIGINT graceful summary writing ([#774](https://github.com/kcenon/common_system/pull/774), [#775](https://github.com/kcenon/common_system/pull/775), [#776](https://github.com/kcenon/common_system/pull/776), [#777](https://github.com/kcenon/common_system/pull/777), [#779](https://github.com/kcenon/common_system/pull/779)).
- Add reusable interleaved A/B performance benchmark harness with `fail-on-regression` hard-gate option ([#773](https://github.com/kcenon/common_system/pull/773), [#778](https://github.com/kcenon/common_system/pull/778)).
- Add strict coherence validators (`conformance`, `version-drift`, `tag-reality`) and canonical sibling dependency option aliases; template 1.4.0 adds `dependency_options.cmake` ([#701](https://github.com/kcenon/common_system/issues/701))
- `cmake/template/safety.cmake`: new module hosting defensive build-config guards. Provides `kcenon_template_forbid_in_release(<flag_var> [REASON <text>])` for the "prohibit a mock-only flag in Release builds" idiom. Multi-config-aware (skips the configure-time check when `CMAKE_BUILD_TYPE` is empty). Template VERSION bumped to 1.3.0 ([#669](https://github.com/kcenon/common_system/issues/669))
- `cmake/template/targets.cmake`: `kcenon_template_add_build_interface_includes(<target> <visibility> <dir>...)` helper for attaching `BUILD_INTERFACE`-only include directories without pairing with `INSTALL_INTERFACE`. Template VERSION bumped to 1.1.0 ([#667](https://github.com/kcenon/common_system/issues/667))
- End-to-end ecosystem vcpkg integration test workflow that validates all 8 ports in dependency order on Ubuntu and macOS ([#604](https://github.com/kcenon/common_system/issues/604))
- Modernize Doxygen documentation with doxygen-awesome-css theme and standardized mainpage ([#581](https://github.com/kcenon/common_system/issues/581))
- API stability guarantee: all public headers are now frozen under SemVer rules ([#640](https://github.com/kcenon/common_system/issues/640))

### Changed

- Unify 14-repository ecosystem hub (`docs/ECOSYSTEM_OVERVIEW.md`), tier graph, and version matrix ([#780](https://github.com/kcenon/common_system/pull/780)).
- Pin `aquasecurity/trivy-action` to full commit SHA (`v0.36.0`) in `cve-scan.yml` and codify D2 branch-reconciliation and D4 SSH-signed annotated release tag procedures in `CONTRIBUTING.md` and `docs/RELEASING.md` ([#700](https://github.com/kcenon/common_system/issues/700), [#766](https://github.com/kcenon/common_system/issues/766)).
- Opt in to cross-repo dispatch via `ECOSYSTEM_DISPATCH_ENABLED` and run weekly pull-based ecosystem head checks ([#767](https://github.com/kcenon/common_system/pull/767))
- Pin Doxygen version to 1.12.0 in reusable CI workflow for reproducible documentation builds ([#590](https://github.com/kcenon/common_system/issues/590))
- Enable `WARN_NO_PARAMDOC` in Doxyfile for stricter parameter documentation checks ([#590](https://github.com/kcenon/common_system/issues/590))
- Promote `typed_error_code` as the stable category-based error code type, removing planned rename to `error_code` ([#640](https://github.com/kcenon/common_system/issues/640))

### Fixed

- Replace retired `macos-14` GitHub Actions runner with `macos-latest` in vcpkg integration and build-chain workflows ([#770](https://github.com/kcenon/common_system/pull/770))
- Stabilize integration test coverage execution and Result timing/move regression tests ([#758](https://github.com/kcenon/common_system/pull/758), [#760](https://github.com/kcenon/common_system/pull/760), [#762](https://github.com/kcenon/common_system/pull/762))
- Remove `const_cast` in `circuit_breaker::get_stats()` by making `failure_window` methods const-correct ([#492](https://github.com/kcenon/common_system/issues/492))
- Return error from `service_container::clear()` when container is frozen ([#494](https://github.com/kcenon/common_system/issues/494))

### Documentation

- Standard amendment v1.0 → v1.1: document `cmake/template/` exception for the layout-standard owner ([#671](https://github.com/kcenon/common_system/issues/671))

## [0.2.0] - 2026-03-11

### Added
- Reusable release workflow and FetchContent pin checker (#433)
- Automated Apache-2.0 NOTICE file collection (#432)
- SOUP version drift detection to ecosystem CI (#424)
- Changelog generation from conventional commits (#423)

### Changed
- Standardized on vcpkg-only package management (#429)
- Pinned FetchContent examples to release tags (#422)
- Finalized fmt removal from ecosystem documentation (#435)

### Documentation
- fmt to std::format migration guide (#434)
- Transitive dependency chain documentation (#427)
- Ecosystem release pin matrix (#425)
- LICENSE-THIRD-PARTY with transitive dependencies (#431)

## [0.1.0] - 2026-03-09

### Added
- Core `Result<T>` pattern for unified error handling
- `IExecutor` interface for async execution abstraction
- `EventBus` for decoupled inter-module communication
- Health monitoring interfaces
- Configuration subsystem with file watching
- DI container and unified bootstrapper
- C++20 concepts integration
- Comprehensive adapter framework
- Feature flags framework
- Resilience patterns (circuit breaker, retry)
- Cross-system ecosystem pipeline benchmarks (#376)
- Unified compiler version enforcement (#373)
- CycloneDX SBOM-based CVE scanning (#385)
- IEC 62304 SOUP compliance documentation (#388)

### Infrastructure
- GitHub Actions CI/CD with sanitizer testing
- Doxygen documentation with reusable workflow
- vcpkg manifest with version overrides
- Cross-platform support (Linux, macOS, Windows)
