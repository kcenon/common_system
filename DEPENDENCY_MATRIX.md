# Ecosystem Dependency Version Matrix

Centralized tracking of all third-party dependency versions across the kcenon ecosystem.
This document serves as the single source of truth for dependency version management,
SOUP (Software of Unknown Provenance) traceability, and license compliance.

> **Maintained in**: common_system (Tier 0, ecosystem root)
> **Related**: [SOUP-LIST.md](./docs/SOUP-LIST.md) | [LICENSE-THIRD-PARTY](./LICENSE-THIRD-PARTY)

## Version Override Matrix

Pinned versions from each system's `vcpkg.json` overrides. Dash (—) means the system
does not use that dependency.

| Dependency | License | common | thread | logger | container | monitoring | database | network | Ecosystem Standard |
|-----------|---------|:------:|:------:|:------:|:---------:|:----------:|:--------:|:-------:|:------------------:|
| GTest | BSD-3-Clause | 1.17.0 | 1.17.0 | 1.17.0 | 1.17.0 | 1.17.0 | 1.17.0 | 1.17.0 | **1.17.0** |
| Benchmark | Apache-2.0 | 1.9.5 | 1.9.5 | 1.9.5 | 1.9.5 | — | 1.9.5 | 1.9.5 | **1.9.5** |
| ASIO | BSL-1.0 | — | — | — | — | — | — *(removed on main)* | — *(Zero-Asio on main; 1.30.2 in v0.1.1 port)* | **Removed in Core** *(Crow-only in pacs/viewer)* |
| OpenSSL | Apache-2.0 | — | — | 3.4.1 | — | — | 3.4.1 | 3.5+ / 4.x *(Zero-Asio main; 3.4.1 in v0.1.1 port)* | **3.5 LTS+** (`network` main) / **3.4.1** (legacy overrides) |
| zlib | zlib | — | — | — | — | — | — | — *(removed in Zero-Asio main; 1.3.1 in v0.1.1 port)* | **Removed from `network_system` main** |
| LZ4 | BSD-2-Clause | — | — | — | — | — | — | — *(removed on main)* | **1.9.4** (`file_trans_system`) |
| spdlog | MIT | — | 1.15.3 | 1.15.3 | — | — | 1.15.3 | — | **1.15.3** |
| gRPC | Apache-2.0 | — | — | 1.60.0 | — | 1.60.0 | — | — | **1.60.0** |
| Protobuf | BSD-3-Clause | — | — | 4.25.1 | — | 4.25.1 | — | — | **4.25.1** |
| OTel C++ | Apache-2.0 | — | — | 1.18.0 | — | — | — | — | **1.18.0** |
| libiconv | LGPL-2.1 | — | 1.17 | — | — | — | — | — | **1.17** (dynamic linking) |
| libpqxx | BSD-3-Clause | — | — | — | — | — | 7.9.2 | — | **7.9.2** |
| libpq | PostgreSQL | — | — | — | — | — | 16.2 | — | **16.2** |
| sqlite3 | Public Domain | — | — | — | — | — | 3.45.3 | — | **3.45.3** |
| mongo-cxx-driver | Apache-2.0 | — | — | — | — | — | 3.10.1 | — | **3.10.1** (experimental) |
| hiredis | BSD-3-Clause | — | — | — | — | — | 1.2.0 | — | **1.2.0** (experimental) |

## Minimum Version Constraints

Version requirements from `vcpkg.json` dependencies and `CMakeLists.txt` find_package calls.

| Dependency | common | thread | logger | container | monitoring | database | network |
|-----------|:------:|:------:|:------:|:---------:|:----------:|:--------:|:-------:|
| CMake | >= 3.20 (3.28 modules) | >= 3.20 | >= 3.20 | >= 3.20 | >= 3.20 | >= 3.20 | >= 3.24 |
| C++ Standard | C++20 | C++20 | C++20 | C++20 | C++20 | C++20 | C++20 |
| ASIO | — | — | — | — | — | — *(removed)* | — *(Zero-Asio main)* |
| OpenSSL | — | — | >= 3.0 | — | — | >= 3.0.0 | >= 3.5 LTS / 4.x |
| GTest | >= 1.14.0 | — | — | — | — | — | — |
| Benchmark | — | >= 1.8.0 | — | — | — | — | — |
| gRPC | — | — | >= 1.51.1 | — | >= 1.51.1 | — | — |
| Protobuf | — | — | >= 3.21.0 | — | >= 3.21.0 | — | — |
| OTel C++ | — | — | >= 1.14.0 | — | — | — | — |
| spdlog | — | >= 1.12.0 | >= 1.13.0 | — | — | — | — |
| zlib | — | — | — | — | — | — | >= 1.3 |
| sqlite3 | — | — | — | — | — | >= 3.45.0 | — |
| mongo-cxx-driver | — | — | — | — | — | >= 3.8.0 | — |
| hiredis | — | — | — | — | — | >= 1.2.0 | — |

