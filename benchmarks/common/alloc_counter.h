// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// Copyright (c) 2026, 🍀☀🌕🌥 🌊
// See the LICENSE file in the project root for full license information.

#pragma once

#include <benchmark/benchmark.h>

#include <cstdint>

namespace kcenon::bench {

/**
 * @brief Snapshot of heap allocations observed on the current thread.
 */
struct alloc_snapshot {
    std::uint64_t allocs{0};
    std::uint64_t bytes{0};
};

/**
 * @brief Reset counters and start thread-local allocation tracking.
 */
void start_alloc_tracking() noexcept;

/**
 * @brief Stop thread-local allocation tracking and return captured totals.
 */
alloc_snapshot stop_alloc_tracking() noexcept;

/**
 * @brief Return true if allocation tracking is currently active on this thread.
 */
bool is_alloc_tracking_active() noexcept;

/**
 * @brief RAII scope guard that records Track A deterministic counters into benchmark::State.
 *
 * Emits `allocs_per_op`, `bytes_per_op`, and optionally `zero_alloc_expected`
 * in the destructor after stopping allocation tracking so Google Benchmark's
 * internal counter map updates are excluded from the measurement.
 */
class scoped_alloc_counter {
public:
    explicit scoped_alloc_counter(benchmark::State& state,
                                  bool zero_alloc_expected = false) noexcept
        : state_(state), zero_alloc_expected_(zero_alloc_expected) {
        start_alloc_tracking();
    }

    ~scoped_alloc_counter() {
        // Stop tracking BEFORE mutating state_.counters so Google Benchmark's
        // internal map/string allocations are never attributed to the benchmark.
        const alloc_snapshot snap = stop_alloc_tracking();
        const double iters = state_.iterations() > 0
                                 ? static_cast<double>(state_.iterations())
                                 : 1.0;
        state_.counters["allocs_per_op"] = static_cast<double>(snap.allocs) / iters;
        state_.counters["bytes_per_op"] = static_cast<double>(snap.bytes) / iters;
        if (zero_alloc_expected_) {
            state_.counters["zero_alloc_expected"] = 1.0;
        }
    }

    scoped_alloc_counter(const scoped_alloc_counter&) = delete;
    scoped_alloc_counter& operator=(const scoped_alloc_counter&) = delete;
    scoped_alloc_counter(scoped_alloc_counter&&) = delete;
    scoped_alloc_counter& operator=(scoped_alloc_counter&&) = delete;

private:
    benchmark::State& state_;
    bool zero_alloc_expected_;
};

}  // namespace kcenon::bench
