// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// Copyright (c) 2025, 🍀☀🌕🌥 🌊
// See the LICENSE file in the project root for full license information.

/**
 * @file executor_interface.h
 * @brief Executor interfaces for task submission and management.
 *
 * This header defines the public interfaces for an execution service
 * abstraction so that different threading backends can be plugged in
 * without creating hard dependencies between modules.
 */

#pragma once

#include <chrono>
#include <functional>
#include <future>
#include <memory>
#include <string>
#include "../patterns/result.h"

namespace kcenon::common {
namespace interfaces {

/**
 * @interface IJob
 * @brief Abstract job interface for task execution
 *
 * Phase 2: Job-based execution support for better control and testability
 */
class IJob {
public:
    virtual ~IJob() = default;

    /**
     * @brief Execute the job
     * @return VoidResult indicating success or failure
     */
    virtual VoidResult execute() = 0;

    /**
     * @brief Get the name of the job (for logging/debugging)
     * @return Job name
     */
    virtual std::string get_name() const { return "unnamed_job"; }

    /**
     * @brief Get the priority of the job (higher = more important)
     * @return Job priority (default: 0)
     */
    virtual int get_priority() const { return 0; }
};

/**
 * @interface IExecutor
 * @brief Abstract interface for task execution systems
 *
 * This interface defines the contract for any task executor implementation,
 * allowing modules to work with different threading backends without
 * direct dependencies.
 *
 * Extended with job-based execution support for better control and testability.
 *
 * @code
 * // Submit a task to an executor
 * std::shared_ptr<IExecutor> executor = provider->get_executor();
 * executor->execute([] { std::cout << "Hello from thread pool\n"; });
 *
 * // Submit a delayed task
 * executor->execute_delayed(std::chrono::seconds(5),
 *     [] { std::cout << "Delayed task\n"; });
 * @endcode
 */
class IExecutor {
public:
    virtual ~IExecutor() = default;

    // ===== Job-based execution =====

    /**
     * @brief Execute a job with Result-based error handling
     * @param job The job to execute
     * @return Result containing future or error
     *
     * Job-based execution provides better control and testability
     */
    virtual Result<std::future<void>> execute(std::unique_ptr<IJob>&& job) = 0;

    /**
     * @brief Execute a job with delay
     * @param job The job to execute
     * @param delay The delay before execution
     * @return Result containing future or error
     */
    virtual Result<std::future<void>> execute_delayed(
        std::unique_ptr<IJob>&& job,
        std::chrono::milliseconds delay) = 0;

    /**
     * @brief Execute a job without allocating or returning a future (fire-and-forget)
     * @param job The job to execute
     * @return VoidResult indicating submission success or error
     */
    virtual VoidResult execute_detached(std::unique_ptr<IJob>&& job) {
        auto result = execute(std::move(job));
        if (result.is_ok()) {
            return VoidResult::ok({});
        }
        return VoidResult::err(std::move(result).error());
    }

    // ===== Status and control =====

    /**
     * @brief Get the number of worker threads
     * @return Number of available workers
     */
    virtual size_t worker_count() const = 0;

    /**
     * @brief Check if the executor is running
     * @return true if running, false otherwise
     */
    virtual bool is_running() const = 0;

    /**
     * @brief Get the number of pending tasks
     * @return Number of tasks waiting to be executed
     */
    virtual size_t pending_tasks() const = 0;

    /**
     * @brief Shutdown the executor gracefully
     * @param wait_for_completion Wait for all pending tasks to complete
     */
    virtual void shutdown(bool wait_for_completion = true) = 0;
};

/**
 * @brief Factory function type for creating executor instances.
 */
using ExecutorFactory = std::function<std::shared_ptr<IExecutor>()>;

/**
 * @interface IExecutorProvider
 * @brief Interface for modules that provide executor implementations.
 */
class IExecutorProvider {
public:
    virtual ~IExecutorProvider() = default;

    /**
     * @brief Get the default executor instance
     * @return Shared pointer to the executor
     */
    virtual std::shared_ptr<IExecutor> get_executor() = 0;

    /**
     * @brief Create a new executor with specific configuration
     * @param worker_count Number of worker threads
     * @return Shared pointer to the new executor
     */
    virtual std::shared_ptr<IExecutor> create_executor(size_t worker_count) = 0;
};

} // namespace interfaces
} // namespace kcenon::common