## Dependency Type Classification

How each dependency is used across the ecosystem.

| Dependency | Type | Systems Using |
|-----------|------|---------------|
| GTest | Test | All 7 systems |
| Benchmark | Test | common, thread, logger, container, database, network |
| ASIO | Legacy/REST | `pacs_system`, `dicom_viewer` (Crow REST API only) and published v0.1.1 vcpkg ports; removed from `network_system` & `database_system` `main` |
| OpenSSL | Core/Optional | `network_system` (optional TLS, default ON); `logger_system`, `database_system`, `file_trans_system`, `pacs_system`, `pacs_bridge` |
| zlib | Optional | `dicom_viewer` / `pacs_system` codecs; removed from `network_system` Zero-Asio `main` |
| LZ4 | Optional | `file_trans_system` (chunk compression) |
| spdlog | Optional | thread, logger, database |
| gRPC | Optional | logger (OTLP), container, monitoring |
| Protobuf | Optional | logger (OTLP), container, monitoring |
| OTel C++ | Optional | logger |
| libiconv | Optional | thread (non-Windows only) |
| libpqxx | Optional | database (PostgreSQL backend) |
| libpq | Optional | database (PostgreSQL backend) |
| sqlite3 | Optional | database (SQLite backend) |
| libmariadb | Optional | database (MySQL backend) |
| mongo-cxx-driver | Optional | database (MongoDB backend, experimental) |
| hiredis | Optional | database (Redis backend, experimental) |

## LGPL-2.1 Compliance Requirements

These dependencies require **dynamic linking** to maintain Apache-2.0 WITH LLVM-exception license compatibility.

| Dependency | Version | System | Enforcement Mechanism |
|-----------|---------|--------|----------------------|
| libiconv | 1.17 | thread_system | vcpkg triplet (shared library) |
| libmariadb | 3.x | database_system | vcpkg triplet overlay + CMake TYPE check + CI verification |

## Known Version Discrepancies

Issues identified during SBOM analysis that require resolution.

