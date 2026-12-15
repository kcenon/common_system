# kcenon Ecosystem Overview

Single source of truth for the **14-repository kcenon C++20 ecosystem** — tier hierarchy, dependency graph, lifecycle status, documentation links, and `kcenon/vcpkg-registry` baseline.

> **Maintained in:** `common_system` (Tier 0, ecosystem foundation)  
> **Last verified:** 2026-12-14 against repository `CMakeLists.txt`, `vcpkg.json`, GitHub releases/tags, and `kcenon/vcpkg-registry` (`6ad6c4bb7d`).

## Tier Hierarchy & System Map

Higher tiers depend only on lower tiers; lower tiers never depend on higher tiers.

```
Tier 0 — Foundation
└── common_system           Interfaces (Result<T>, IExecutor, ILogger, IMonitor), DI, event bus, resilience

Tier 1 — Core
├── thread_system           Thread pools, DAG scheduling, lock-free queues, hazard pointers
└── container_system        Type-safe value containers and serialization (Binary, JSON, XML, MessagePack)

Tier 2 — Logging
└── logger_system           Async logging framework with pluggable writers, formatting, and encryption

Tier 3 — Observability & Data
├── monitoring_system       Performance metrics, distributed tracing, and health monitoring
└── database_system         Unified DAL (PostgreSQL, MySQL, SQLite, MongoDB, Redis), ORM, connection pooling

Tier 4 — Networking
└── network_system          Zero-Asio C++20 async networking (kqueue/epoll/IOCP + OpenSSL 3.5+/4.x:
                            TCP/TLS/mTLS, UDP/DTLS, QUIC, HTTP/1.1–3, WebSocket, gRPC)

Tier 5 — Domain Services & Messaging
├── messaging_system        [experimental] Pub/sub, request/reply, event streaming, message pipelines
├── file_trans_system       Chunk-based streaming file transfer with LZ4 compression & AES-256-GCM
└── pacs_system             Native C++20 DICOM PACS (DIMSE, DICOMweb, codecs, storage, IHE)

Tier 6 — Medical Applications & Bridges
├── pacs_bridge             HIS/RIS integration gateway (HL7 v2.x MLLP / FHIR R4 to DICOM MWL/MPPS)
└── dicom_viewer            Headless DICOM server + web viewer (3D volume rendering, MPR, PACS integration)

Supporting Infrastructure
├── vcpkg-registry          Public vcpkg custom registry hosting the Core 8 C++20 packages
└── dcmtk-docker            Dockerized DCMTK PACS integration test peer (C-ECHO/STORE/FIND/MOVE/MWL)
```

## Dependency Graph

Solid arrows indicate required ecosystem dependencies; dashed arrows indicate optional or integration-mode dependencies.

```mermaid
graph TD
    common["Tier 0: common_system"]
    thread["Tier 1: thread_system"]
    container["Tier 1: container_system"]
    logger["Tier 2: logger_system"]
    monitoring["Tier 3: monitoring_system"]
    database["Tier 3: database_system"]
    network["Tier 4: network_system (Zero-Asio)"]
    messaging["Tier 5: messaging_system (experimental)"]
    file_trans["Tier 5: file_trans_system"]
    pacs["Tier 5: pacs_system"]
    bridge["Tier 6: pacs_bridge"]
    viewer["Tier 6: dicom_viewer"]

    thread --> common
    container --> common
    logger --> common
    logger -.-> thread
    monitoring --> common
    monitoring --> thread
    monitoring -.-> logger
    monitoring -.-> network
    database --> common
    database -.-> thread
    database -.-> container
    database -.-> logger
    database -.-> monitoring
    network --> common
    network --> thread
    messaging --> common
    messaging --> thread
    messaging --> container
    messaging -.-> network
    messaging -.-> logger
    messaging -.-> monitoring
    messaging -.-> database
    file_trans --> common
    file_trans --> thread
    file_trans --> container
    file_trans --> network
    file_trans -.-> logger
    pacs --> common
    pacs --> thread
    pacs --> container
    pacs --> logger
    pacs --> network
    pacs -.-> database
    pacs -.-> monitoring
    bridge -.-> pacs
    bridge -.-> messaging
    bridge -.-> network
    viewer --> pacs
```

> **Note on `network_system`:** As of the v1.0.0 Zero-Asio architecture, `network_system` depends only on `common_system` and `thread_system` (plus OpenSSL 3.5 LTS / 4.x when TLS is enabled). It does **not** depend on `container_system` or standalone Asio.

