---
doc_id: "COM-GUID-030"
doc_title: "Cross-Reference Convention Guide"
doc_version: "2.0.0"
doc_date: "2026-12-20"
doc_status: "Released"
project: "common_system"
category: "GUID"
---

# Cross-Reference Convention Guide

> **SSOT**: This document is the single source of truth for the **ecosystem cross-reference convention**.

This guide defines the standard convention for linking between documents within a project, across the 14 kcenon ecosystem repositories, and embedding declarative Light/Dark SVG architecture diagrams.

---

## Table of Contents

- [Purpose](#purpose)
- [Intra-Project Cross-References](#intra-project-cross-references)
- [Inter-Project Cross-References](#inter-project-cross-references)
- [Ecosystem Dependency Diagram (Declarative SVG Standard)](#ecosystem-dependency-diagram-declarative-svg-standard)
- [Placement Rules](#placement-rules)
- [Examples by Project](#examples-by-project)

---

## Purpose

A consistent cross-reference convention enables:

1. **Discoverability** -- Readers can find related documentation without guessing file names
2. **Automated validation** -- `doc-audit` link and diagram checkers verify all references resolve and no Mermaid blocks or orphan SVGs remain
3. **Interconnected documentation** -- Documents form a navigable graph across all 14 repositories
4. **Theme-aware visuals** -- Light/Dark SVG pairs render cleanly on GitHub and static doc sites without external diagram binaries

---

## Intra-Project Cross-References

Use blockquote format for references to other documents **within the same project**:

```markdown
> **Cross-reference**:
> [Architecture Guide](./ARCHITECTURE.md) -- System architecture overview
> [API Reference](./API_REFERENCE.md) -- Public API details
> [Benchmarks](./BENCHMARKS.md) -- Performance measurement results
```

### Rules

- Use **relative paths** (e.g., `./ARCHITECTURE.md`) for portability
- Include a **brief description** of why the reference is relevant
- Use **section anchors** when linking to a specific part: `./ARCHITECTURE.md#threading-model`
- Place inside a `>` blockquote to visually distinguish from regular content

---

## Inter-Project Cross-References

Use blockquote format with **full GitHub URLs** for references to documents in other ecosystem projects:

```markdown
> **Ecosystem reference**:
> [common_system Result<T>](https://github.com/kcenon/common_system/blob/main/docs/API_REFERENCE.md) -- Error handling base
> [thread_system Thread Pool](https://github.com/kcenon/thread_system/blob/main/docs/ARCHITECTURE.md) -- Async execution
```

### Rules

- Use **full GitHub URLs** pointing to `blob/main/` for stable references
- Include the **project name** and **specific concept** in the link text
- Add a brief description explaining the dependency relationship
- Group ecosystem references under `> **Ecosystem reference**:` heading

---

## Ecosystem Dependency Diagram (Declarative SVG Standard)

Active documentation MUST NOT contain inline Mermaid blocks. Instead, all 14 repositories generate their Light (`<slug>.svg`) and Dark (`<slug>-dark.svg`) SVG pairs from the single topology SSOT [`tools/diagram-gen/ecosystem-topology.json`](../tools/diagram-gen/ecosystem-topology.json) into `docs/assets/diagrams/`:

```bash
python3 path/to/common_system/tools/diagram-gen/cli.py topology \
  --repo <repo_name> \
  --out-dir docs/assets/diagrams
```

### Embedding with GitHub `<picture>`

Embed `ecosystem-self.svg` / `ecosystem-self-dark.svg` in each repository's `README.md`, `README.kr.md`, `docs/ECOSYSTEM.md`, and `docs/ARCHITECTURE.{md,kr.md}` using `<picture>` with a Light `<img>` fallback:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagrams/ecosystem-self-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/diagrams/ecosystem-self.svg">
  <img src="docs/assets/diagrams/ecosystem-self.svg" alt="kcenon 14-repository ecosystem topology highlighting <repo_name>">
</picture>
```

Adjust the relative `docs/assets/diagrams/` prefix when embedding from inside `docs/` (`./assets/diagrams/...`) or nested subdirectories (`../assets/diagrams/...`). Both English and Korean documents share identical SVG files (SVG labels use standard English symbols and code identifiers; captions and `alt` text are localized).

### Ecosystem Tier Reference (14 Repositories)

| Tier | Project | C++ Std | Role |
|------|---------|---------|------|
| 0 | `common_system` | C++20 | Foundation: `Result<T>`, interfaces, DI, event bus, resilience |
| 1 | `thread_system` | C++20 | Core: Thread pools, DAG scheduler, segmented MPMC lock-free queues |
| 1 | `container_system` | C++20 | Core: Type-safe value containers and multi-format serialization |
| 2 | `logger_system` | C++20 | Service: Async logging, rotating/encrypted sinks, OTLP export |
| 3 | `monitoring_system` | C++20 | Service: `metric_factory`, TLS buffers, distributed tracing, alerts |
| 3 | `database_system` | C++20 | Service: Unified DAL (PostgreSQL/SQLite/MongoDB/Redis), `connection_pool` |
| 4 | `network_system` | C++20 | Integration: Zero-Asio async networking (kqueue/epoll/IOCP + OpenSSL 3.5+) |
| 5 | `messaging_system` | C++20 | Domain (`experimental`): Pub/sub, task queues, topic routing (`ILogger` DI) |
| 5 | `file_trans_system` | C++20 | Domain: Chunked file transfer, LZ4 compression, AES-256-GCM encryption |
| 5 | `pacs_system` | C++20 | Domain: Native DICOM PACS (DIMSE, DICOMweb, codecs, WAL storage, XDS) |
| 6 | `pacs_bridge` | C++23 | Application: HIS/RIS HL7 v2.x MLLP / FHIR R4 gateway to DICOM MWL/MPPS |
| 6 | `dicom_viewer` | C++23 | Application: Headless Crow REST/WS server + React 18 DICOM/3D viewer |
| Infra | `vcpkg-registry` | C++20 | Infrastructure: Public custom vcpkg registry hosting Core 8 packages |
| Infra | `dcmtk-docker` | C++17 | Infrastructure: Debian trixie + DCMTK 3.6.9 5-service PACS test peer |

---

## Placement Rules

1. **Place at section start** -- Add cross-references at the beginning of a section that depends on another document
2. **Use blockquote (`>`)** -- Visually distinguish references from regular content
3. **Include relevance description** -- Explain why the reference matters to the current section
4. **Separate intra and inter** -- Use `> **Cross-reference**:` for intra-project and `> **Ecosystem reference**:` for inter-project
5. **Use declarative SVGs** -- Embed Light/Dark SVG pairs via `<picture>` and validate with `tools/diagram-gen/cli.py lint`

---

## Examples by Project

### common_system (Tier 0)

```markdown
> **Cross-reference**:
> [API Reference](./API_REFERENCE.md) -- Result<T> type and interface definitions
> [Integration Policy](./guides/INTEGRATION_POLICY.md) -- Rules for downstream integration
```

### thread_system (Tier 1)

```markdown
> **Cross-reference**:
> [API Reference](./API_REFERENCE.md) -- Thread pool and job queue APIs

> **Ecosystem reference**:
> [common_system API](https://github.com/kcenon/common_system/blob/main/docs/API_REFERENCE.md) -- IExecutor interface implemented by thread_pool
```

### network_system (Tier 4)

```markdown
> **Cross-reference**:
> [API Reference](./API_REFERENCE.md) -- Network component APIs and 9 protocol facades
> [Architecture Guide](./ARCHITECTURE.md) -- Zero-Asio runtime and TLS architecture

> **Ecosystem reference**:
> [common_system Result<T>](https://github.com/kcenon/common_system/blob/main/docs/API_REFERENCE.md) -- Error handling
> [thread_system Thread Pool](https://github.com/kcenon/thread_system/blob/main/docs/ARCHITECTURE.md) -- Async execution
```
