// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// Copyright (c) 2026, 🍀☀🌕🌥 🌊
// See the LICENSE file in the project root for full license information.

// Note: Intentionally includes standard headers only (never <benchmark/benchmark.h>)
// so global operator new/delete hooks remain decoupled from Google Benchmark internals.
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <new>

#if defined(_WIN32)
#include <malloc.h>
#endif

namespace kcenon::bench {

struct alloc_snapshot {
    std::uint64_t allocs{0};
    std::uint64_t bytes{0};
};

namespace {

thread_local bool g_tracking = false;
thread_local std::uint64_t g_allocs = 0;
thread_local std::uint64_t g_bytes = 0;

inline void record_alloc(std::size_t bytes) noexcept {
    if (g_tracking) {
        ++g_allocs;
        g_bytes += static_cast<std::uint64_t>(bytes);
    }
}

inline void* unaligned_malloc_nothrow(std::size_t size) noexcept {
    const std::size_t req = size == 0 ? 1 : size;
    void* ptr = std::malloc(req);
    if (ptr != nullptr) {
        record_alloc(size);
    }
    return ptr;
}

inline void* unaligned_malloc_throwing(std::size_t size) {
    const std::size_t req = size == 0 ? 1 : size;
    while (true) {
        if (void* ptr = std::malloc(req)) {
            record_alloc(size);
            return ptr;
        }
        std::new_handler handler = std::get_new_handler();
        if (handler == nullptr) {
            throw std::bad_alloc();
        }
        handler();
    }
}

inline void* aligned_malloc_impl(std::size_t size, std::size_t alignment) noexcept {
    const std::size_t req_size = size == 0 ? 1 : size;
    const std::size_t req_align = std::max(alignment, sizeof(void*));
#if defined(_WIN32)
    return _aligned_malloc(req_size, req_align);
#else
    void* ptr = nullptr;
    if (::posix_memalign(&ptr, req_align, req_size) != 0) {
        return nullptr;
    }
    return ptr;
#endif
}

inline void aligned_free_impl(void* ptr) noexcept {
#if defined(_WIN32)
    _aligned_free(ptr);
#else
    std::free(ptr);
#endif
}

inline void* aligned_malloc_nothrow(std::size_t size, std::align_val_t al) noexcept {
    void* ptr = aligned_malloc_impl(size, static_cast<std::size_t>(al));
    if (ptr != nullptr) {
        record_alloc(size);
    }
    return ptr;
}

inline void* aligned_malloc_throwing(std::size_t size, std::align_val_t al) {
    const auto alignment = static_cast<std::size_t>(al);
    while (true) {
        if (void* ptr = aligned_malloc_impl(size, alignment)) {
            record_alloc(size);
            return ptr;
        }
        std::new_handler handler = std::get_new_handler();
        if (handler == nullptr) {
            throw std::bad_alloc();
        }
        handler();
    }
}

}  // namespace

void start_alloc_tracking() noexcept {
    g_allocs = 0;
    g_bytes = 0;
    g_tracking = true;
}

alloc_snapshot stop_alloc_tracking() noexcept {
    g_tracking = false;
    return alloc_snapshot{g_allocs, g_bytes};
}

bool is_alloc_tracking_active() noexcept {
    return g_tracking;
}

}  // namespace kcenon::bench

void* operator new(std::size_t size) {
    return kcenon::bench::unaligned_malloc_throwing(size);
}

void* operator new[](std::size_t size) {
    return kcenon::bench::unaligned_malloc_throwing(size);
}

void* operator new(std::size_t size, const std::nothrow_t&) noexcept {
    return kcenon::bench::unaligned_malloc_nothrow(size);
}

void* operator new[](std::size_t size, const std::nothrow_t&) noexcept {
    return kcenon::bench::unaligned_malloc_nothrow(size);
}

void* operator new(std::size_t size, std::align_val_t al) {
    return kcenon::bench::aligned_malloc_throwing(size, al);
}

void* operator new[](std::size_t size, std::align_val_t al) {
    return kcenon::bench::aligned_malloc_throwing(size, al);
}

void* operator new(std::size_t size, std::align_val_t al, const std::nothrow_t&) noexcept {
    return kcenon::bench::aligned_malloc_nothrow(size, al);
}

void* operator new[](std::size_t size, std::align_val_t al, const std::nothrow_t&) noexcept {
    return kcenon::bench::aligned_malloc_nothrow(size, al);
}

void operator delete(void* ptr) noexcept {
    std::free(ptr);
}

void operator delete[](void* ptr) noexcept {
    std::free(ptr);
}

void operator delete(void* ptr, std::size_t) noexcept {
    std::free(ptr);
}

void operator delete[](void* ptr, std::size_t) noexcept {
    std::free(ptr);
}

void operator delete(void* ptr, const std::nothrow_t&) noexcept {
    std::free(ptr);
}

void operator delete[](void* ptr, const std::nothrow_t&) noexcept {
    std::free(ptr);
}

void operator delete(void* ptr, std::align_val_t) noexcept {
    kcenon::bench::aligned_free_impl(ptr);
}

void operator delete[](void* ptr, std::align_val_t) noexcept {
    kcenon::bench::aligned_free_impl(ptr);
}

void operator delete(void* ptr, std::size_t, std::align_val_t) noexcept {
    kcenon::bench::aligned_free_impl(ptr);
}

void operator delete[](void* ptr, std::size_t, std::align_val_t) noexcept {
    kcenon::bench::aligned_free_impl(ptr);
}

void operator delete(void* ptr, std::align_val_t, const std::nothrow_t&) noexcept {
    kcenon::bench::aligned_free_impl(ptr);
}

void operator delete[](void* ptr, std::align_val_t, const std::nothrow_t&) noexcept {
    kcenon::bench::aligned_free_impl(ptr);
}
