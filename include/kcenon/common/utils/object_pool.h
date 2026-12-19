// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// Copyright (c) 2025, 🍀☀🌕🌥 🌊
// See the LICENSE file in the project root for full license information.

/**
 * @file object_pool.h
 * @brief Thread-safe object pool reusing raw storage for expensive objects.
 *
 * Allocates raw memory once, performs placement-new on acquisition,
 * and destructs (but does not deallocate) on release. Reduces allocation
 * overhead for frequently created/destroyed objects.
 */

#pragma once

#include <cstddef>
#include <memory>
#include <mutex>
#include <utility>
#include <new>
#include <vector>

namespace kcenon::common::utils {

/**
 * @brief Thread-safe object pool that reuses raw storage for expensive objects.
 *
 * The pool allocates contiguous aligned memory slabs and performs placement-new
 * construction on acquisition. Objects are destructed when released, but the
 * underlying storage is retained for fast reuse.
 */
template<typename T>
class ObjectPool;

/**
 * @brief Zero-overhead deleter for ObjectPool-managed objects.
 *
 * Replaces std::function<void(T*)> to avoid the heap allocation
 * that std::function requires for type-erased callables.
 */
template<typename T>
struct PoolDeleter {
    ObjectPool<T>* pool = nullptr;
    void operator()(T* ptr) const noexcept {
        if (pool) {
            pool->release(ptr);
        }
    }
};

template<typename T>
class ObjectPool {
public:
    using value_type = T;
    using deleter_type = PoolDeleter<T>;
    using pointer_type = std::unique_ptr<T, deleter_type>;

    /**
     * @brief Construct an object pool with the specified growth factor.
     * @param growth Number of objects to pre-allocate per expansion (minimum 1).
     */
    explicit ObjectPool(std::size_t growth = 32)
        : growth_(growth == 0 ? 1 : growth) {}

    /**
     * @brief Acquire an object constructed with the provided arguments.
     * @param reused Optional pointer that receives whether an existing block was reused.
     * @param args Arguments forwarded to the object's constructor.
     * @return A unique_ptr to the acquired object with a custom deleter that returns it to the pool.
     */
    template<typename... Args>
    pointer_type acquire(bool* reused, Args&&... args) {
        T* raw = nullptr;
        bool reused_local = false;
        {
            std::lock_guard<std::mutex> lock(mutex_);
            if (free_list_.empty()) {
                allocate_block_unlocked(growth_);
            } else {
                reused_local = true;
            }

            raw = free_list_.back();
            free_list_.pop_back();
        }

        if (reused) {
            *reused = reused_local;
        }

        try {
            new (static_cast<void*>(raw)) T(std::forward<Args>(args)...);
        } catch (...) {
            std::lock_guard<std::mutex> lock(mutex_);
            free_list_.push_back(raw);
            throw;
        }
        return pointer_type(raw, deleter_type{this});
    }

    template<typename... Args>
    pointer_type acquire(Args&&... args) {
        return acquire(static_cast<bool*>(nullptr), std::forward<Args>(args)...);
    }

    /**
     * @brief Return raw storage to the pool (destructor already run).
     */
    void release(T* ptr) noexcept {
        if (!ptr) {
            return;
        }

        ptr->~T();
        std::lock_guard<std::mutex> lock(mutex_);
        free_list_.push_back(ptr);
    }

    /**
     * @brief Add @p count additional blocks to the pool.
     */
    void reserve(std::size_t count) {
        if (count == 0) {
            return;
        }
        std::lock_guard<std::mutex> lock(mutex_);
        allocate_block_unlocked(count);
    }

    /**
     * @brief Destroy all cached instances and release memory.
     */
    void clear() {
        std::lock_guard<std::mutex> lock(mutex_);
        free_list_.clear();
        storage_.clear();
    }

    [[nodiscard]] std::size_t available() const {
        std::lock_guard<std::mutex> lock(mutex_);
        return free_list_.size();
    }

private:
    static constexpr std::size_t kAlignment =
        alignof(T) > alignof(std::max_align_t) ? alignof(T) : alignof(std::max_align_t);
    static constexpr std::size_t kStride =
        ((sizeof(T) + kAlignment - 1) / kAlignment) * kAlignment;

    struct SlabDelete {
        void operator()(std::byte* ptr) const noexcept {
            ::operator delete(static_cast<void*>(ptr), std::align_val_t{kAlignment});
        }
    };
    using SlabPtr = std::unique_ptr<std::byte[], SlabDelete>;

    void allocate_block_unlocked(std::size_t count) {
        SlabPtr slab(static_cast<std::byte*>(
            ::operator new(count * kStride, std::align_val_t{kAlignment})));
        free_list_.reserve(free_list_.size() + count);
        std::byte* base = slab.get();
        // Push in reverse so LIFO acquire yields cache-friendly sequential slots.
        for (std::size_t i = count; i > 0; --i) {
            free_list_.push_back(reinterpret_cast<T*>(base + (i - 1) * kStride));
        }
        storage_.push_back(std::move(slab));
    }

    std::size_t growth_;
    mutable std::mutex mutex_;
    std::vector<T*> free_list_;
    std::vector<SlabPtr> storage_;
};

} // namespace kcenon::common::utils
