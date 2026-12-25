# Versioning Policy

This document defines the unified semantic versioning policy, release train governance,
single-source-of-truth (SSOT) validation, and consumer guidance for the kcenon ecosystem.

> **Maintained in**: `common_system` (Tier 0, ecosystem root)
> **Machine-readable manifest**: [ci/ecosystem-versions.json](ci/ecosystem-versions.json)
> **Applies to**: Core 8 (`common_system`, `thread_system`, `container_system`,
> `logger_system`, `monitoring_system`, `database_system`, `network_system`,
> `pacs_system`) and companion ecosystem repositories; see
> [docs/ECOSYSTEM_OVERVIEW.md](docs/ECOSYSTEM_OVERVIEW.md) for the full 14-repository map.

## Version Format

All ecosystem libraries use [Semantic Versioning 2.0.0](https://semver.org/):

```
MAJOR.MINOR.PATCH[-PRERELEASE]
```

Four-part version numbers (for example, `0.2.0.0`) are prohibited in `VERSION`,
`CMakeLists.txt`, `vcpkg.json`, and `Doxyfile`.

| Component | Increment when |
|-----------|----------------|
| **MAJOR** | Breaking changes to public API or ABI |
| **MINOR** | New features added in a backward-compatible manner |
| **PATCH** | Backward-compatible bug fixes |

Tag format: `v{MAJOR}.{MINOR}.{PATCH}` (e.g., `v2.0.0`)

Pre-release versions append a hyphen suffix: `v2.0.0-rc.1`, `v2.0.0-beta.1`, `v2.0.0-alpha.1`

## Unified Ecosystem Versioning (`2.0.0` Train)

Because `thread_system`, `container_system`, and `database_system` have immutable
protected `v1.0.0` tags and `database_system` already advanced its public ABI to `2.0.0`
(Decision D3), the ecosystem unifies on the **`2.0.0` release train** under a
**Minor-Lockstep / Patch-Independent** model:

- **MAJOR and MINOR (`2.x.0`)**: Synchronized across the active ecosystem repositories so
  a matching `MAJOR.MINOR` baseline guarantees API/ABI compatibility across tiers.
- **PATCH (`2.x.y`)**: Independent per repository for backward-compatible bug fixes,
  avoiding unnecessary cascade releases across unaffected downstream libraries.
- **Snapshot & Peer Infrastructure**: `vcpkg-registry` tags unified train snapshots (`v2.0.0`);
  test-peer containers such as `dcmtk-docker` maintain independent versions (`v0.3.0`).

### Tier 0–6 Train Targets (`2.0.0`)

| Tier | Repository | Train Target | Policy | Maturity / Notes |
|------|------------|--------------|--------|------------------|
| 0 | `common_system` | `v2.0.0` | `lockstep` | Stable foundation (`0x00020000` ABI) |
| 1 | `thread_system` | `v2.0.0` | `lockstep` | Stable core |
| 1 | `container_system` | `v2.0.0` | `lockstep` | Stable core |
| 2 | `logger_system` | `v2.0.0` | `lockstep` | Stable async logging |
| 3 | `monitoring_system` | `v2.0.0` | `lockstep` | Stable observability |
| 3 | `database_system` | `v2.0.0` | `lockstep` | Aligned with breaking DAL v2 (Decision D3) |
| 4 | `network_system` | `v2.0.0` | `lockstep` | Zero-Asio architecture (`OpenSSL >= 3.5`) |
| 5 | `pacs_system` | `v2.0.0-rc.1` | `lockstep` | Release candidate pending full validation |
| 5 | `file_trans_system` | `v2.0.0-beta.1` | `lockstep` | Beta pending P1 integration fixes |
| 5 | `messaging_system` | `v2.0.0-alpha.1` | `lockstep` | `experimental` lifecycle status |
| 6 | `pacs_bridge` | `v2.0.0-beta.1` | `lockstep` | C++23 gateway, beta verification |
| 6 | `dicom_viewer` | `v2.0.0-beta.1` | `lockstep` | C++23 medical viewer |
| Infra | `vcpkg-registry` | `v2.0.0` | `snapshot` | Core 8 unified port baseline |
| Infra | `dcmtk-docker` | `v0.3.0` | `independent` | Standalone Docker test peer |

## Breaking Change Definition

A **MAJOR** version bump is required when any of the following occur:

- **Public API removal or rename** — Removing or renaming a public function, class,
  struct, enum, or type alias that was present in the previous release
- **Signature change** — Modifying the parameter list or return type of a public function
- **Behavior change** — Changing the documented behavior of a public API in a way that
  requires consumer code changes (e.g., error semantics, ownership, lifetime)
- **Header reorganization** — Moving or renaming public headers that break `#include`
  paths (unless a compatibility shim is provided)
- **CMake interface change** — Renaming or removing CMake targets, options, or variables
  consumed by downstream `find_package` or `FetchContent`
- **C++ standard bump** — Increasing the minimum required C++ standard beyond the tier baseline

Non-breaking changes that do **not** require a MAJOR bump:

- Adding new functions, classes, or overloads to an existing API
- Adding new CMake options with backward-compatible defaults
- Internal refactoring with no public interface change
- Deprecating (but not removing) a symbol
- Test or documentation changes

## Version Single Source of Truth (SSOT)

Every C++ repository in Tiers 0–6 maintains a **single root `VERSION` file** containing
only the 3-part SemVer string (including any pre-release suffix, e.g., `2.0.0` or `2.0.0-beta.1`).
All other build, packaging, and documentation files derive from or match it:

| Location | Requirement | Notes |
|----------|-------------|-------|
| `VERSION` | Exact SemVer (`X.Y.Z[-pre]`) | Single line, authoritative source |
| `CMakeLists.txt` | Reads `VERSION` and strips `[-+].*$` before `project(... VERSION ...)` | CMake `project(VERSION)` rejects `-beta.1` suffixes |
| `vcpkg.json` | `"version-semver": "X.Y.Z[-pre]"` | `"port-version"` resets to `0` on version bump |
| `Doxyfile` | `PROJECT_NUMBER = @PROJECT_VERSION@` or exact match | Verified by `conformance_lint.py` and `check_version_consistency.py` |
| C++ version headers | Generated from `.in` templates via CMake `@PROJECT_VERSION_*@` | Never hardcode major/minor/patch numbers |
| `CHANGELOG.md` | `## [X.Y.Z[-pre]] - YYYY-MM-DD` | Required before tagging |

Standard CMake snippet for reading `VERSION` safely with pre-release support:

```cmake
file(READ "${CMAKE_CURRENT_SOURCE_DIR}/VERSION" PROJECT_VERSION_RAW)
string(STRIP "${PROJECT_VERSION_RAW}" PROJECT_VERSION_FULL)
string(REGEX REPLACE "[-+].*$" "" PROJECT_VERSION "${PROJECT_VERSION_FULL}")
project(<repo_name> VERSION ${PROJECT_VERSION} LANGUAGES CXX)
```

Validate any repository or the full workspace with [scripts/check_version_consistency.py](scripts/check_version_consistency.py):

```bash
python3 scripts/check_version_consistency.py --root . --require-semver-key --require-changelog
python3 scripts/check_version_consistency.py --workspace .. --manifest ci/ecosystem-versions.json
```

## Release Process

### Step 1 — Update `VERSION`, `vcpkg.json`, and `CHANGELOG.md` on `develop`

1. Update `VERSION` to the target `X.Y.Z[-pre]`.
2. Update `"version-semver"` in `vcpkg.json` and reset `"port-version"` to `0`.
3. Move entries in `CHANGELOG.md` from `[Unreleased]` to `## [X.Y.Z[-pre]] - YYYY-MM-DD`.
4. Verify locally with `check_version_consistency.py` and `conformance_lint.py`.
5. Merge via pull request to `develop` after all required CI checks pass.

### Step 2 — Promote `develop` to `main` via Merge Commit (Decision D2)

Release promotion from `develop` to `main` **must** use a merge-commit PR (`gh pr merge --merge`),
preserving two-parent commit ancestry so `scripts/check_tag_reality.py` can independently verify
release provenance. Never squash-merge `develop` into `main` or force-reset `develop`.

### Step 3 — Create and push an SSH-signed annotated tag (Decision D4)

```bash
git checkout main && git pull --ff-only origin main
git tag -s -a v2.0.0 -m "Release v2.0.0"
git verify-tag v2.0.0
git push origin v2.0.0
```

All `refs/tags/v*` tags are protected against deletion or movement. See [docs/RELEASING.md](docs/RELEASING.md)
for SSH signing key setup and backup verification.

Pushing the tag triggers `.github/workflows/release.yml`, which:

1. Validates version consistency across `VERSION`, `CMakeLists.txt`, `vcpkg.json`, and Git tag
2. Builds and tests on Ubuntu, macOS, and Windows
3. Publishes a GitHub Release with auto-generated changelog from conventional commits
4. Triggers `sync-vcpkg-registry.yml` (for Core 8 ports) to open a PR against `kcenon/vcpkg-registry`

### Reusable Release Workflow

Ecosystem repositories invoke the shared release workflow template:

```yaml
# .github/workflows/release.yml
name: Release
on:
  push:
    tags: ['v[0-9]+.[0-9]+.[0-9]+*']
jobs:
  release:
    uses: kcenon/common_system/.github/workflows/release-template.yml@main
    with:
      project-name: <your_project_name>
      cmake-configure-options: >-
        -D<YOUR_PROJECT>_BUILD_TESTS=ON
    permissions:
      contents: write
```

#### Available Inputs

| Input | Default | Description |
|-------|---------|-------------|
| `project-name` | *(required)* | Name matching `project()` in CMakeLists.txt |
| `cmake-build-type` | `Release` | CMake build type |
| `build-tests` | `true` | Run tests during release validation |
| `vcpkg-enabled` | `true` | Use vcpkg for dependency management |
| `cmake-configure-options` | `''` | Additional CMake flags (e.g., `-DFOO=ON`) |

### Step 4 — Synchronize `main` back to `develop` (Decision D2)

After promotion or any direct release commit on `main`, merge `main` back into `develop`
using a two-parent merge commit so `git merge-base --is-ancestor origin/main origin/develop` remains true.

## Changelog Generation

Release notes are generated automatically from commit messages using conventional
commit format:

| Prefix | Section in changelog |
|--------|----------------------|
| `feat:` | New Features |
| `fix:` | Bug Fixes |
| `perf:` | Performance Improvements |
| `refactor:` | Code Refactoring |
| `docs:` | Documentation |
| `chore:` | Maintenance |
| `BREAKING CHANGE:` | Breaking Changes (footer) |

## Consumer Guide

### CMake FetchContent

Pin to a specific release tag rather than a branch:

```cmake
# Good — reproducible
FetchContent_Declare(
  common_system
  GIT_REPOSITORY https://github.com/kcenon/common_system.git
  GIT_TAG        v2.0.0
)
```

Avoid floating refs such as branch names (`main`) in production or CI configurations,
because they make builds non-reproducible.

### vcpkg Registry Baseline

Pin `kcenon/vcpkg-registry` in `vcpkg-configuration.json` to an immutable commit SHA
or the `v2.0.0` registry snapshot:

```json
{
  "registries": [
    {
      "kind": "git",
      "repository": "https://github.com/kcenon/vcpkg-registry.git",
      "baseline": "<immutable-vcpkg-registry-sha>",
      "packages": ["kcenon-*"]
    }
  ]
}
```

And declare `"version-semver"` in `vcpkg.json`:

```json
{
  "name": "kcenon-common-system",
  "version-semver": "2.0.0"
}
```

## Ecosystem Compatibility Matrix

Internal dependencies must use pinned tagged versions. Branch references (`main`) are
not permitted in production builds or CI release workflows.

| Consumer | Depends on | Target Train Version |
|----------|-----------|----------------------|
| `thread_system` | `common_system` | `v2.0.0` |
| `container_system` | `common_system` | `v2.0.0` |
| `logger_system` | `common_system` | `v2.0.0` |
| `monitoring_system` | `common_system`, `thread_system` | `v2.0.0` |
| `database_system` | `common_system` | `v2.0.0` |
| `network_system` | `common_system`, `thread_system` | `v2.0.0` (`OpenSSL >= 3.5`) |
| `pacs_system` | Core 0–4 stack | `v2.0.0-rc.1` (Core `v2.0.0`) |
| `file_trans_system` | `common_system`, `thread_system`, `container_system`, `network_system` | `v2.0.0-beta.1` |
| `messaging_system` | `common_system`, `thread_system`, `container_system` | `v2.0.0-alpha.1` |
| `pacs_bridge` | Core + `messaging_system` + `pacs_system` (integrated mode) | `v2.0.0-beta.1` |
| `dicom_viewer` | `pacs_system` (+ transitive Core stack) | `v2.0.0-beta.1` |

See [docs/ECOSYSTEM_OVERVIEW.md](docs/ECOSYSTEM_OVERVIEW.md#versions) and [DEPENDENCY_MATRIX.md](DEPENDENCY_MATRIX.md) for current published registry pins and third-party dependency baselines.

## Deprecation Policy

Before removing a public symbol:

1. Mark it `[[deprecated("Use Foo instead")]]` in a MINOR release
2. Announce deprecation in the GitHub Release notes
3. Remove it in the next MAJOR release (not before)

This gives consumers at least one MINOR version cycle to migrate.

---

*Version: 2.0.0 | Updated: 2026-12-26 | Owned by: common_system (Tier 0)*
