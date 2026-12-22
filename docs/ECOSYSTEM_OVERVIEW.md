---
doc_id: "COM-ARCH-007"
doc_title: "kcenon Ecosystem Overview"
doc_version: "2.0.0"
doc_date: "2026-12-22"
doc_status: "Released"
project: "common_system"
category: "ARCH"
---

# kcenon Ecosystem Overview

Single source of truth for the **14-repository kcenon ecosystem** -- tier hierarchy, dependency graph, lifecycle status, documentation links, and `kcenon/vcpkg-registry` baseline.

> **Maintained in:** `common_system` (Tier 0, ecosystem foundation)  
> **Last verified:** 2026-12-22 against repository `CMakeLists.txt`, `vcpkg.json`, GitHub releases/tags, and `kcenon/vcpkg-registry` (`b864873e5f`).

## Tier Hierarchy & System Map

Higher tiers depend only on lower tiers; lower tiers never depend on higher tiers.

```
Tier 0 -- Foundation
└── common_system           C++20: Interfaces (Result<T>, IExecutor, ILogger, IMonitor), DI, event bus, resilience

Tier 1 -- Core
├── thread_system           C++20: Thread pools, DAG scheduling, segmented MPMC queues, hazard pointers
└── container_system        C++20: Type-safe value containers and serialization (Binary, JSON, XML, MessagePack)

Tier 2 -- Logging
└── logger_system           C++20: Async logging framework with rotating/encrypted sinks and OTLP export

Tier 3 -- Observability & Data
├── monitoring_system       C++20: metric_factory, TLS buffers, distributed tracing, and health monitoring
└── database_system         C++20: Unified DAL (PostgreSQL, SQLite, MongoDB, Redis), ORM, connection_pool

Tier 4 -- Networking
└── network_system          C++20: Zero-Asio async networking (kqueue/epoll/IOCP + OpenSSL 3.5+/4.x:
                            TCP/TLS/mTLS, UDP/DTLS, QUIC, HTTP/1.1-3, WebSocket, gRPC)

Tier 5 -- Domain Services & Messaging
├── messaging_system        C++20 [experimental]: Pub/sub, task queues, topic routing (common_system::ILogger DI)
├── file_trans_system       C++20: Chunk-based streaming file transfer with LZ4 compression & AES-256-GCM
└── pacs_system             C++20: Native DICOM PACS (DIMSE, DICOMweb, codecs, WAL storage, IHE XDS)

Tier 6 -- Medical Applications & Bridges
├── pacs_bridge             C++23: HIS/RIS integration gateway (HL7 v2.x MLLP / FHIR R4 Subscription to MWL/MPPS)
└── dicom_viewer            C++23: Headless Crow REST/WS server + React 18 DICOM/3D web viewer

Supporting Infrastructure
├── vcpkg-registry          Public vcpkg custom registry hosting the Core 8 C++20 packages
└── dcmtk-docker            Dockerized Debian trixie + DCMTK 3.6.9 5-service PACS test peer
```

## Dependency Graph

Generated directly from [`tools/diagram-gen/ecosystem-topology.json`](../tools/diagram-gen/ecosystem-topology.json). Solid lines indicate required ecosystem dependencies; dashed lines indicate optional, integrated-mode, or test-peer dependencies.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/diagrams/ecosystem-topology-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/diagrams/ecosystem-topology.svg">
  <img src="./assets/diagrams/ecosystem-topology.svg" alt="kcenon 14-repository ecosystem topology across Tiers 0 to 6 and infrastructure">
</picture>

> **Notes:**
> - `network_system` v1.0.0 Zero-Asio depends only on `common_system` and `thread_system` (plus OpenSSL `>= 3.5` when TLS is enabled).
> - `database_system` v2.0.0 supports PostgreSQL, SQLite, MongoDB, and Redis (MySQL and standalone Asio have been removed).
> - `messaging_system` uses `common_system::ILogger` via `GlobalLoggerRegistry` and does not require `logger_system`.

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
| Pub/sub & task queues *(experimental)* | `messaging_system` | `common_system`, `thread_system`, `container_system` |
| High-throughput chunked file transfer | `file_trans_system` | `common_system`, `thread_system`, `container_system`, `network_system` |
| DICOM PACS server / client | `pacs_system` | Core Tier 0-4 stack + optional `database_system` / `monitoring_system` |
| HIS/RIS HL7 v2 / FHIR R4 gateway (C++23) | `pacs_bridge` | Standalone default, or integrated with `pacs_system` & `messaging_system` |
| Medical DICOM visualization & MPR/3D (C++23) | `dicom_viewer` | `pacs_system` (and transitive Core stack) |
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

