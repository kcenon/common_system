# Versioning Policy

This document defines the semantic versioning policy, release process, and consumer
guidance for the kcenon unified_system ecosystem.

> **Maintained in**: `common_system` (Tier 0, ecosystem root)
> **Applies to**: Core 8 (`common_system`, `thread_system`, `container_system`,
> `logger_system`, `monitoring_system`, `database_system`, `network_system`,
> `pacs_system`) and companion ecosystem repositories; see
> [docs/ECOSYSTEM_OVERVIEW.md](docs/ECOSYSTEM_OVERVIEW.md) for the full 14-repository map.

## Version Format

All ecosystem libraries use [Semantic Versioning 2.0.0](https://semver.org/):

```
MAJOR.MINOR.PATCH
```

| Component | Increment when |
|-----------|----------------|
| **MAJOR** | Breaking changes to public API or ABI |
| **MINOR** | New features added in a backward-compatible manner |
| **PATCH** | Backward-compatible bug fixes |

Tag format: `v{MAJOR}.{MINOR}.{PATCH}` (e.g., `v0.1.0`, `v1.0.0`)

Pre-release versions append a hyphen suffix: `v1.0.0-rc.1`, `v1.0.0-beta.2`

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
- **C++ standard bump** — Increasing the minimum required C++ standard beyond C++20

Non-breaking changes that do **not** require a MAJOR bump:

- Adding new functions, classes, or overloads to an existing API
- Adding new CMake options with backward-compatible defaults
- Internal refactoring with no public interface change
- Deprecating (but not removing) a symbol
- Test or documentation changes

## Pre-1.0 Stability Promise

While `MAJOR == 0`, breaking changes may occur in **MINOR** releases. This reflects
the ecosystem's active development phase. Consumers pinning to a specific `v0.x.y`
tag are protected from unannounced breakage.

Once `v1.0.0` is tagged, full SemVer guarantees apply.

## v1.0 API Stability Milestone

As of v1.0.0, common_system provides stable API guarantees:

- All public headers under `include/kcenon/common/` are frozen
- CMake targets (`common_system::common_system`, `kcenon::common_system`) are stable
- `Result<T>` is the standard error handling pattern; `unwrap()` throws by design
- `typed_error_code` is the stable category-based error code type
- Downstream libraries (thread_system, container_system, etc.) may depend on this
  stable foundation for their own v1.0 releases

## Release Process

### Step 1 — Update version numbers

All three locations must agree before tagging:

| File | Location |
|------|----------|
| `CMakeLists.txt` | `project(... VERSION X.Y.Z ...)` |
| `vcpkg.json` | `"version": "X.Y.Z"` |
| Git tag | `vX.Y.Z` |

### Step 2 — Commit and push version bump

```bash
git add CMakeLists.txt vcpkg.json
git commit -m "chore(release): bump version to X.Y.Z"
git push origin main
```

### Step 3 — Create and push the tag

```bash
git tag vX.Y.Z
git push origin vX.Y.Z
```

Pushing the tag automatically triggers the `release.yml` workflow, which:

1. Validates version consistency across CMakeLists.txt, vcpkg.json, and Git tag
2. Builds and tests on Ubuntu, macOS, and Windows
3. Publishes a GitHub Release with auto-generated changelog from conventional commits

### Reusable Release Workflow

Ecosystem repositories can use the shared release workflow template instead of
maintaining their own:

```yaml
# .github/workflows/release.yml
name: Release
on:
  push:
    tags: ['v[0-9]+.[0-9]+.[0-9]+']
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

The template validates version consistency, builds on Ubuntu/macOS/Windows, runs
tests, and publishes a GitHub Release with auto-generated changelog — all controlled
by the inputs above.

### Step 4 — Verify the release

Confirm the GitHub Release is published at:
`https://github.com/kcenon/{repo}/releases/tag/vX.Y.Z`

## Changelog Generation

Release notes are generated automatically from commit messages using conventional
commit format. Use these prefixes to produce meaningful changelogs:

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
  GIT_TAG        v0.2.0
)
```

Avoid floating refs such as branch names in production or CI configurations,
because they make builds non-reproducible.

### vcpkg Overlay Port

Update your overlay port's `portfile.cmake` to reference the tagged commit:

```cmake
vcpkg_from_github(
    OUT_SOURCE_PATH SOURCE_PATH
    REPO kcenon/common_system
    REF v0.2.0
    SHA512 <sha512-of-the-tag-archive>
    HEAD_REF main
)
```

Regenerate the SHA512 hash after each version bump:

```bash
vcpkg install --overlay-ports=./overlay-ports kcenon-common-system
# Or compute manually:
curl -sL https://github.com/kcenon/common_system/archive/refs/tags/v0.2.0.tar.gz | sha512sum
```

And update `vcpkg.json`:

```json
{
  "name": "kcenon-common-system",
  "version": "0.2.0"
}
```

## Ecosystem Compatibility Matrix

Internal dependencies must use pinned tagged versions. Branch references (`main`) are
not permitted in production builds or CI release workflows.

| Consumer | Depends on | Minimum Version |
|----------|-----------|-----------------|
| thread_system | common_system | v0.2.0 |
| container_system | common_system | v0.2.0 |
| logger_system | common_system | v0.2.0 |
| monitoring_system | common_system, thread_system | v0.2.0 / v0.3.2 |
| database_system | common_system | v0.2.0 |
| network_system | common_system, thread_system | v0.2.0 / v0.3.2 |
| pacs_system | common_system, thread_system, container_system, logger_system, network_system | v0.2.0 / v0.3.2 / v0.1.0 / v0.1.3 / v0.1.1 |

See [docs/ECOSYSTEM_OVERVIEW.md](docs/ECOSYSTEM_OVERVIEW.md#versions) and `DEPENDENCY_MATRIX.md` for all 14 ecosystem repositories and current `vcpkg-registry` pins.

## Deprecation Policy

Before removing a public symbol:

1. Mark it `[[deprecated("Use Foo instead")]]` in a MINOR release
2. Announce deprecation in the GitHub Release notes
3. Remove it in the next MAJOR release (not before)

This gives consumers at least one MINOR version cycle to migrate.

---

*Version: 1.0.0 | Established: 2026-03-09 | Owned by: common_system (Tier 0)*
