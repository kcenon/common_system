---
doc_id: "COM-ARCH-002"
doc_title: "System Architecture"
doc_version: "1.0.0"
doc_date: "2026-04-04"
doc_status: "Released"
project: "common_system"
category: "ARCH"
---

> **Language:** **English** | [한국어](ARCHITECTURE.kr.md)

# System Architecture

> **SSOT**: This document is the single source of truth for **System Architecture**.

## Overview

> **Cross-reference**:
> [API Reference](./API_REFERENCE.md) — Result&lt;T&gt;, interfaces, and utility APIs
> [Integration Policy](./guides/INTEGRATION_POLICY.md) — Rules for downstream system integration
> [Best Practices](./BEST_PRACTICES.md) — Coding conventions and patterns
> [Cross-Reference Guide](./CROSS_REFERENCE_GUIDE.md) — Ecosystem cross-reference convention

This document describes the architecture of the 14-repository kcenon C++20 ecosystem (Tiers 0-6 plus supporting infrastructure) and how its libraries integrate. See [ECOSYSTEM_OVERVIEW.md](./ECOSYSTEM_OVERVIEW.md) for the live version baseline and repository directory.

## Layer Architecture

```
+-------------------------------------------------------------+
|     Tier 6: Medical Applications & Gateways                 |
|     (pacs_bridge, dicom_viewer)                             |
+-------------------------------------------------------------+
                              |
+-------------------------------------------------------------+
|     Tier 5: Domain Services & Messaging                     |
|     (pacs_system, file_trans_system,                        |
|      messaging_system [experimental])                       |
+-------------------------------------------------------------+
                              |
+-------------------------------------------------------------+
|     Tier 4: Networking (Zero-Asio)                          |
|     (network_system -- native kqueue/epoll/IOCP + OpenSSL)  |
+-------------------------------------------------------------+
                              |
+-------------------------------------------------------------+
|     Tier 3: Observability & Data                            |
|     (monitoring_system, database_system)                    |
+-------------------------------------------------------------+
                              |
+-------------------------------------------------------------+
|     Tier 2: Logging                                         |
|     (logger_system)                                         |
+-------------------------------------------------------------+
                              |
+-------------------------------------------------------------+
|     Tier 1: Core Systems                                    |
|     (thread_system, container_system)                       |
+-------------------------------------------------------------+
                              |
+-------------------------------------------------------------+
|     Tier 0: Foundation (common_system)                      |
|     - ILogger, IMonitor, IExecutor                          |
|     - Result<T>, VoidResult, service_container, event_bus   |
+-------------------------------------------------------------+

Supporting Infrastructure: vcpkg-registry, dcmtk-docker
```

## System Dependencies

### Dependency Graph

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

### Dependency Details

