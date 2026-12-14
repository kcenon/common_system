---
doc_id: "COM-ARCH-001"
doc_title: "시스템 아키텍처"
doc_version: "1.0.0"
doc_date: "2026-04-04"
doc_status: "Released"
project: "common_system"
category: "ARCH"
---

> **Language:** [English](ARCHITECTURE.md) | **한국어**

# 시스템 아키텍처

> **SSOT**: This document is the single source of truth for **시스템 아키텍처**.

## 개요

이 문서는 14개 저장소로 구성된 kcenon C++20 생태계(Tier 0-6 및 지원 인프라)의 아키텍처와 시스템 간 통합 구조를 설명합니다. 최신 버전 기준선과 전체 저장소 목록은 [ECOSYSTEM_OVERVIEW.md](./ECOSYSTEM_OVERVIEW.md)를 참조하세요.

## 레이어 아키텍처

```
+-------------------------------------------------------------+
|     Tier 6: 의료 애플리케이션 및 게이트웨이                  |
|     (pacs_bridge, dicom_viewer)                             |
+-------------------------------------------------------------+
                              |
+-------------------------------------------------------------+
|     Tier 5: 도메인 서비스 및 메시징                          |
|     (pacs_system, file_trans_system,                        |
|      messaging_system [experimental])                       |
+-------------------------------------------------------------+
                              |
+-------------------------------------------------------------+
|     Tier 4: 네트워킹 (Zero-Asio)                            |
|     (network_system -- kqueue/epoll/IOCP + OpenSSL)         |
+-------------------------------------------------------------+
                              |
+-------------------------------------------------------------+
|     Tier 3: 관측성 및 데이터                                 |
|     (monitoring_system, database_system)                    |
+-------------------------------------------------------------+
                              |
+-------------------------------------------------------------+
|     Tier 2: 로깅                                            |
|     (logger_system)                                         |
+-------------------------------------------------------------+
                              |
+-------------------------------------------------------------+
|     Tier 1: 핵심 시스템                                     |
|     (thread_system, container_system)                       |
+-------------------------------------------------------------+
                              |
+-------------------------------------------------------------+
|     Tier 0: 기반 계층 (common_system)                       |
|     - ILogger, IMonitor, IExecutor                          |
|     - Result<T>, VoidResult, service_container, event_bus   |
+-------------------------------------------------------------+

지원 인프라: vcpkg-registry, dcmtk-docker
```

## 시스템 의존성

### 의존성 그래프

실선 화살표는 필수 생태계 의존성, 점선 화살표는 선택적 또는 통합 모드 의존성을 나타냅니다.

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

### 의존성 상세

