---
doc_id: "COM-PROJ-010"
doc_title: "Releasing common_system"
doc_version: "1.0.0"
doc_date: "2026-04-04"
doc_status: "Released"
project: "common_system"
category: "PROJ"
---

<!-- SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
     Copyright (c) 2026, kcenon
     See the LICENSE file in the project root for full license information. -->

# Releasing common_system

> **SSOT**: This document is the single source of truth for **Releasing common_system**.

This document describes the versioning policy and release process for common_system
and the broader kcenon ecosystem.

## Semantic Versioning

This project follows [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html):

```
MAJOR.MINOR.PATCH
```

| Component | Increment When | Example |
|-----------|---------------|---------|
| **MAJOR** | Breaking API/ABI changes (removed headers, changed interfaces, incompatible Result\<T\> changes) | `0.x.y` → `1.0.0` |
| **MINOR** | Backward-compatible additions (new headers, new interfaces, new Result methods) | `0.1.y` → `0.2.0` |
| **PATCH** | Backward-compatible bug fixes (compile fixes, doc corrections, test improvements) | `0.1.0` → `0.1.1` |

> **Note:** While `MAJOR` is `0`, the API is considered unstable. Minor version bumps
> may include breaking changes during the `0.x` development phase.

## Version Sources

All version numbers **must** be consistent across these files, with root `VERSION` as the single source of truth (SSOT):

| File | Field | Format | Example |
|------|-------|--------|---------|
| `VERSION` | Single-line root file | 3-part SemVer (with optional `-pre`) | `2.0.0` |
| `CMakeLists.txt` | Reads `VERSION` and strips `[-+].*$` before `project(... VERSION ...)` | Variable `${PROJECT_VERSION}` | `VERSION ${PROJECT_VERSION}` |
| `vcpkg.json` | `"version-semver": "x.y.z"` | 3-part SemVer (with optional `-pre`) | `"version-semver": "2.0.0"` |
| `Doxyfile` | `PROJECT_NUMBER` | `"x.y.z"` or `@PROJECT_VERSION@` | `"2.0.0"` |
| Git tag | `vx.y.z` | `v`-prefixed SemVer | `v2.0.0` |

The `abi_version.h.in` template automatically picks up `PROJECT_VERSION_MAJOR`,
`PROJECT_VERSION_MINOR`, and `PROJECT_VERSION_PATCH` from CMake — no manual
update needed.

## Release Process

### 1. Prepare the Release

```bash
# Ensure develop/main are synchronized per Decision D2
git checkout develop && git pull --ff-only origin develop

# Verify version consistency
python3 scripts/check_version_consistency.py --root . --require-semver-key --require-changelog
```

### 2. Update Version Numbers

When bumping the version, update `VERSION`, `vcpkg.json`, and `Doxyfile`:

```bash
# Example: bumping to 2.0.0

# VERSION:   2.0.0
# vcpkg.json: "version-semver": "2.0.0", "port-version": 0
# Doxyfile:  PROJECT_NUMBER = "2.0.0"
```

### 3. Update CHANGELOG.md

Move items from `[Unreleased]` to a versioned section:

```markdown
## [2.0.0] - 2026-12-26

### Added
- ...

### Changed
- ...
```

### 4. Merge Release Preparation via Pull Request

Never push directly to protected `main` or `develop`. Open a release-merge PR
(`develop` -> `main` using a merge commit per Decision D2, or a release-prep PR
for version/CHANGELOG updates) and wait for all required CI gates to pass.

### 5. Create and Verify an SSH-Signed Annotated Tag (Decision D4)

All ecosystem release tags (`refs/tags/v*`) must be **SSH-signed annotated tags**
and protected against deletion or movement by the repository `Protect release tags`
ruleset.

```bash
# One-time signing configuration (ed25519 signing key registered on GitHub as a Signing Key)
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/kcenon_signing_ed25519.pub
git config --global tag.gpgSign true

# Create signed annotated tag on the verified release-merge HEAD of main
git checkout main && git pull --ff-only origin main
git tag -s -a v2.0.0 -m "Release v2.0.0"

# Verify signature locally before pushing (requires allowed_signers entry)
git verify-tag v2.0.0

# Push tag
git push origin v2.0.0
```

#### Public-Key Verification and Key Backup

1. **Public-key verification:** Consumers verify signed tags by registering the
   maintainer's GitHub signing public key in an SSH `allowed_signers` file
   (`git config gpg.ssh.allowedSignersFile ~/.config/git/allowed_signers` with
   `kcenon@naver.com namespaces="git" ssh-ed25519 <PUBKEY>`) and running
   `git verify-tag vX.Y.Z` (or checking the **Verified** badge on GitHub).
