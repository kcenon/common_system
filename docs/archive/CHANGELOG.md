---
doc_id: "COM-PROJ-002"
doc_title: "Changelog"
doc_version: "1.0.0"
doc_date: "2026-04-04"
doc_status: "Deprecated"
project: "common_system"
category: "PROJ"
---

> **Deprecated / Archived**: Superseded by the canonical root [CHANGELOG.md](../../CHANGELOG.md).

# Changelog

> **SSOT**: This document is the single source of truth for **Changelog**.

All notable changes to the Common System project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

> **Language:** **English** | [한국어](CHANGELOG.kr.md)

---

## [Unreleased]

### Added

- Add strict coherence validators and canonical sibling dependency option aliases; template 1.4.0 adds `dependency_options.cmake` ([#701](https://github.com/kcenon/common_system/issues/701)).
- **Modernized Doxygen documentation** (#581)
  - Integrated doxygen-awesome-css theme with dark mode toggle support
  - Added `docs/header.html` with doxygen-awesome-css script initialization
  - Added `docs/custom.css` with kcenon branding color overrides
  - Created standardized `docs/mainpage.dox` with 8 standard sections
  - Updated `Doxyfile` with theme settings and standardized configuration

### Changed
- **Pinned Doxygen version in CI workflow** (#590)
  - Pinned Doxygen to version 1.12.0 in the reusable `doxygen.yml` workflow
  - Downloads specific release binary from GitHub instead of `apt-get install`
  - Includes fallback to system package if download fails
  - Ensures reproducible documentation builds across all ecosystem repositories
- **Enabled `WARN_NO_PARAMDOC` in Doxyfile** (#590)
  - Doxygen now warns when function parameters lack documentation
  - Raises documentation quality bar for the canonical Doxyfile

### Removed
- **Deprecated THREAD_LOG_* macros** (#289)
  - Removed deprecated logging macros that were scheduled for removal in v3.0.0:
    - `THREAD_LOG_TRACE(msg)` → Use `LOG_TRACE(msg)` instead
    - `THREAD_LOG_DEBUG(msg)` → Use `LOG_DEBUG(msg)` instead
    - `THREAD_LOG_INFO(msg)` → Use `LOG_INFO(msg)` instead
    - `THREAD_LOG_WARNING(msg)` → Use `LOG_WARNING(msg)` instead
    - `THREAD_LOG_ERROR(msg)` → Use `LOG_ERROR(msg)` instead
    - `THREAD_LOG_CRITICAL(msg)` → Use `LOG_CRITICAL(msg)` instead
  - **BREAKING CHANGE**: Migrate to `LOG_*` macros before upgrading
  - See `docs/DEPRECATION.md` for migration instructions

- **Deprecated Result<T> free functions** (#288)
  - Removed deprecated free functions that were replaced by member methods:
    - `is_ok(result)` → Use `result.is_ok()` instead
    - `is_error(result)` → Use `result.is_err()` instead
    - `get_value(result)` → Use `result.value()` instead
    - `get_error(result)` → Use `result.error()` instead
    - `value_or(result, default)` → Use `result.value_or(default)` or `result.unwrap_or(default)` instead
    - `get_if_ok(result)` → Use `result.is_ok()` with `result.value()` instead
    - `get_if_error(result)` → Use `result.is_err()` with `result.error()` instead
    - `map(result, func)` → Use `result.map(func)` instead
    - `and_then(result, func)` → Use `result.and_then(func)` instead
    - `or_else(result, func)` → Use `result.or_else(func)` instead
  - **BREAKING CHANGE**: Migrate to member methods before upgrading
  - See `docs/guides/RESULT_MIGRATION_GUIDE.md` for migration instructions
  - Removed `result_test.cpp` (deprecated API test file)

### Added
- **C++20 Module Migration Phase 3 Started** (#275)
  - All Phase 1, 1.5, and Phase 2 issues completed across all 8 systems
  - Phase 3 (Stabilization) issue created to track:
    - Test verification with module builds
    - Performance benchmarking
    - Documentation updates
    - Compiler compatibility verification
  - See EPIC #256 for full migration tracking

- **C++20 Module Interface Files** (#265)
  - Added C++20 module files (.cppm) for common_system as part of module migration Phase 2
  - New module structure under `src/modules/`:
    - `common.cppm`: Primary module aggregator (`import kcenon.common;`)
    - `utils.cppm`: CircularBuffer, ObjectPool, source_location
    - `error.cppm`: Error codes and categories
    - `result/*.cppm`: Result<T> pattern implementation
    - `concepts.cppm`: C++20 type constraints
    - `interfaces/*.cppm`: IExecutor, ILogger, IThreadPool interfaces
    - `config.cppm`: Configuration utilities
    - `di.cppm`: Dependency injection
    - `patterns.cppm`: EventBus implementation
    - `logging.cppm`: Logging utilities
  - CMake module target: `common_system_modules` (enable with `-DCOMMON_BUILD_MODULES=ON`)
  - Requires CMake 3.28+ and module-capable compiler (Clang 16+, GCC 14+, MSVC 2022 17.4+)
  - Header-only interface remains the default and fully supported

### Removed
- **Deprecated Result<T> individual headers** (#266)
  - Removed 8 deprecated headers that were consolidated in #255:
    - `result/fwd.h`, `result/error_info.h`, `result/result_core.h`, `result/optional.h`
    - `result/result_funcs.h`, `result/exception_conversion.h`, `result/result_macros.h`
    - `result/error_codes_compat.h`
  - Use consolidated headers instead: `result/core.h`, `result/utilities.h`, `result/compat.h`
  - Or use umbrella header: `#include <kcenon/common/patterns/result.h>`
  - Zero internal/external usage detected before removal

### Added
- **Strict warning flags enforcement** (#245)
  - Added `-Wall -Wextra -Wpedantic` flags to all test and integration test targets
  - Added MSVC `/W4` for Windows builds
  - Added `warning-check` job to CI workflow that builds with `-Werror`
  - All code now compiles without warnings on GCC, Clang, and MSVC

### Fixed
- **Fixed cross-compiler module build issues** (#279)
  - Resolved MSVC C1117 symbol duplication by moving using declarations outside export namespace
  - Fixed GCC-14 potential ICE by using explicit namespace qualification for `ok()` in logging module
  - Fixed Clang-16 CMake configuration error by adding `COMMON_BUILD_INTEGRATION_TESTS=OFF`
  - Added missing `<typeinfo>` header in patterns.cppm for `typeid()` operator

- **Fixed MSVC module build symbol duplication error** (#283)
  - Resolved C1117 error "symbol 'error_info' has already been defined" in MSVC module builds
  - Changed `interfaces/core.cppm` to import `result.core` partition instead of redefining types
  - Removed duplicate definitions of `error_info`, `Result<T>`, `source_location` from interfaces module
  - Added using declarations for proper type access in interfaces namespace

- **Fixed Clang-16 module build VoidResult visibility error** (#283)
  - Added missing `import :result.core;` to `logging.cppm` for VoidResult type visibility
  - Resolved Clang module build error: "declaration of 'VoidResult' must be imported from module 'kcenon.common:result.core'"

- **Fixed GCC-14 Internal Compiler Error in module builds** (#283)
  - Split `interfaces/core.cppm` into separate partitions: `interfaces/logger.cppm` and `interfaces/executor.cppm`
  - GCC 14 ICE was triggered by virtual destructor handling when `logging.cppm` imported `IExecutor` through `interfaces.core`
  - `logging.cppm` now imports only `interfaces.logger` partition, avoiding the problematic `IExecutor` code path
  - Backward compatibility maintained: `interfaces.core` re-exports both `logger` and `executor` partitions

- **Fixed all compiler warnings in test code** (#245)
  - Fixed member initialization order warning in `config_watcher.h`
  - Fixed unused parameter warnings with `[[maybe_unused]]` attribute
  - Removed unnecessary lambda captures for const variables
  - Removed unused variables from test code

### Changed
- **Consolidated Result<T> headers for C++20 module preparation** (#255)
  - Consolidated 8 individual headers into 3 logical groups following Kent Beck's "Fewest Elements" principle
  - New consolidated header structure:
    - `result/core.h`: Combines fwd, error_info, result_core, and optional
    - `result/utilities.h`: Combines result_funcs, exception_conversion, and macros
    - `result/compat.h`: Error codes compatibility layer
  - Individual headers deprecated with pragma warnings (removal planned for v1.0.0)
  - `result.h` umbrella now uses consolidated headers
  - Prepares for future C++20 module structure: `kcenon.common.result:core`, `:utils`, `:compat`
  - Full backward compatibility: all existing includes continue to work

- **Split result.h into modular sub-headers** (#243)
  - Reorganized 913-line `result.h` into focused sub-headers under `result/` directory
  - New header structure:
    - `result/fwd.h`: Forward declarations and result_state enum
    - `result/error_info.h`: error_info struct and error_code alias
    - `result/result_core.h`: Result<T> class definition
    - `result/optional.h`: Optional<T> class
    - `result/result_funcs.h`: Factory and helper functions (ok, make_error, etc.)
    - `result/error_codes_compat.h`: Backward compatibility aliases for error codes
    - `result/exception_conversion.h`: exception_mapper and try_catch utilities
    - `result/result_macros.h`: Convenience macros (COMMON_RETURN_IF_ERROR, etc.)
  - `result.h` is now an umbrella header that includes all sub-headers
  - Full backward compatibility: existing `#include <kcenon/common/patterns/result.h>` works unchanged
  - Selective includes available for faster compilation times

### Deprecated
- **Individual Result<T> headers** (#255) - **Removed in #266**
  - Headers have been removed, see "Removed" section above
  - See `docs/DEPRECATION.md` for migration guide

### Breaking Changes
- **Removed deprecated file/line/function log() method from ILogger interface** (#217)
  - Removed: `virtual VoidResult log(log_level, const std::string&, const std::string& file, int line, const std::string& function)`
  - Use `log(log_level, std::string_view, const source_location&)` instead
  - Custom ILogger implementations must remove this method override
  - See `docs/DEPRECATION.md` for migration guide

### Added
- **C++20 Concepts for Interface Type Constraints** (#244)
  - New `logger.h`: Concepts for logger interfaces
    - `BasicLogger`: Types with basic log functionality
    - `LevelAwareLogger`: Types supporting log level filtering
    - `FlushableLogger`: Types supporting flush operation
    - `StructuredLogger`: Types supporting structured log entries
    - `LoggerLike`: Complete ILogger interface constraint
    - `LoggerProviderLike`, `LoggerRegistryLike`: DI support concepts
  - New `monitoring.h`: Concepts for metric collection interfaces
    - `CounterMetric`: Types supporting increment operations
    - `GaugeMetric`: Types supporting gauge operations
    - `HistogramMetric`: Types supporting histogram observations
    - `TimingMetric`: Types supporting timing measurements
    - `MetricCollectorLike`: Complete IMetricCollector constraint
    - `MetricCollectorProviderLike`: DI support concept
  - New `transport.h`: Concepts for transport client interfaces
    - `HttpSender`, `HttpAvailabilityChecker`: HTTP client concepts
    - `HttpClientLike`: Complete IHttpClient interface constraint
    - `UdpConnectable`, `UdpSender`, `UdpConnectionStatus`: UDP client concepts
    - `UdpClientLike`: Complete IUdpClient interface constraint
    - `TransportClient`: Generic transport client constraint (HTTP or UDP)
    - Provider concepts for dependency injection
  - Updated `concepts.h` umbrella header with new concept categories
  - Fixed forward declaration conflict in `callable.h` (VoidResult)
  - Comprehensive unit tests with static_assert compile-time validation
  - Benefits: clearer error messages, self-documenting code, zero runtime overhead

- **Thread-safe service_scope for DI Container** (#239)
  - Added mutex protection to `service_scope::resolve_internal()` for thread-safe concurrent resolution
  - Multiple threads can now safely share the same scope for service resolution
  - Updated class documentation with explicit thread-safety guarantees
  - Added unit tests for shared scope resolution and concurrent clear operations
  - Recommended usage pattern: one scope per request/thread for optimal performance

- **Unified Metric Collection Interface** (#234)
  - New `include/kcenon/common/interfaces/monitoring/` directory with metric abstractions
  - `IMetricCollector`: Interface for cross-module metric reporting without direct monitoring_system dependencies
    - `increment()`: Counter metrics (monotonically increasing values)
    - `gauge()`: Gauge metrics (values that can go up or down)
    - `histogram()`: Histogram metrics (distribution of values)
    - `timing()`: Timing metrics (duration measurements)
  - `scoped_timer`: RAII helper for automatic timing measurements
    - Measures elapsed time from construction to destruction
    - Non-copyable and non-movable to prevent accidental double-reporting
    - `elapsed()` method for checking time while timer is running
  - `null_metric_collector`: No-op implementation for disabled metrics
  - `IMetricCollectorProvider`: Interface for dependency injection support
  - `monitoring.h`: Umbrella header for all monitoring interfaces
  - Complements existing `IMonitor` interface:
    - `IMonitor`: Pull-based (read status, get snapshots)
    - `IMetricCollector`: Push-based (emit metrics in real-time)
  - Header-only design with no runtime dependencies
  - Comprehensive unit tests (31 tests) for interface concepts

- **Unified Transport Interfaces** (#233)
  - New `include/kcenon/common/interfaces/transport/` directory with transport abstractions
  - `IHttpClient`: HTTP client interface for dependency injection
    - `http_request`/`http_response` structs with builder pattern support
    - Status helpers: `is_success()`, `is_client_error()`, `is_server_error()`
    - `null_http_client`: No-op implementation for disabled transport
  - `IUdpClient`: UDP client interface for metric reporting and low-latency messaging
    - Connected mode (`connect()` + `send()`) with kernel routing optimization
    - Connectionless mode (`send_to()`) for ad-hoc packet delivery
    - Statistics tracking: `packets_sent`, `bytes_sent`, `send_failures`
    - String convenience methods for easy metric string transmission
    - `null_udp_client`: No-op implementation for disabled transport
  - `transport.h`: Umbrella header for all transport interfaces
  - Header-only design with no runtime dependencies
  - Comprehensive unit tests (26 tests) for interface concepts

- **KCENON_WITH_COMMON_SYSTEM Flag** (#230)
  - Added `KCENON_WITH_COMMON_SYSTEM=1` to `feature_system_deps.h`
  - Auto-defined when `feature_flags.h` is included
  - Exported via CMake compile definitions for dependent projects
  - Prevents ABI incompatibility in downstream projects (e.g., network_system)
  - Added `COMMON_SYSTEM` option to `kcenon_configure_features()` function

- **Unified Feature Flag Headers** (#224)
  - New `feature_flags.h` as main entry point for all feature detection
  - `feature_flags_core.h`: Preprocessor helpers, compiler/platform detection (KCENON_COMPILER_*, KCENON_PLATFORM_*, KCENON_HAS_CPP*)
  - `feature_detection.h`: C++ standard library feature detection
    - KCENON_HAS_SOURCE_LOCATION (C++20 std::source_location)
    - KCENON_HAS_JTHREAD / KCENON_HAS_STOP_TOKEN (C++20 cooperative threading)
    - KCENON_HAS_FORMAT, KCENON_HAS_SPAN, KCENON_HAS_RANGES (C++20)
    - KCENON_HAS_EXPECTED, KCENON_HAS_STACKTRACE (C++23)
    - KCENON_HAS_CONCEPTS, KCENON_HAS_COROUTINES
  - `feature_system_deps.h`: System module integration flags (KCENON_WITH_THREAD_SYSTEM, KCENON_WITH_LOGGER_SYSTEM, etc.)
  - Legacy aliases available via KCENON_ENABLE_LEGACY_ALIASES (default: enabled)
  - Updated `features.cmake` with `export_kcenon_features()` function
  - Refactored `source_location.h` to use unified feature detection

- **Downstream System Deprecation Notifications** (#220)
  - Created migration tracking issues in all dependent systems
  - thread_system, logger_system, monitoring_system, pacs_system, database_system notified
  - Each issue includes migration guide links and v3.0.0 removal timeline
  - Updated `docs/DEPRECATION.md` with notification status table

- **Deprecated API Documentation** (#213)
  - New `docs/DEPRECATION.md` documenting all deprecated APIs
  - Migration guides with before/after examples
  - Compiler warning suppression instructions
  - CI integration guidance for deprecation warnings
  - Timeline for v3.0.0 API removal
  - Both English and Korean versions

- **Unified Version Management System** (#204)
  - New `docs/COMPATIBILITY.md` with version compatibility matrix
  - Document version requirements for all 7 KCENON ecosystem systems
  - Dependency graph showing system relationships
  - CMake version validation examples for dependent systems
  - Safe upgrade order guidelines
  - Known incompatibilities and resolutions documentation
  - Both English and Korean versions
  - New `docs/contributing/CHANGELOG_TEMPLATE.md` for ecosystem-wide standardization

- **C++20 Concepts for Type Validation** (#192)
  - New `include/kcenon/common/concepts/` directory with comprehensive concept definitions
  - `core.h`: Result/Optional concepts (Resultable, Unwrappable, Mappable, Chainable, MonadicResult)
  - `callable.h`: Callable concepts (Invocable, VoidCallable, Predicate, JobLike, ExecutorLike)
  - `event.h`: Event bus concepts (EventType, EventHandler, EventFilter, TimestampedEvent)
  - `service.h`: DI concepts (ServiceInterface, ServiceImplementation, ServiceFactory)
  - `container.h`: Container concepts (Container, SequenceContainer, CircularBuffer)
  - `concepts.h`: Unified header for all concepts
  - Added `value_type` and `error_type` type aliases to `Result<T>` for concept compatibility
  - Added `value_type` type alias to `Optional<T>` for concept compatibility
  - Applied concepts to `simple_event_bus` (publish, subscribe, subscribe_filtered methods)
  - Applied concepts to `IServiceContainer` (register_type, register_factory, register_simple_factory methods)

### Benefits
- **Clearer compile-time errors**: Template errors now show concept violations instead of SFINAE failures
- **Self-documenting code**: Concepts explicitly express type requirements
- **Reduced boilerplate**: Eliminates `std::enable_if` and `static_assert` noise
- **Better IDE support**: Improved auto-completion and type hints

---

## [2.0.0] - 2025-12-07

### Added
- **Cross-System Integration Tests**: Comprehensive tests for runtime binding pattern (#178)
  - GlobalLoggerRegistry integration tests (7 tests)
    - MultipleSystemsShareLogger: Verifies systems share unified logger
    - ThreadSafeAccess: 100 threads × 10 logs concurrent access
    - ConcurrentRegistrationAndRetrieval: Mixed register/retrieve operations
    - FactoryBasedLazyInitialization: Factory called only on first access
    - NullLoggerFallback: Safe fallback for unregistered loggers
    - StressTestHighConcurrency: 50 threads × 1000 mixed operations
    - CleanupAfterHeavyUsage: Proper cleanup after bulk operations
  - SystemBootstrapper integration tests (6 tests)
    - InitializeAndShutdown: Basic lifecycle verification
    - ShutdownHooksExecuteInOrder: LIFO order verification
    - InitializationHooksExecuteInOrder: FIFO order verification
    - MultipleNamedLoggers: Default + named logger registration
    - DoubleInitializationPrevented: Error on duplicate init
    - RAIIShutdownOnDestruction: Automatic cleanup on scope exit
  - CrossSystem integration tests (3 tests)
    - LoggingFromMultipleSystems: Unified logging from mock systems
    - ConcurrentCrossSystemLogging: Thread-safe cross-system logging
    - PerSystemNamedLoggers: Separate loggers per system type
  - LevelConversion tests (4 tests)
    - AllLevelsConvertCorrectly: trace through critical verification
    - LevelFilteringWorks: is_enabled() behavior verification
    - LevelStringRoundtrip: to_string/from_string inverse
    - CaseInsensitiveLevelParsing: Case-insensitive level parsing
- **SystemBootstrapper**: Fluent API for system initialization at the application level (#176)
  - Factory-based logger registration for lazy initialization
  - Default logger and named logger support via `with_default_logger()` and `with_logger()`
  - Initialization hooks via `on_initialize()` (called in registration order)
  - Shutdown hooks via `on_shutdown()` (called in reverse order - LIFO)
  - RAII support with automatic shutdown on destruction
  - Move semantics support for transferring ownership
  - Prevention of duplicate initialization/shutdown
  - `reset()` method for reconfiguration scenarios
- **GlobalLoggerRegistry**: Thread-safe singleton registry for runtime logger binding (#174)
  - Centralized logger management across all subsystems
  - Default and named logger support
  - Factory-based lazy initialization for deferred logger creation
  - NullLogger fallback for safe operation when logging is not configured
  - Convenience functions: `get_registry()`, `get_logger()`, `get_logger(name)`
  - Resolves circular dependency between thread_system and logger_system
- **Unified Logging Functions and Macros** (#175)
  - `log_functions.h`: Inline logging functions with automatic source_location capture
    - Level-specific functions: `log_trace()`, `log_debug()`, `log_info()`, `log_warning()`, `log_error()`, `log_critical()`
    - Support for default logger and named loggers
    - Utility functions: `is_enabled()`, `flush()`
  - `log_macros.h`: Convenient preprocessor macros
    - Standard macros: `LOG_TRACE`, `LOG_DEBUG`, `LOG_INFO`, `LOG_WARNING`, `LOG_ERROR`, `LOG_CRITICAL`
    - Named logger macros: `LOG_*_TO(logger_name, msg)`
    - Conditional logging: `LOG_IF(level, msg)` for avoiding expensive message construction
    - Compile-time level filtering via `KCENON_MIN_LOG_LEVEL`
- **ILogger source_location Support** (#177)
  - Extended `ILogger` interface with C++20 `source_location` support
  - New preferred method: `log(log_level, std::string_view, const source_location&)`
  - Default implementation in base class delegates to legacy method for backward compatibility
  - Extended `log_entry` struct with `source_location location` field
  - New factory method: `log_entry::create()` automatically captures source_location
  - Updated logging functions to use new source_location-based interface
- Comprehensive documentation unification across ecosystem
- Standardized CHANGELOG format following Keep a Changelog

### Deprecated
- **ILogger legacy file/line/function method** (#177)
  - `log(log_level, const std::string&, const std::string&, int, const std::string&)` is now deprecated
  - Use `log(log_level, std::string_view, const source_location&)` instead
  - Will be removed in v3.0.0

### Removed
- **BREAKING**: `Result<T>::is_uninitialized()` method removed
  - This method was deprecated and always returned `false`
  - Use `is_err()` instead to check for error state
  - See [Migration Guide](advanced/MIGRATION.md) for details
- **BREAKING**: Deprecated Result factory functions removed (#180)
  - `Ok<T>(value)` - use lowercase `ok<T>(value)` instead
  - `Err<T>(message)` and `Err<T>(code, message, module)` - use `make_error<T>()` instead
- **BREAKING**: Legacy macro aliases removed (#180)
  - `RETURN_IF_ERROR` - use `COMMON_RETURN_IF_ERROR` instead
  - `ASSIGN_OR_RETURN` - use `COMMON_ASSIGN_OR_RETURN` instead
  - `RETURN_ERROR_IF` - use `COMMON_RETURN_ERROR_IF` instead
  - `RETURN_ERROR_IF_WITH_DETAILS` - use `COMMON_RETURN_ERROR_IF_WITH_DETAILS` instead
- **BREAKING**: Legacy logging macros removed (#180)
  - `THREAD_LOG_TRACE`, `THREAD_LOG_DEBUG`, `THREAD_LOG_INFO`,
    `THREAD_LOG_WARNING`, `THREAD_LOG_ERROR`, `THREAD_LOG_CRITICAL`
  - Use `LOG_TRACE`, `LOG_DEBUG`, `LOG_INFO`, `LOG_WARNING`, `LOG_ERROR`, `LOG_CRITICAL` instead

---

## [1.0.0] - 2025-10-09

### Added
- **Result<T> Pattern**: Complete implementation with monadic operations (`map`, `and_then`, `or_else`)
- **Error Code Registry**: Centralized error code system with compile-time validation
  - common_system: -1 to -99
  - thread_system: -100 to -199
  - logger_system: -200 to -299
  - monitoring_system: -300 to -399
  - container_system: -400 to -499
  - database_system: -500 to -599
  - network_system: -600 to -699
- **IExecutor Interface**: Universal task execution abstraction
- **ILogger Interface**: Standard logging interface
- **IMonitor Interface**: Standard monitoring interface
- **IDatabase Interface**: Database operations interface
- **Event Bus Pattern**: Publish-subscribe mechanism for decoupled communication
- **Smart Adapters**: Type adapters for seamless type conversions
- **Factory Patterns**: Standard creation patterns

### Changed
- Separated from monolithic thread_system into independent foundation library
- Moved to pure header-only design for zero runtime overhead
- Standardized all interfaces for cross-module compatibility

### Fixed
- Interface contract ambiguities
- Error code conflicts across modules
- Thread safety issues in shared abstractions

---

## [0.9.0-beta] - 2025-09-13

### Added
- Initial separation from thread_system
- Basic Result<T> implementation
- Core interface definitions (IExecutor, ILogger)

### Changed
- Established foundation layer architecture
- Created independent repository structure

---

## Version Numbering

This project uses Semantic Versioning:
- **MAJOR** version: Incompatible API changes
- **MINOR** version: Backwards-compatible functionality additions
- **PATCH** version: Backwards-compatible bug fixes

---

## Migration Guides

### Migrating to 1.0.0

#### From thread_system integrated interfaces

**Before** (thread_system 1.x):
```cpp
#include <thread/interfaces/executor_interface.h>
using namespace thread_system::interfaces;
```

**After** (common_system 1.0):
```cpp
#include <kcenon/common/interfaces/executor_interface.h>
using namespace common::interfaces;
```

#### Result<T> Pattern Adoption

**Before** (exception-based):
```cpp
Config load_config(const std::string& path) {
    if (!exists(path)) {
        throw std::runtime_error("Config not found");
    }
    return parse_config(path);
}
```

**After** (Result<T> pattern):
```cpp
#include <kcenon/common/patterns/result.h>

common::Result<Config> load_config(const std::string& path) {
    if (!exists(path)) {
        return common::error<Config>(
            common::error_codes::NOT_FOUND,
            "Configuration file not found",
            "config_loader"
        );
    }
    return common::ok(parse_config(path));
}
```

---

## Support

- **Issues**: [GitHub Issues](https://github.com/kcenon/common_system/issues)
- **Discussions**: [GitHub Discussions](https://github.com/kcenon/common_system/discussions)
- **Email**: kcenon@naver.com

---

## License

This project is licensed under the BSD 3-Clause License - see the [LICENSE](LICENSE) file for details.

---

[Unreleased]: https://github.com/kcenon/common_system/compare/v2.0.0...HEAD
[2.0.0]: https://github.com/kcenon/common_system/releases/tag/v2.0.0
[1.0.0]: https://github.com/kcenon/common_system/releases/tag/v1.0.0
[0.9.0-beta]: https://github.com/kcenon/common_system/releases/tag/v0.9.0-beta
