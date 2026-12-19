// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// Copyright (c) 2025, 🍀☀🌕🌥 🌊
// See the LICENSE file in the project root for full license information.

/**
 * @file utilities.h
 * @brief Utility functions and macros for Result<T> pattern.
 *
 * This header provides Result pattern utilities:
 * - Factory functions (ok, make_error)
 * - Exception to Result conversion utilities
 * - Convenience macros for common patterns
 *
 * For working with Result values, use member methods directly:
 * - result.is_ok(), result.is_err()
 * - result.value(), result.error()
 * - result.value_or(), result.unwrap_or()
 * - result.map(), result.and_then(), result.or_else()
 */

#pragma once

#include "core.h"
#include "compat.h"

#include <stdexcept>
#include <system_error>
#include <utility>
#include <variant>

namespace kcenon::common {

// ============================================================================
// Factory Functions
// ============================================================================

// Factory functions for creating Results
// See docs/BEST_PRACTICES.md for detailed usage patterns

/**
 * @brief Create a successful result
 * @param value The value to wrap
 * @return Result<T> containing the value
 *
 * @note RECOMMENDED: This is the preferred way to create successful results.
 *
 * Example:
 * @code
 * auto result = ok(42);
 * auto str_result = ok(std::string("hello"));
 * @endcode
 */
template<typename T>
inline Result<T> ok(T value) {
    return Result<T>(std::move(value));
}

/**
 * @brief Create a successful void result
 *
 * @note RECOMMENDED: Use for functions that don't return a value.
 *
 * Example:
 * @code
 * VoidResult save_data() {
 *     // ... save logic ...
 *     return ok();
 * }
 * @endcode
 */
inline VoidResult ok() {
    return VoidResult(std::monostate{});
}

/**
 * @brief Create an error result with code and message
 * @param code Error code
 * @param message Error message
 * @param module Optional module name
 * @return Result<T> containing the error
 *
 * @note RECOMMENDED: This is the preferred way to create error results.
 *
 * Example:
 * @code
 * return make_error<int>(error_codes::INVALID_ARGUMENT, "Value must be positive");
 * return make_error<int>(error_codes::NOT_FOUND, "Resource not found", "database");
 * @endcode
 */
template<typename T>
inline Result<T> make_error(int code, std::string message,
                            std::string module = "") {
    return Result<T>::err(error_info{code, std::move(message), std::move(module)});
}

/**
 * @brief Create an error result with details
 */
template<typename T>
inline Result<T> make_error(int code, std::string message,
                            std::string module,
                            std::string details) {
    return Result<T>::err(error_info{code, std::move(message), std::move(module), std::move(details)});
}

/**
 * @brief Create an error result from existing error_info
 */
template<typename T>
inline Result<T> make_error(const error_info& err) {
    return Result<T>::err(err);
}

template<typename T>
inline Result<T> make_error(error_info&& err) {
    return Result<T>::err(std::move(err));
}

// ============================================================================
// Exception Conversion
// ============================================================================

/**
 * @class exception_mapper
 * @brief Maps standard exception types to appropriate error codes
 *
 * Provides automatic error code assignment based on exception type,
 * enabling more precise error handling without manual code specification.
 *
 * Note: This class is kept for API compatibility but is no longer used internally.
 * The try_catch functions now use multiple catch blocks for better performance.
 */
class exception_mapper {
public:
    /**
     * @brief Map unknown exception (catch-all)
     * @param module Module name
     * @return error_info for unknown exception
     */
    static error_info map_unknown_exception(const std::string& module = "") {
        return error_info{error_codes::INTERNAL_ERROR, "Unknown exception caught", module,
                         "Non-standard exception (not derived from std::exception)"};
    }