> **정식 출처**: 각 시스템의 `CMakeLists.txt`와 `vcpkg.json`이 정식 의존성 목록을 정의합니다.
> 전체 14개 저장소 통합 표는 [ECOSYSTEM_OVERVIEW.md](./ECOSYSTEM_OVERVIEW.md)를 참조하세요:
>
> | Tier | 시스템 | 상태 | 의존성 |
> |------|--------|------|--------|
> | 0 | [common_system](https://github.com/kcenon/common_system) | `active` | 기반 계층 -- 생태계 의존성 없음 |
> | 1 | [thread_system](https://github.com/kcenon/thread_system) | `active` | 필수: `common_system` |
> | 1 | [container_system](https://github.com/kcenon/container_system) | `active` | 필수: `common_system` |
> | 2 | [logger_system](https://github.com/kcenon/logger_system) | `active` | 필수: `common_system`; 선택: `thread_system` |
> | 3 | [monitoring_system](https://github.com/kcenon/monitoring_system) | `active` | 필수: `common_system`, `thread_system`; 선택: `logger`, `network` |
> | 3 | [database_system](https://github.com/kcenon/database_system) | `active` | 필수: `common_system`; 선택: `thread`, `container`, `logger`, `monitoring` |
> | 4 | [network_system](https://github.com/kcenon/network_system) | `active` | Zero-Asio; 필수: `common_system`, `thread_system` |
> | 5 | [messaging_system](https://github.com/kcenon/messaging_system) | `experimental` | 필수: `common`, `thread`, `container`; 선택: `network`, `logger`, `monitoring`, `database` |
> | 5 | [file_trans_system](https://github.com/kcenon/file_trans_system) | `active` | 필수: `common`, `thread`, `container`, `network`; 선택: `logger` |
> | 5 | [pacs_system](https://github.com/kcenon/pacs_system) | `active` | 필수: `common`, `thread`, `container`, `logger`, `network`; 선택: `database`, `monitoring` |
> | 6 | [pacs_bridge](https://github.com/kcenon/pacs_bridge) | `active` | 기본 standalone; 통합 모드: Core + `messaging_system` + `pacs_system` |
> | 6 | [dicom_viewer](https://github.com/kcenon/dicom_viewer) | `active` | 필수: `pacs_system` (및 전이적 Core 스택) |
> | Infra | [vcpkg-registry](https://github.com/kcenon/vcpkg-registry) | `active` | Core 8 패키지용 공개 vcpkg 레지스트리 |
> | Infra | [dcmtk-docker](https://github.com/kcenon/dcmtk-docker) | `active` | Docker 기반 DCMTK PACS 통합 테스트 환경 |

## 데이터 흐름 예제

### 예제 1: 네트워크 메시지 처리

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

### 예제 2: 모니터링을 포함한 로깅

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

## 통합 패턴

### 패턴 1: Dependency Injection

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

### 패턴 2: Result<T> 에러 처리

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

### 패턴 3: 인터페이스 추상화

```cpp
// Use ILogger interface for flexibility
void process_request(common::interfaces::ILogger* logger) {
    logger->log(log_level::info, "Processing request");
    // Implementation can use console_logger, file_logger, etc.
}
```

## 빌드 구성

### CMake 통합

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

### 빌드 모드

모든 시스템은 다중 빌드 구성을 지원합니다:

| 모드 | 설명 | CMake 플래그 |
|------|------|-------------|
| **Integrated** | common_system과 완전 통합 | `BUILD_WITH_COMMON_SYSTEM=ON` |
| **Standalone** | 독립 실행 (Tier 2만 해당) | `BUILD_WITH_COMMON_SYSTEM=OFF` |
| **Debug** | 디버그 심볼, 최적화 없음 | `CMAKE_BUILD_TYPE=Debug` |
| **Release** | 최적화, 디버그 심볼 없음 | `CMAKE_BUILD_TYPE=Release` |

## 성능 특성

### Thread 안전성

| 시스템 | Thread-Safe | Lock 전략 |
|--------|------------|----------|
| common_system | N/A | 인터페이스만 해당 |
| thread_system | ✅ Yes | Lock-free queue |
| container_system | ⚠️ Partial | 사용자 책임 |
| logger_system | ✅ Yes | Lock-free batching |
| monitoring_system | ✅ Yes | Atomic 연산 |
| database_system | ✅ Yes | Connection pooling |
| network_system | ✅ Yes | Per-session locking |

### 확장성

- **thread_system**: 수백 개의 동시 작업까지 확장
- **logger_system**: 배치로 초당 100만 개 이상의 로그 처리
- **network_system**: 수천 개의 동시 연결 지원
- **database_system**: 높은 처리량을 위한 Connection pooling
- **monitoring_system**: 낮은 오버헤드 (< 1% CPU)

## 버전 호환성

모든 시스템은 Semantic Versioning (SemVer)을 따릅니다:

- **Major**: Breaking API 변경사항
- **Minor**: 새로운 기능, 이전 버전 호환
- **Patch**: 버그 수정

현재 버전은 **v1.0.0** 기준선에 맞춰져 있습니다 (2025-10-03).

## C++20 모듈 아키텍처

### 모듈 개요

C++20 모듈은 header-only 빌드의 대안으로, 상당한 컴파일 속도 향상을 제공합니다.

```
kcenon.common (메인 모듈)
├── :utils       ─── Tier 1: CircularBuffer, ObjectPool, source_location
├── :error       ─── Tier 1: Error 코드 및 카테고리
├── :result      ─── Tier 2: Result<T> 패턴 구현
├── :concepts    ─── Tier 2: 타입 검증을 위한 C++20 Concepts
├── :interfaces  ─── Tier 3: IExecutor, ILogger, IThreadPool 인터페이스
├── :config      ─── Tier 3: 구성 유틸리티
├── :di          ─── Tier 3: 의존성 주입
├── :patterns    ─── Tier 4: EventBus 구현
└── :logging     ─── Tier 4: 로깅 유틸리티
```

### 모듈 빌드 의존성

```mermaid
graph TD
    subgraph "Tier 0 - 기반"
        common[kcenon.common]
    end

    subgraph "Tier 1 - 핵심"
        thread[kcenon.thread]
        container[kcenon.container]
    end

    subgraph "Tier 2 - 로깅"
        logger[kcenon.logger]
    end

    subgraph "Tier 3 - 서비스"
        database[kcenon.database]
        monitoring[kcenon.monitoring]
    end

    subgraph "Tier 4 - 네트워크"
        network[kcenon.network]
    end

    subgraph "Tier 5 - 도메인 서비스 및 메시징"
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

### 빌드 구성

```cmake
# 모듈 빌드 활성화
cmake -G Ninja -B build \
    -DCOMMON_BUILD_MODULES=ON \
    -DCMAKE_CXX_COMPILER=clang++

# 프로젝트에서 모듈 타겟 사용
target_link_libraries(your_app PRIVATE kcenon::common_modules)
```

### 컴파일러 지원

| 컴파일러 | 최소 버전 | 상태 |
|---------|----------|------|
| Clang | 16.0 | ✅ 지원 |
| GCC | 14.0 | ✅ 지원 |
| MSVC | 17.4 (2022) | ✅ 지원 |
| AppleClang | - | ❌ 미지원 |

자세한 마이그레이션 지침은 [모듈 마이그레이션 가이드](guides/MODULE_MIGRATION.kr.md)를 참조하세요.

## 참고 자료

- [ECOSYSTEM_OVERVIEW.md](./ECOSYSTEM_OVERVIEW.md) - 14개 생태계 저장소 개요 및 버전 기준선
- [INTEGRATION_POLICY.md](./guides/INTEGRATION_POLICY.md) - 통합 정책
- [INTEGRATION.md](./guides/INTEGRATION.md) - 통합 예제
- [모듈 마이그레이션 가이드](guides/MODULE_MIGRATION.kr.md) - C++20 모듈 마이그레이션