## Which System Do I Need?

| Use Case | Start Here | Typical Companion Systems |
|----------|-----------|---------------------------|
| Common interfaces & `Result<T>` | `common_system` | *(none)* |
| Thread pool / async scheduling | `thread_system` | `common_system` |
| Type-safe data serialization | `container_system` | `common_system` |
| Structured async logging | `logger_system` | `common_system`, optional `thread_system` |
| Metrics, tracing & health checks | `monitoring_system` | `common_system`, `thread_system`, optional `logger_system` |
| Multi-backend database access | `database_system` | `common_system`, optional `thread_system` / `container_system` |
| Zero-Asio networking (TCP/TLS/HTTP/QUIC/gRPC) | `network_system` | `common_system`, `thread_system` |
| Pub/sub & event pipelines *(experimental)* | `messaging_system` | `common_system`, `thread_system`, `container_system`, `network_system` |
| High-throughput chunked file transfer | `file_trans_system` | `common_system`, `thread_system`, `container_system`, `network_system` |
| DICOM PACS server / client | `pacs_system` | Core Tier 0–4 stack + optional `database_system` / `monitoring_system` |
| HIS/RIS HL7 v2 / FHIR R4 gateway | `pacs_bridge` | Standalone by default, or integrated with `pacs_system` & `network_system` |
| Medical DICOM visualization & MPR/3D | `dicom_viewer` | `pacs_system` (and transitive Core stack) |
| PACS integration test peer (Docker) | `dcmtk-docker` | Used alongside `pacs_system`, `pacs_bridge`, and `dicom_viewer` |

## Documentation Links & Lifecycle Status

| Tier | Repository | Status | API Docs / Site | Repository |
|------|------------|--------|-----------------|------------|
| 0 | `common_system` | `active` | https://kcenon.github.io/common_system/ | https://github.com/kcenon/common_system |
| 1 | `thread_system` | `active` | https://kcenon.github.io/thread_system/ | https://github.com/kcenon/thread_system |
| 1 | `container_system` | `active` | https://kcenon.github.io/container_system/ | https://github.com/kcenon/container_system |
| 2 | `logger_system` | `active` | https://kcenon.github.io/logger_system/ | https://github.com/kcenon/logger_system |
| 3 | `monitoring_system` | `active` | https://kcenon.github.io/monitoring_system/ | https://github.com/kcenon/monitoring_system |
| 3 | `database_system` | `active` | https://kcenon.github.io/database_system/ | https://github.com/kcenon/database_system |
| 4 | `network_system` | `active` | https://kcenon.github.io/network_system/ | https://github.com/kcenon/network_system |
| 5 | `messaging_system` | `experimental` | *(README / `docs/`)* | https://github.com/kcenon/messaging_system |
| 5 | `file_trans_system` | `active` | *(README / `docs/`)* | https://github.com/kcenon/file_trans_system |
| 5 | `pacs_system` | `active` | https://kcenon.github.io/pacs_system/ | https://github.com/kcenon/pacs_system |
| 6 | `pacs_bridge` | `active` | *(README / `docs/`)* | https://github.com/kcenon/pacs_bridge |
| 6 | `dicom_viewer` | `active` | https://kcenon.github.io/dicom_viewer/ | https://github.com/kcenon/dicom_viewer |
| Infra | `vcpkg-registry` | `active` | *(README / `docs/`)* | https://github.com/kcenon/vcpkg-registry |
| Infra | `dcmtk-docker` | `active` | *(README / `docs/`)* | https://github.com/kcenon/dcmtk-docker |

## Versions