> **Authoritative source**: Each system's `CMakeLists.txt` and `vcpkg.json` define its
> canonical dependency list. See [ECOSYSTEM_OVERVIEW.md](./ECOSYSTEM_OVERVIEW.md) for
> the consolidated 14-repository matrix:
>
> | Tier | System | Status | Dependencies |
> |------|--------|--------|--------------|
> | 0 | [common_system](https://github.com/kcenon/common_system) | `active` | Foundation -- no ecosystem dependencies |
> | 1 | [thread_system](https://github.com/kcenon/thread_system) | `active` | Required: `common_system` |
> | 1 | [container_system](https://github.com/kcenon/container_system) | `active` | Required: `common_system` |
> | 2 | [logger_system](https://github.com/kcenon/logger_system) | `active` | Required: `common_system`; Optional: `thread_system` |
> | 3 | [monitoring_system](https://github.com/kcenon/monitoring_system) | `active` | Required: `common_system`, `thread_system`; Optional: `logger`, `network` |
> | 3 | [database_system](https://github.com/kcenon/database_system) | `active` | Required: `common_system`; Optional: `thread`, `container`, `logger`, `monitoring` |
> | 4 | [network_system](https://github.com/kcenon/network_system) | `active` | Zero-Asio; Required: `common_system`, `thread_system` |
> | 5 | [messaging_system](https://github.com/kcenon/messaging_system) | `experimental` | Required: `common`, `thread`, `container`; Optional: `network`, `logger`, `monitoring`, `database` |
> | 5 | [file_trans_system](https://github.com/kcenon/file_trans_system) | `active` | Required: `common`, `thread`, `container`, `network`; Optional: `logger` |
> | 5 | [pacs_system](https://github.com/kcenon/pacs_system) | `active` | Required: `common`, `thread`, `container`, `logger`, `network`; Optional: `database`, `monitoring` |
> | 6 | [pacs_bridge](https://github.com/kcenon/pacs_bridge) | `active` | Standalone default; integrated mode: Core + `messaging_system` + `pacs_system` |
> | 6 | [dicom_viewer](https://github.com/kcenon/dicom_viewer) | `active` | Required: `pacs_system` (and transitive Core stack) |
> | Infra | [vcpkg-registry](https://github.com/kcenon/vcpkg-registry) | `active` | Public vcpkg custom registry for Core 8 packages |
> | Infra | [dcmtk-docker](https://github.com/kcenon/dcmtk-docker) | `active` | Dockerized DCMTK PACS integration test peer |

## Data Flow Examples

### Example 1: Network Message Processing

```
Client Request
     │
     ▼
network_system::messaging_server
     │
     ├─► logger_system::logger ──► "Connection received"
     │
     ├─► thread_system::thread_pool ──► Process in worker thread
     │        │
     │        ▼
     │   container_system::container ──► Parse message data
     │        │
     │        ▼
     │   Application Logic
     │        │
     │        ▼
     │   database_system::save() ──► Persist data
     │        │
     │        └─► Result<void>
     │
     └─► monitoring_system::record_metric("messages_processed", 1)
```

### Example 2: Logging with Monitoring

```
Application Code
     │
     ▼
logger_system::logger::log()
     │
     ├─► monitoring_system::record_metric("log_count", 1)
     │
     ├─► thread_system::job_queue ──► Async batch processing
     │        │
     │        ▼
     │   logger_system::batch_processor
     │        │
     │        ├─► console_writer::write()
     │        ├─► file_writer::write()
     │        └─► network_writer::send()
     │
     └─► Result<void>
```

## Integration Patterns

### Pattern 1: Dependency Injection

```cpp
// Create infrastructure
auto logger = kcenon::logger::create_logger();
auto thread_pool = kcenon::thread::create_thread_pool(4);
auto monitor = kcenon::monitoring::create_monitor();

// Inject dependencies
auto server = network_system::create_messaging_server(8080);
server->set_logger(logger.get());
server->set_executor(thread_pool.get());
server->set_monitor(monitor.get());
```

### Pattern 2: Result<T> Error Handling

```cpp
// Database operation with Result<T>
auto result = database_manager->execute_query("SELECT * FROM users");

if (common::is_ok(result)) {
    auto data = common::get_value(result);
    // Process data
} else {
    auto error = common::get_error(result);
    logger->log(log_level::error,
        std::format("Database error: {} (code: {})",
                    error.message,
                    static_cast<int>(error.code)));
}
```

### Pattern 3: Interface Abstraction

```cpp
// Use ILogger interface for flexibility
void process_request(common::interfaces::ILogger* logger) {
    logger->log(log_level::info, "Processing request");
    // Implementation can use console_logger, file_logger, etc.
}
```

## Build Configuration

### CMake Integration

```cmake
# Find systems
find_package(common_system CONFIG REQUIRED)
find_package(thread_system CONFIG REQUIRED)
find_package(logger_system CONFIG REQUIRED)
find_package(container_system CONFIG REQUIRED)

# Create application
add_executable(MyApp main.cpp)

# Link systems
target_link_libraries(MyApp PRIVATE
    kcenon::common_system
    kcenon::thread_system
    kcenon::logger_system
    kcenon::container_system
)
```

### Build Modes

All systems support multiple build configurations:

| Mode | Description | CMake Flag |
|------|-------------|------------|
| **Integrated** | Full integration with common_system | `BUILD_WITH_COMMON_SYSTEM=ON` |
| **Standalone** | Independent operation (Tier 2 only) | `BUILD_WITH_COMMON_SYSTEM=OFF` |
| **Debug** | Debug symbols, no optimization | `CMAKE_BUILD_TYPE=Debug` |
| **Release** | Optimized, no debug symbols | `CMAKE_BUILD_TYPE=Release` |

## Performance Characteristics

### Thread Safety

| System | Thread-Safe | Lock Strategy |
|--------|-------------|---------------|
| common_system | N/A | Interfaces only |
| thread_system | ✅ Yes | Lock-free queues |
| container_system | ⚠️ Partial | User responsibility |
| logger_system | ✅ Yes | Lock-free batching |
| monitoring_system | ✅ Yes | Atomic operations |
| database_system | ✅ Yes | Connection pooling |
| network_system | ✅ Yes | Per-session locking |

### Scalability

- **thread_system**: Scales to hundreds of concurrent jobs
- **logger_system**: Handles 1M+ logs/sec with batching
- **network_system**: Supports thousands of concurrent connections
- **database_system**: Connection pooling for high throughput
- **monitoring_system**: Low overhead (< 1% CPU)

## Version Compatibility

All systems follow Semantic Versioning (SemVer):

- **Major**: Breaking API changes
- **Minor**: New features, backward compatible
- **Patch**: Bug fixes

Current versions aligned to **v1.0.0** baseline (2025-10-03).

## C++20 Module Architecture

### Module Overview

C++20 modules provide an alternative to the header-only build with significant compilation speed improvements.

```
kcenon.common (Main Module)
├── :utils       ─── Tier 1: CircularBuffer, ObjectPool, source_location
├── :error       ─── Tier 1: Error codes and categories
├── :result      ─── Tier 2: Result<T> pattern implementation
├── :concepts    ─── Tier 2: C++20 concepts for type validation
├── :interfaces  ─── Tier 3: IExecutor, ILogger, IThreadPool interfaces
├── :config      ─── Tier 3: Configuration utilities
├── :di          ─── Tier 3: Dependency injection
├── :patterns    ─── Tier 4: EventBus implementation
└── :logging     ─── Tier 4: Logging utilities
```

### Module Build Dependencies

```mermaid
graph TD
    subgraph "Tier 0 - Foundation"
        common[kcenon.common]
    end

    subgraph "Tier 1 - Core"
        thread[kcenon.thread]
        container[kcenon.container]
    end

    subgraph "Tier 2 - Logging"
        logger[kcenon.logger]
    end

    subgraph "Tier 3 - Services"
        database[kcenon.database]
        monitoring[kcenon.monitoring]
    end

    subgraph "Tier 4 - Network"
        network[kcenon.network]
    end

    subgraph "Tier 5 - Domain Services & Messaging"
        pacs[kcenon.pacs]
        messaging["kcenon.messaging (experimental)"]
    end

    thread --> common
    container --> common
    logger --> common
    logger -.-> thread
    monitoring --> common
    monitoring --> thread
    database --> common
    network --> common
    network --> thread
    pacs --> common
    pacs --> thread
    pacs --> container
    pacs --> logger
    pacs --> network
    messaging --> common
    messaging --> thread
    messaging --> container
    messaging -.-> network

    style common fill:#e1f5ff
    style thread fill:#fff4e1
    style container fill:#fff4e1
    style logger fill:#e8f5e9
    style database fill:#e8f5e9
    style monitoring fill:#e8f5e9
    style network fill:#f3e5f5
    style pacs fill:#fce4ec
    style messaging fill:#fce4ec
```

### Build Configuration

```cmake
# Enable module build
cmake -G Ninja -B build \
    -DCOMMON_BUILD_MODULES=ON \
    -DCMAKE_CXX_COMPILER=clang++

# Use module target in your project
target_link_libraries(your_app PRIVATE kcenon::common_modules)
```

### Compiler Support

| Compiler | Minimum Version | Status |
|----------|-----------------|--------|
| Clang | 16.0 | ✅ Supported |
| GCC | 14.0 | ✅ Supported |
| MSVC | 17.4 (2022) | ✅ Supported |
| AppleClang | - | ❌ Not supported |

For detailed migration instructions, see the [Module Migration Guide](guides/MODULE_MIGRATION.md).

## Ecosystem Dependencies

`common_system` is the **Tier 0 foundation** of the 14-repository kcenon ecosystem. All C++20 ecosystem libraries depend on it directly or transitively. See [ECOSYSTEM_OVERVIEW.md](./ECOSYSTEM_OVERVIEW.md) for the complete dependency graph and version baseline.

> **Ecosystem reference**:
> [thread_system](https://github.com/kcenon/thread_system) — Tier 1 (`active`): Implements `IExecutor` interface
> [container_system](https://github.com/kcenon/container_system) — Tier 1 (`active`): Uses `Result<T>` for serialization errors
> [logger_system](https://github.com/kcenon/logger_system) — Tier 2 (`active`): Implements `ILogger`, uses `Result<T>`
> [monitoring_system](https://github.com/kcenon/monitoring_system) — Tier 3 (`active`): Uses event bus, `IMonitor`, `thread_system`
> [database_system](https://github.com/kcenon/database_system) — Tier 3 (`active`): Uses `Result<T>` and optional ecosystem integrations
> [network_system](https://github.com/kcenon/network_system) — Tier 4 (`active`): Zero-Asio networking on `common_system` + `thread_system`
> [messaging_system](https://github.com/kcenon/messaging_system) — Tier 5 (`experimental`): Pub/sub and event pipelines
> [file_trans_system](https://github.com/kcenon/file_trans_system) — Tier 5 (`active`): Chunked file transfer over `network_system`
> [pacs_system](https://github.com/kcenon/pacs_system) — Tier 5 (`active`): Native C++20 DICOM PACS
> [pacs_bridge](https://github.com/kcenon/pacs_bridge) — Tier 6 (`active`): HIS/RIS HL7 v2 / FHIR R4 gateway
> [dicom_viewer](https://github.com/kcenon/dicom_viewer) — Tier 6 (`active`): Headless DICOM server + web viewer on `pacs_system`

---

## References

- [ECOSYSTEM_OVERVIEW.md](./ECOSYSTEM_OVERVIEW.md) - 14-repository ecosystem hub and version baseline
- [INTEGRATION_POLICY.md](./guides/INTEGRATION_POLICY.md) - Integration policy
- [INTEGRATION.md](./guides/INTEGRATION.md) - Integration examples
- [Module Migration Guide](guides/MODULE_MIGRATION.md) - C++20 module migration
- [Cross-Reference Guide](./CROSS_REFERENCE_GUIDE.md) - Ecosystem cross-reference convention