2. **Key backup and rotation:** Store the encrypted private signing key in an
   offline password manager / encrypted hardware backup separate from the
   workstation. Never reuse an authentication-only key without passphrase
   protection; on rotation, keep the previous public key in `allowed_signers`
   with `valid-before` so historical tags remain verifiable.
3. **Tag protection:** Every release repository enforces a `Protect release tags`
   GitHub tag ruleset covering `refs/tags/v*` with `deletion` and `update`
   blocked (no bypass actors).

### 6. Create GitHub Release

```bash
gh release create v0.2.0 \
  --title "v0.2.0" \
  --generate-notes
```

### 7. vcpkg Registry Sync (Automated)

Publishing a GitHub Release triggers automatic propagation of the new version to
`kcenon/vcpkg-registry`. No manual hash editing is required.

| Step | Workflow | Source |
|------|----------|--------|
| Trigger on `release: published` | `on-release-sync-registry.yml` | `.github/workflows/on-release-sync-registry.yml` |
| Compute SHA512, update port, open PR | `sync-vcpkg-registry.yml` (reusable) | `.github/workflows/sync-vcpkg-registry.yml` |

What the reusable workflow does:

1. Downloads the release tarball from `https://github.com/kcenon/common_system/archive/refs/tags/vX.Y.Z.tar.gz`
2. Computes SHA512 via `sha512sum`
3. Updates `vcpkg-ports/kcenon-common-system/portfile.cmake` with the new hash and
   `vcpkg-ports/kcenon-common-system/vcpkg.json` with the new version
4. Verifies the port installs via `vcpkg install` using overlay-ports (dry-run gate)
5. Opens an auto-generated PR against `kcenon/vcpkg-registry` with the updated
   port files and `versions/k-/kcenon-common-system.json` / `versions/baseline.json`
   entries

**Prerequisites (one-time setup):**

- `VCPKG_REGISTRY_PAT` organization secret — PAT with write access to `kcenon/vcpkg-registry`
- `vcpkg-ports/kcenon-common-system/portfile.cmake` must keep `REF "v${VERSION}"`
  so the sync workflow does not need to patch the tag pattern

**Verifying a release sync:**

```bash
# After `gh release create`, check that the sync workflow succeeded
gh run list --repo kcenon/common_system \
  --workflow on-release-sync-registry.yml --limit 3

# Check that a PR was opened on the registry
gh pr list --repo kcenon/vcpkg-registry --search "kcenon-common-system v0.2.0"
```

If the sync workflow fails, re-run it from the Actions tab — it is idempotent
and will overwrite the in-flight `auto/kcenon-common-system-<version>` branch.

### Reused by Downstream Ecosystem Repos

The `sync-vcpkg-registry.yml` workflow is reusable. Ecosystem repositories
(e.g. `thread_system`, `logger_system`) invoke it by adding their own
`on-release-sync-registry.yml` that calls:

```yaml
uses: kcenon/common_system/.github/workflows/sync-vcpkg-registry.yml@main
with:
  port-name: kcenon-<system-name>
  version: ${{ github.event.release.tag_name }}
secrets:
  REGISTRY_PAT: ${{ secrets.VCPKG_REGISTRY_PAT }}
```

This keeps the SHA512 automation logic in one place for the whole ecosystem.

## Downstream Dependency Pinning

Ecosystem projects should reference specific tags instead of `main`:

### CMake FetchContent

```cmake
FetchContent_Declare(
  common_system
  GIT_REPOSITORY https://github.com/kcenon/common_system.git
  GIT_TAG        v0.1.0   # Pin to specific version
)
```

### CMake find_package

```cmake
find_package(common_system 0.1.0 REQUIRED)
```

### vcpkg

Reference via vcpkg registry with version constraints.

## ABI Compatibility

The `abi_version.h` header provides compile-time and link-time ABI checks:

- **Compile-time**: `abi_checker<ExpectedVersion>` triggers `static_assert` on mismatch
- **Link-time**: Version-specific symbols cause linker errors on mismatch
- **Runtime**: `check_abi_version()` and `is_compatible()` for dynamic checking

When making a release, consider whether the ABI has changed:

| Change Type | ABI Impact | Version Bump |
|-------------|-----------|-------------|
| New header/class added | Compatible | MINOR |
| New method on existing class | Compatible (header-only) | MINOR |
| Changed method signature | **Breaking** | MAJOR |
| Removed public header | **Breaking** | MAJOR |
| Bug fix in template logic | Compatible | PATCH |

## Ecosystem Projects

The following projects depend on common_system and should be updated
when a new version is released:

| Project | Repository |
|---------|-----------|
| thread_system | `kcenon/thread_system` |
| logger_system | `kcenon/logger_system` |
| network_system | `kcenon/network_system` |
| monitoring_system | `kcenon/monitoring_system` |
| database_system | `kcenon/database_system` |
| container_system | `kcenon/container_system` |
| messaging_system | `kcenon/messaging_system` |