The Core 8 C++20 libraries are packaged through [`kcenon/vcpkg-registry`](https://github.com/kcenon/vcpkg-registry). Higher-level outer repositories (`messaging_system`, `file_trans_system`, `pacs_bridge`, `dicom_viewer`) are not yet published in `vcpkg-registry` and are consumed via CMake / `FetchContent`.

### Version matrix

| Tier | Repository | Source Version (`main`) | Latest Git Tag | `vcpkg-registry` Port (`6ad6c4bb7d`) | Required Ecosystem Deps (Source) |
|------|------------|-------------------------|----------------|--------------------------------------|----------------------------------|
| 0 | `common_system` | `1.0.0` *(untagged)* | `v0.2.0` | `kcenon-common-system` `0.2.0#3` | — |
| 1 | `thread_system` | `1.0.0` | `v1.0.0` | `kcenon-thread-system` `0.3.2#3` | `common_system` |
| 1 | `container_system` | `1.0.0` | `v1.0.0` | `kcenon-container-system` `1.0.0#1` | `common_system` |
| 2 | `logger_system` | `1.0.0` *(untagged)* | `v0.1.3` | `kcenon-logger-system` `0.1.3#10` | `common_system` |
| 3 | `monitoring_system` | `1.0.0` *(untagged)* | `v0.1.0` | `kcenon-monitoring-system` `0.1.0#8` | `common_system`, `thread_system` |
| 3 | `database_system` | `1.0.0` *(2.0.0 planned)* | `v1.0.0` | `kcenon-database-system` `0.1.1#4` | `common_system` |
| 4 | `network_system` | `1.0.0` *(untagged, Zero-Asio)* | `v0.1.1` | `kcenon-network-system` `0.1.1#10` | `common_system`, `thread_system` |
| 5 | `messaging_system` | `1.0.0` *(untagged)* | *(none)* | *(not published)* | `common_system`, `thread_system`, `container_system` |
| 5 | `file_trans_system` | `0.2.0.0` *(untagged)* | *(none)* | *(not published)* | `common_system`, `thread_system`, `container_system`, `network_system` |
| 5 | `pacs_system` | `0.1.0` | `v0.1.0` | `kcenon-pacs-system` `0.1.0#11` | `common_system`, `thread_system`, `container_system`, `logger_system`, `network_system` |
| 6 | `pacs_bridge` | `0.2.0.0` *(untagged)* | *(none)* | *(not published)* | Standalone default; integrated: Core + `messaging_system` + `pacs_system` |
| 6 | `dicom_viewer` | `0.3.0` *(untagged)* | *(none)* | *(not published)* | `pacs_system` *(and transitive Core stack)* |
| Infra | `dcmtk-docker` | `0.3.0` | `v0.3.0` | *(Docker image)* | — |

> **Registry vs. `main` source note:** Several Core repositories have advanced on `main` (including the `network_system` v1.0.0 Zero-Asio rewrite and `database_system` Asio removal) ahead of the currently published `kcenon/vcpkg-registry` ports (`v0.1.x`–`v1.0.0`). See [`versions/baseline.json`](https://github.com/kcenon/vcpkg-registry/blob/main/versions/baseline.json) for the authoritative registry baseline.

### Baseline SHA

Pin the registry to commit [`6ad6c4bb7d`](https://github.com/kcenon/vcpkg-registry/commit/6ad6c4bb7dcd0007036c9569ad92c80f82b161c5) (2026-10-05) for the published Core 8 port versions above. Newer SHAs may bump port versions — audit the delta before advancing.

### Reproducing the ecosystem baseline

Add the registry and pin it in your `vcpkg-configuration.json`:

```json
{
  "default-registry": {
    "kind": "git",
    "repository": "https://github.com/microsoft/vcpkg",
    "baseline": "<your chosen vcpkg baseline>"
  },
  "registries": [
    {
      "kind": "git",
      "repository": "https://github.com/kcenon/vcpkg-registry",
      "baseline": "6ad6c4bb7dcd0007036c9569ad92c80f82b161c5",
      "packages": [
        "kcenon-*"
      ]
    }
  ]
}
```

Then depend on the ports you need from `vcpkg.json`:

```json
{
  "name": "my-app",
  "version": "0.1.0",
  "dependencies": [
    "kcenon-common-system",
    "kcenon-logger-system"
  ]
}
```

vcpkg resolves the full transitive dependency closure using the pinned baseline.

### How versions advance

New port versions land via [`kcenon/vcpkg-registry`](https://github.com/kcenon/vcpkg-registry):

- Each upstream repository's `release.yml` workflow builds and validates tagged releases.
- The `sync-vcpkg-registry.yml` workflow publishes port updates, updates `versions/baseline.json`, and advances the registry HEAD.

Consumers who pin a baseline SHA keep reproducible builds until they explicitly advance the baseline in `vcpkg-configuration.json`.

See also: [Architecture Guide](ARCHITECTURE.md), [Dependency Version Matrix](../DEPENDENCY_MATRIX.md), [vcpkg Deployment Guide](../VCPKG_DEPLOYMENT.md), and [Versioning Policy](../VERSIONING.md).