| Issue | Details | Tracking |
|-------|---------|----------|
| gRPC not pinned in container_system | container_system uses gRPC but has no version override | [container_system#389](https://github.com/kcenon/container_system/issues/389) |
| gRPC minimum differs in network_system | network_system requires >= 1.50.0, ecosystem standard is 1.51.1 | [network_system#792](https://github.com/kcenon/network_system/issues/792) |
| ASIO minimum differs in database_system | database_system requires >= 1.29.0, override is 1.30.2 | [database_system#400](https://github.com/kcenon/database_system/issues/400) |
| OpenSSL minimum differs in database_system | database_system requires >= 3.0.0, ecosystem standard is 3.3.0 | [database_system#402](https://github.com/kcenon/database_system/issues/402) |
| fmt removed from ecosystem | All systems migrated to C++20 std::format | Completed: [#406](https://github.com/kcenon/common_system/issues/406) |
| vcpkg baseline differs in thread_system | thread_system uses different vcpkg-configuration.json baseline | — |

## Ecosystem Internal Dependencies

Tier-based dependency graph of all 14 kcenon ecosystem repositories. See [docs/ECOSYSTEM_OVERVIEW.md](./docs/ECOSYSTEM_OVERVIEW.md) for full details and lifecycle status.

```
Tier 0: common_system           (no ecosystem or third-party production deps)
   |
Tier 1: thread_system           -> common_system
         container_system        -> common_system
   |
Tier 2: logger_system           -> common_system (+ optional thread_system)
   |
Tier 3: monitoring_system       -> common_system, thread_system (+ optional logger_system, network_system)
         database_system        -> common_system (+ optional thread, container, logger, monitoring)
   |
Tier 4: network_system          -> common_system, thread_system (Zero-Asio; optional OpenSSL 3.5+/4.x)
   |
Tier 5: messaging_system        -> common_system, thread_system, container_system (+ optional network, logger, monitoring, database) [experimental]
         file_trans_system      -> common_system, thread_system, container_system, network_system (+ optional logger_system)
         pacs_system            -> common_system, thread_system, container_system, logger_system, network_system (+ optional database, monitoring)
   |
Tier 6: pacs_bridge             -> standalone default; integrated mode: Core + messaging_system + pacs_system
         dicom_viewer           -> pacs_system (+ transitive Core stack)

Infra:  vcpkg-registry          -> public vcpkg custom registry hosting Core 8 packages
         dcmtk-docker           -> standalone Docker DCMTK PACS test peer
```

## vcpkg Baseline Tracking

| System | Baseline Hash | Registry |
|--------|-------------|----------|
| common_system | `d90a9b159c08169f39adcd1b0f1ac0ca12c4b96c` | builtin |
| thread_system | `d90a9b159c08169f39adcd1b0f1ac0ca12c4b96c` | builtin |
| logger_system | `d90a9b159c08169f39adcd1b0f1ac0ca12c4b96c` | builtin |
| container_system | `d90a9b159c08169f39adcd1b0f1ac0ca12c4b96c` | builtin |
| monitoring_system | `d90a9b159c08169f39adcd1b0f1ac0ca12c4b96c` | builtin |
| database_system | `d90a9b159c08169f39adcd1b0f1ac0ca12c4b96c` | builtin |
| network_system | `d90a9b159c08169f39adcd1b0f1ac0ca12c4b96c` | builtin |
| pacs_system | `33f8517b96502c15c69b22512bbd7797195f24fc` | builtin |

> **Note**: Core 7 systems share the `d90a9b15...` builtin baseline, while `pacs_system` uses `33f8517b...` for newer OpenJPH port support.

## License Compatibility Summary

All dependencies are compatible with the project's Apache-2.0 WITH LLVM-exception license.

| License | Dependencies | Compatible | Notes |
|---------|-------------|:----------:|-------|
| BSD-3-Clause | GTest, Protobuf, libpqxx, hiredis | Yes | Same license family |
| MIT | spdlog, yaml-cpp | Yes | Permissive |
| Apache-2.0 | Benchmark, OpenSSL, gRPC, OTel C++, mongo-cxx-driver | Yes | Patent clause applies |
| BSL-1.0 | ASIO | Yes | Boost Software License |
| zlib | zlib | Yes | Permissive |
| BSD-2-Clause | LZ4 | Yes | Permissive |
| LGPL-2.1 | libiconv, libmariadb | Conditional | **Must use dynamic linking** |
| Public Domain | sqlite3 | Yes | No restrictions |
| PostgreSQL | libpq | Yes | BSD-family |

## Internal Ecosystem Version Pinning

Pinned versions of internal ecosystem libraries used by downstream consumers.
All references must use tagged versions — never `main` branch. See [VERSIONING.md](./VERSIONING.md).

| Library | Status | Source (`main`) | Latest Release Tag | `vcpkg-registry` (`d7581bc0ca`) |
|---------|--------|-----------------|--------------------|---------------------------------|
| common_system | `active` | `1.0.0` *(untagged)* | `v0.2.0` | `0.2.0#3` |
| thread_system | `active` | `1.0.0` | `v1.0.0` | `0.3.2#3` |
| container_system | `active` | `1.0.0` | `v1.0.0` | `1.0.0#1` |
| logger_system | `active` | `1.0.0` *(untagged)* | `v0.1.3` | `0.1.3#10` |
| monitoring_system | `active` | `1.0.0` *(untagged)* | `v0.1.0` | `0.1.0#8` |
| database_system | `active` | `2.0.0` *(untagged)* | `v1.0.0` | `0.1.1#4` |
| network_system | `active` | `1.0.0` *(untagged, Zero-Asio)* | `v0.1.1` | `0.1.1#10` |
| messaging_system | `experimental` | `1.0.0` *(untagged)* | *(none)* | *(not published)* |
| file_trans_system | `active` | `0.2.0.0` *(untagged)* | *(none)* | *(not published)* |
| pacs_system | `active` | `0.1.0` | `v0.1.0` | `0.1.0#12` |
| pacs_bridge | `active` | `0.2.0.0` *(untagged)* | *(none)* | *(not published)* |
| dicom_viewer | `active` | `0.3.0` *(untagged)* | *(none)* | *(not published)* |
| dcmtk-docker | `active` | `0.3.0` | `v0.3.0` | *(Docker image)* |

> Update this table after each tagged release per [VERSIONING.md § Ecosystem Compatibility Matrix](./VERSIONING.md) and [docs/ECOSYSTEM_OVERVIEW.md](./docs/ECOSYSTEM_OVERVIEW.md).
> Tracking issue: [#401](https://github.com/kcenon/common_system/issues/401)
> Verified against GitHub releases/tags and `kcenon/vcpkg-registry` (`d7581bc0ca`) on 2026-12-16.

## Maintenance

This matrix should be updated when:
- A dependency version is added, changed, or removed in any system's `vcpkg.json`
- A new system is added to the ecosystem
- A version discrepancy is resolved
- An internal ecosystem library publishes a new tagged release

---

*Part of the SBOM improvement initiative: [common_system#390](https://github.com/kcenon/common_system/issues/390)*
*Generated from SBOM analysis on 2026-06-13; reflects current vcpkg.json overrides + git tags.*
