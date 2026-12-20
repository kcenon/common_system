---
doc_id: "COM-INTR-007"
doc_title: "Ecosystem Integration - common_system"
doc_version: "2.0.0"
doc_date: "2026-12-20"
doc_status: "Released"
project: "common_system"
category: "INTR"
---

# Ecosystem Integration

## Position in kcenon Ecosystem

- **Tier:** 0 (Foundation)
- **Lifecycle Status:** `active`
- **Role:** Header-only C++20 foundation providing shared interfaces (`IExecutor`, `ILogger`, `IMonitor`), `Result<T>` error handling, DI container, event bus, and resilience patterns.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/diagrams/ecosystem-self-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/diagrams/ecosystem-self.svg">
  <img src="./assets/diagrams/ecosystem-self.svg" alt="kcenon 14-repository ecosystem topology highlighting common_system">
</picture>

## Dependencies

| System | Requirement | Purpose |
|--------|-------------|---------|
| *(none)* | -- | Root foundation with no ecosystem dependencies |

## Dependent Systems

| System | Relationship | How It Uses `common_system` |
|--------|--------------|-----------------------------|
| [thread_system](https://github.com/kcenon/thread_system) | Required | `IExecutor` / `IJob` interfaces, `Result<T>` error handling |
| [container_system](https://github.com/kcenon/container_system) | Required | `Result<T>` error codes and shared patterns |
| [logger_system](https://github.com/kcenon/logger_system) | Required | `ILogger` interface, `Result<T>` |
| [monitoring_system](https://github.com/kcenon/monitoring_system) | Required | `IMonitor`, event bus, `Result<T>` |
| [database_system](https://github.com/kcenon/database_system) | Required | `Result<T>`, shared interfaces |
| [network_system](https://github.com/kcenon/network_system) | Required | `IExecutor`, `Result<T>`, shared interfaces |
| [messaging_system](https://github.com/kcenon/messaging_system) | Required | `ILogger`, `Result<T>`, health & resilience patterns |
| [file_trans_system](https://github.com/kcenon/file_trans_system) | Required | `Result<T>`, shared interfaces |
| [pacs_system](https://github.com/kcenon/pacs_system) | Required | Foundation interfaces, `Result<T>`, error categories |
| [pacs_bridge](https://github.com/kcenon/pacs_bridge) | Integrated mode | Core interfaces, event bus, `Result<T>` (C++23) |
| [dicom_viewer](https://github.com/kcenon/dicom_viewer) | Transitive (`pacs_system`) | Foundation interfaces via `pacs_system` (C++23) |

## All Ecosystem Systems

| Tier | System | Status | Description | Repository |
|------|--------|--------|-------------|------------|
| 0 | **common_system** *(Current)* | `active` | Foundation interfaces, `Result<T>`, DI, resilience | [Repo](https://github.com/kcenon/common_system) |
| 1 | thread_system | `active` | Thread pools, DAG scheduling, MPMC queues | [Repo](https://github.com/kcenon/thread_system) |
| 1 | container_system | `active` | Type-safe containers and serialization | [Repo](https://github.com/kcenon/container_system) |
| 2 | logger_system | `active` | Async logging, rotating/encrypted writers, OTLP | [Repo](https://github.com/kcenon/logger_system) |
| 3 | monitoring_system | `active` | Metrics (`metric_factory`), tracing, health monitoring | [Repo](https://github.com/kcenon/monitoring_system) |
| 3 | database_system | `active` | Multi-backend DAL (PostgreSQL, SQLite, MongoDB, Redis), pool | [Repo](https://github.com/kcenon/database_system) |
| 4 | network_system | `active` | Zero-Asio C++20 networking (TCP/TLS, UDP/DTLS, QUIC, HTTP/1-3, WebSocket, gRPC) | [Repo](https://github.com/kcenon/network_system) |
| 5 | messaging_system | `experimental` | Pub/sub, task queues, topic routing | [Repo](https://github.com/kcenon/messaging_system) |
| 5 | file_trans_system | `active` | Chunk-based streaming file transfer with LZ4 & AES-256-GCM | [Repo](https://github.com/kcenon/file_trans_system) |
| 5 | pacs_system | `active` | Native C++20 DICOM PACS (DIMSE, DICOMweb, codecs, IHE) | [Repo](https://github.com/kcenon/pacs_system) |
| 6 | pacs_bridge | `active` | C++23 HIS/RIS HL7 v2 / FHIR R4 gateway for PACS | [Repo](https://github.com/kcenon/pacs_bridge) |
| 6 | dicom_viewer | `active` | C++23 headless Crow server + React 18 DICOM/3D web viewer | [Repo](https://github.com/kcenon/dicom_viewer) |
| Infra | vcpkg-registry | `active` | Public vcpkg custom registry for Core 8 packages | [Repo](https://github.com/kcenon/vcpkg-registry) |
| Infra | dcmtk-docker | `active` | Dockerized DCMTK 3.6.9 PACS integration test peer | [Repo](https://github.com/kcenon/dcmtk-docker) |

## Ecosystem Overview

See [ECOSYSTEM_OVERVIEW.md](ECOSYSTEM_OVERVIEW.md) for the complete dependency graph, version compatibility matrix, and vcpkg baseline guide.