The Core 8 C++20 libraries are packaged through [`kcenon/vcpkg-registry`](https://github.com/kcenon/vcpkg-registry). Higher-level outer repositories (`messaging_system`, `file_trans_system`, `pacs_bridge`, `dicom_viewer`) are consumed via CMake / `FetchContent`.

### Version matrix

| Tier | Repository | Source Version (`main`) | Latest Git Tag | `vcpkg-registry` Port (`b864873e5f`) | Required Ecosystem Deps (Source) |
|------|------------|-------------------------|----------------|--------------------------------------|----------------------------------|
| 0 | `common_system` | `1.0.0` *(untagged)* | `v0.2.0` | `kcenon-common-system` `0.2.0#3` | -- |
| 1 | `thread_system` | `1.0.0` | `v1.0.0` | `kcenon-thread-system` `0.3.2#3` | `common_system` |
| 1 | `container_system` | `1.0.0` | `v1.0.0` | `kcenon-container-system` `1.0.0#2` | `common_system` |
| 2 | `logger_system` | `1.0.0` *(untagged)* | `v0.1.3` | `kcenon-logger-system` `0.1.3#11` | `common_system` |
| 3 | `monitoring_system` | `1.0.0` *(untagged)* | `v0.1.0` | `kcenon-monitoring-system` `0.1.0#8` | `common_system`, `thread_system` |
| 3 | `database_system` | `2.0.0` *(untagged)* | `v1.0.0` | `kcenon-database-system` `0.1.1#4` | `common_system` |
| 4 | `network_system` | `1.0.0` *(untagged, Zero-Asio)* | `v0.1.1` | `kcenon-network-system` `0.1.1#10` | `common_system`, `thread_system` |
| 5 | `messaging_system` | `1.0.0` *(untagged)* | *(none)* | *(not published)* | `common_system`, `thread_system`, `container_system` |
| 5 | `file_trans_system` | `0.2.0.0` *(untagged)* | *(none)* | *(not published)* | `common_system`, `thread_system`, `container_system`, `network_system` |
| 5 | `pacs_system` | `0.1.0` | `v0.1.0` | `kcenon-pacs-system` `0.1.0#12` | `common_system`, `thread_system`, `container_system`, `logger_system`, `network_system` |
| 6 | `pacs_bridge` | `0.2.0.0` *(untagged, C++23)* | *(none)* | *(not published)* | Standalone default; integrated: Core + `messaging_system` + `pacs_system` |
| 6 | `dicom_viewer` | `0.3.0` *(untagged, C++23)* | *(none)* | *(not published)* | `pacs_system` *(and transitive Core stack)* |
| Infra | `dcmtk-docker` | `0.3.0` | `v0.3.0` | *(Docker image)* | -- |

> **Registry vs. `main` source note:** Several Core repositories have advanced on `main` (including the `network_system` v1.0.0 Zero-Asio rewrite and `database_system` v2.0.0) ahead of the currently published `kcenon/vcpkg-registry` ports. See [`versions/baseline.json`](https://github.com/kcenon/vcpkg-registry/blob/main/versions/baseline.json) for the authoritative registry baseline.

### Baseline SHA

Pin the registry to commit [`b864873e5f`](https://github.com/kcenon/vcpkg-registry/commit/b864873e5f82e0dc1ac4df34929e171f849b531a) (2026-12-21) for the published Core 8 port versions above (`kcenon-container-system` `1.0.0#2`, `kcenon-logger-system` `0.1.3#11`, `kcenon-pacs-system` `0.1.0#12`).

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
      "baseline": "b864873e5f82e0dc1ac4df34929e171f849b531a",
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