    /**
     * @brief Map generic exception
     * @param e Exception object
     * @param module Module name
     * @return error_info
     */
    static error_info map_generic_exception(const std::exception& e, const std::string& module = "") {
        return error_info{error_codes::INTERNAL_ERROR, e.what(), module, "std::exception"};
    }
};

/**
 * @brief Convert exception to Result with automatic error code mapping
 *
 * Enhanced version that automatically assigns appropriate error codes
 * based on exception type, providing better error diagnostics.
 * Uses multiple catch blocks instead of RTTI for better performance.
 *
 * @tparam T Return type
 * @tparam F Callable type
 * @param func Callable to execute
 * @param module Module name for error context
 * @return Result<T> with value or mapped error
 *
 * Example:
 * @code
 * auto result = try_catch<int>([]() {
 *     return parse_integer("invalid");  // throws std::invalid_argument
 * }, "parser");
 * // result contains error with code INVALID_ARGUMENT
 * @endcode
 */
template<typename T, typename F>
Result<T> try_catch(F&& func, const std::string& module = "") {
    try {
        return ok<T>(func());
    }
    // Memory allocation failure
    catch (const std::bad_alloc& e) {
        return Result<T>(error_info{error_codes::OUT_OF_MEMORY, e.what(), module, "std::bad_alloc"});
    }
    // Invalid argument (check before logic_error)
    catch (const std::invalid_argument& e) {
        return Result<T>(error_info{error_codes::INVALID_ARGUMENT, e.what(), module, "std::invalid_argument"});
    }
    // Out of range (check before logic_error)
    catch (const std::out_of_range& e) {
        return Result<T>(error_info{error_codes::INVALID_ARGUMENT, e.what(), module, "std::out_of_range"});
    }
    // System errors (check before runtime_error as it inherits from it)
    catch (const std::system_error& e) {
        return Result<T>(error_info{e.code().value(), e.what(), module,
                        std::string("std::system_error: ") + e.code().category().name()});
    }
    // Logic errors
    catch (const std::logic_error& e) {
        return Result<T>(error_info{error_codes::INTERNAL_ERROR, e.what(), module, "std::logic_error"});
    }
    // Runtime errors
    catch (const std::runtime_error& e) {
        return Result<T>(error_info{error_codes::INTERNAL_ERROR, e.what(), module, "std::runtime_error"});
    }
    // Generic std::exception
    catch (const std::exception& e) {
        return Result<T>(exception_mapper::map_generic_exception(e, module));
    }
    // Unknown exception
    catch (...) {
        return Result<T>(exception_mapper::map_unknown_exception(module));
    }
}

/**
 * @brief Convert exception to VoidResult with automatic error code mapping
 *
 * Specialization for void return type.
 * Uses multiple catch blocks instead of RTTI for better performance.
 *
 * @tparam F Callable type
 * @param func Callable to execute (returns void)
 * @param module Module name for error context
 * @return VoidResult with success or mapped error
 */
template<typename F>
VoidResult try_catch_void(F&& func, const std::string& module = "") {
    try {
        func();
        return ok();
    }
    // Memory allocation failure
    catch (const std::bad_alloc& e) {
        return VoidResult(error_info{error_codes::OUT_OF_MEMORY, e.what(), module, "std::bad_alloc"});
    }
    // Invalid argument (check before logic_error)
    catch (const std::invalid_argument& e) {
        return VoidResult(error_info{error_codes::INVALID_ARGUMENT, e.what(), module, "std::invalid_argument"});
    }
    // Out of range (check before logic_error)
    catch (const std::out_of_range& e) {
        return VoidResult(error_info{error_codes::INVALID_ARGUMENT, e.what(), module, "std::out_of_range"});
    }
    // System errors (check before runtime_error as it inherits from it)
    catch (const std::system_error& e) {
        return VoidResult(error_info{e.code().value(), e.what(), module,
                        std::string("std::system_error: ") + e.code().category().name()});
    }
    // Logic errors
    catch (const std::logic_error& e) {
        return VoidResult(error_info{error_codes::INTERNAL_ERROR, e.what(), module, "std::logic_error"});
    }
    // Runtime errors
    catch (const std::runtime_error& e) {
        return VoidResult(error_info{error_codes::INTERNAL_ERROR, e.what(), module, "std::runtime_error"});
    }
    // Generic std::exception
    catch (const std::exception& e) {
        return VoidResult(exception_mapper::map_generic_exception(e, module));
    }
    // Unknown exception
    catch (...) {
        return VoidResult(exception_mapper::map_unknown_exception(module));
    }
}

} // namespace kcenon::common

// ============================================================================
// Convenience Macros (from result_macros.h)
// ============================================================================

// Convenience macros for Result<T> pattern usage

/**
 * @brief Return early if expression is an error
 *
 * Usage:
 *   COMMON_RETURN_IF_ERROR(some_operation());
 *   // Continue only if successful
 */
#define COMMON_RETURN_IF_ERROR(expr) \
    do { \
        auto _result_temp = (expr); \
        if (_result_temp.is_err()) { \
            return _result_temp.error(); \
        } \
    } while(false)

/**
 * @brief Assign value or return error
 *
 * Usage:
 *   COMMON_ASSIGN_OR_RETURN(auto value, some_operation());
 *   // Use 'value' here
 */
#define KCENON_COMMON_CONCAT_IMPL(a, b) a##b
#define KCENON_COMMON_CONCAT(a, b) KCENON_COMMON_CONCAT_IMPL(a, b)
#define KCENON_COMMON_ASSIGN_IMPL(tmp, decl, expr) \
    auto tmp = (expr); \
    if (tmp.is_err()) { \
        return tmp.error(); \
    } \
    decl = std::move(tmp).value()

#define COMMON_ASSIGN_OR_RETURN(decl, expr) \
    KCENON_COMMON_ASSIGN_IMPL(KCENON_COMMON_CONCAT(_common_result_, __LINE__), decl, expr)

/**
 * @brief Return error if condition is false
 *
 * Usage:
 *   COMMON_RETURN_ERROR_IF(!ptr, error_codes::INVALID_ARGUMENT, "Null pointer", "MyModule");
 */
#define COMMON_RETURN_ERROR_IF(condition, code, message, module) \
    do { \
        if (condition) { \
            return kcenon::common::error_info{code, message, module}; \
        } \
    } while(false)

/**
 * @brief Return error with details if condition is false
 *
 * Usage:
 *   COMMON_RETURN_ERROR_IF_WITH_DETAILS(!valid, -1, "Invalid", "Module", "Details");
 */
#define COMMON_RETURN_ERROR_IF_WITH_DETAILS(condition, code, message, module, details) \
    do { \
        if (condition) { \
            return kcenon::common::error_info{code, message, module, details}; \
        } \
    } while(false)
