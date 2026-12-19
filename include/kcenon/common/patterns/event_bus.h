// SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
// Copyright (c) 2025, 🍀☀🌕🌥 🌊
// See the LICENSE file in the project root for full license information.

/**
 * @file event_bus.h
 * @brief Event bus abstraction and common events.
 *
 * This header provides a standalone event bus implementation that can be used
 * across modules without external dependencies. The simple_event_bus provides
 * a thread-safe, synchronous publish/subscribe mechanism for inter-module
 * communication.
 *
 * Other systems (like monitoring_system) can extend or wrap this implementation
 * if they need additional features like async processing or advanced filtering.
 *
 * Example:
 * @code
 * auto& bus = common::get_event_bus();
 * bus.publish(common::events::module_started_event{"network_system"});
 * @endcode
 */

#pragma once

#include <string>
#include <chrono>
#include <cstdint>
#include <functional>
#include <memory>
#include <mutex>
#include <shared_mutex>
#include <atomic>
#include <unordered_map>
#include <algorithm>
#include <vector>
#include <typeinfo>
#include <typeindex>
#include <concepts>

// Include C++20 concepts for type validation
#include <kcenon/common/concepts/event.h>

// Provide a simple standalone implementation
// Note: monitoring_system can extend or wrap this if needed

namespace kcenon::common {
namespace detail {
    // Version identifier for ABI compatibility checking
    // This ensures that object files compiled with different macro definitions
    // cannot be linked together, preventing subtle runtime errors.
    constexpr int event_bus_abi_version = 1;  // Standalone implementation

    /**
     * @brief Generate unique type ID for each event type using std::type_index
     *
     * IMPLEMENTATION:
     * ===============
     * This implementation uses std::type_index and std::hash to generate consistent
     * type IDs across all translation units. Unlike counter-based approaches, this
     * ensures that the same event type always receives the same ID regardless of
     * instantiation order.
     *
     * BENEFITS:
     * - Consistent IDs across translation units (TUs)
     * - No initialization order dependencies
     * - Type-safe without relying on manual registration
     * - Events published in one TU will correctly match handlers in another TU
     *
     * THREAD SAFETY:
     * - The hash is computed once per type and cached in a static variable
     * - C++11 guarantees thread-safe static local initialization
     * - No race conditions or synchronization needed
     *
     * COMPATIBILITY:
     * - Requires RTTI (typeid support)
     * - Hash collision risk is negligible (std::hash quality)
     * - IDs are stable across program runs on the same platform/compiler
     *
     * NOTE:
     * For RTTI-free environments, consider enabling ENABLE_MONITORING_INTEGRATION
     * which provides alternative type identification mechanisms.
     */
    template<typename T>
    struct event_type_id {
        static size_t id() {
            // Use std::type_index hash for deterministic, consistent IDs
            static const size_t type_id = std::hash<std::type_index>{}(std::type_index(typeid(T)));
            return type_id;
        }
    };
} // namespace detail

    // Public API - expose detail::event_type_id for backward compatibility
    using detail::event_type_id;

    enum class event_priority {
        low = 0,
        normal = 1,
        high = 2
    };

    /**
     * @brief Type alias for subscription ID
     */
    using subscription_id = uint64_t;

    /**
     * @struct event
     * @brief Generic event structure for the event bus
     */
    struct event {
        std::string type_;
        std::string data_;

        event() = default;
        event(const std::string& type, const std::string& data = "")
            : type_(type), data_(data) {}

        void set_type(const std::string& type) { type_ = type; }
        void set_data(const std::string& data) { data_ = data; }
        std::string get_type() const { return type_; }
        std::string get_data() const { return data_; }
    };

    /**
     * @class simple_event_bus
     * @brief Simple synchronous event bus for testing when monitoring is disabled.
     *
     * Thread-safety: This class is thread-safe using a mutex to protect
     * subscription management and event dispatch.
     *
     * Note: This implementation avoids RTTI by using template-based type IDs.
     *
     * @code
     * simple_event_bus bus;
     *
     * // Subscribe to an event type
     * auto id = bus.subscribe<events::module_started_event>(
     *     [](const events::module_started_event& e) {
     *         std::cout << "Module started: " << e.module_name << "\n";
     *     });
     *
     * // Publish an event
     * bus.publish(events::module_started_event{"network_system"});
     *
     * // Unsubscribe when done
     * bus.unsubscribe(id);
     * @endcode
     */
    class simple_event_bus {
    public:
        /**
         * @brief Type for error callback function
         *
         * This callback is invoked when an exception occurs in an event handler
         * or when a type mismatch is detected. The callback receives:
         * - error_message: Description of what went wrong
         * - event_type_id: The type ID of the event being processed
         * - handler_id: The subscription ID of the failing handler
         */
        using error_callback_t = std::function<void(const std::string& error_message,
                                                     size_t event_type_id,
                                                     uint64_t handler_id)>;

        /**
         * @brief Publish an event to all subscribed handlers.
         * @tparam EventType The event type (must satisfy concepts::EventType)
         * @param evt The event to publish
         * @param priority Event priority (default: normal)
         *
         * @note Uses C++20 concepts for compile-time type validation.
         */
        template<concepts::EventType EventType>
        void publish(const EventType& evt, event_priority = event_priority::normal) {
            // Snapshot immutable subscriber list pointer and error callback under shared lock,
            // then release before invoking handlers for reentrancy and zero per-publish allocs.
            const auto type_id = event_type_id<EventType>::id();
            handler_list_ptr list;
            error_callback_ptr error_cb;
            {
                std::shared_lock<std::shared_mutex> lock(mutex_);
                auto it = handlers_.find(type_id);
                if (it == handlers_.end() || !it->second || it->second->empty()) {
                    return;
                }
                list = it->second;
                error_cb = error_callback_;
            }

            // Invoke handlers outside the lock -- safe for reentrancy
            for (const auto& entry : *list) {
                try {
                    if (entry.expected_type_id != type_id) {
                        if (error_cb && *error_cb) {
                            (*error_cb)("Type ID mismatch detected in event handler",
                                        type_id, entry.id);
                        }
                        continue;
                    }

                    if (entry.handler) {
                        entry.handler(static_cast<const void*>(&evt));
                    }
                } catch (const std::exception& e) {
                    if (error_cb && *error_cb) {
                        std::string error_msg = "Exception in event handler: ";
                        error_msg += e.what();
                        (*error_cb)(error_msg, type_id, entry.id);
                    }
                } catch (...) {
                    if (error_cb && *error_cb) {
                        (*error_cb)("Unknown exception in event handler",
                                    type_id, entry.id);
                    }
                }
            }
        }

        // For generic event (overload for type deduction)
        void publish(event&& evt, event_priority = event_priority::normal) {
            const auto type_id = event_type_id<event>::id();
            handler_list_ptr list;
            error_callback_ptr error_cb;
            {
                std::shared_lock<std::shared_mutex> lock(mutex_);
                auto it = handlers_.find(type_id);
                if (it == handlers_.end() || !it->second || it->second->empty()) {
                    return;
                }
                list = it->second;
                error_cb = error_callback_;
            }

            // Invoke handlers outside the lock -- safe for reentrancy
            for (const auto& entry : *list) {
                try {
                    if (entry.expected_type_id != type_id) {
                        if (error_cb && *error_cb) {
                            (*error_cb)("Type ID mismatch detected in event handler",
                                        type_id, entry.id);
                        }
                        continue;
                    }

                    if (entry.handler) {
                        entry.handler(static_cast<const void*>(&evt));
                    }
                } catch (const std::exception& e) {
                    if (error_cb && *error_cb) {
                        std::string error_msg = "Exception in event handler: ";
                        error_msg += e.what();
                        (*error_cb)(error_msg, type_id, entry.id);
                    }
                } catch (...) {
                    if (error_cb && *error_cb) {
                        (*error_cb)("Unknown exception in event handler",
                                    type_id, entry.id);
                    }
                }
            }
        }

        /**
         * @brief Subscribe to events of a specific type.
         * @tparam EventType The event type (must satisfy concepts::EventType)
         * @tparam HandlerFunc The handler function type (must satisfy concepts::EventHandler)
         * @param func The handler function to call when the event is published
         * @return Subscription ID for later unsubscription
         *
         * @note Uses C++20 concepts for compile-time type validation.
         */
        template<concepts::EventType EventType, concepts::EventHandler<EventType> HandlerFunc>
        uint64_t subscribe(HandlerFunc&& func) {
            auto id = next_id_.fetch_add(1, std::memory_order_relaxed);
            auto type_id = event_type_id<EventType>::id();

            subscription_info info;
            info.id = id;
            info.expected_type_id = type_id;
            // Single type-erasure lambda avoids nested std::function allocations
            info.handler = [f = std::forward<HandlerFunc>(func)](const void* evt_ptr) mutable {
                f(*static_cast<const EventType*>(evt_ptr));
            };

            std::unique_lock<std::shared_mutex> lock(mutex_);
            auto existing_it = handlers_.find(type_id);
            auto next_list = (existing_it != handlers_.end() && existing_it->second)
                ? std::make_shared<handler_list>(*existing_it->second)
                : std::make_shared<handler_list>();
            next_list->push_back(std::move(info));
            handlers_[type_id] = std::move(next_list);
            id_to_type_[id] = type_id;

            return id;
        }

        // Non-template overload for generic event
        uint64_t subscribe(std::function<void(const event&)>&& func) {
            auto id = next_id_.fetch_add(1, std::memory_order_relaxed);
            auto type_id = event_type_id<event>::id();

            subscription_info info;
            info.id = id;
            info.expected_type_id = type_id;
            info.handler = [f = std::move(func)](const void* evt_ptr) {
                f(*static_cast<const event*>(evt_ptr));
            };

            std::unique_lock<std::shared_mutex> lock(mutex_);
            auto existing_it = handlers_.find(type_id);
            auto next_list = (existing_it != handlers_.end() && existing_it->second)
                ? std::make_shared<handler_list>(*existing_it->second)
                : std::make_shared<handler_list>();
            next_list->push_back(std::move(info));
            handlers_[type_id] = std::move(next_list);
            id_to_type_[id] = type_id;

            return id;
        }

        /**
         * @brief Subscribe to events with a filter function.
         * @tparam EventType The event type (must satisfy concepts::EventType)
         * @tparam HandlerFunc The handler function type (must satisfy concepts::EventHandler)
         * @tparam FilterFunc The filter function type (must satisfy concepts::EventFilter)
         * @param func The handler function to call when the event passes the filter
         * @param filter The filter function to determine if the handler should be called
         * @return Subscription ID for later unsubscription
         *
         * @note The filter function is called before the handler. If it returns false,
         *       the handler is not invoked. This allows for efficient event filtering
         *       without creating multiple event types.
         * @note Uses C++20 concepts for compile-time type validation.
         */
        template<concepts::EventType EventType,
                 concepts::EventHandler<EventType> HandlerFunc,
                 concepts::EventFilter<EventType> FilterFunc>
        uint64_t subscribe_filtered(HandlerFunc&& func, FilterFunc&& filter) {
            // Create a wrapped handler that includes the filtering logic
            auto wrapped_handler = [f = std::forward<HandlerFunc>(func),
                                   flt = std::forward<FilterFunc>(filter)]
                                  (const EventType& evt) {
                // Only call the handler if the filter passes
                if (flt(evt)) {
                    f(evt);
                }
            };

            // Subscribe with the wrapped handler
            return subscribe<EventType>(std::move(wrapped_handler));
        }

        // Non-template overload for generic event filtering
        uint64_t subscribe_filtered(
            std::function<void(const event&)>&& func,
            std::function<bool(const event&)>&& filter) {
            // Create a wrapped handler that includes the filtering logic
            auto wrapped_handler = [f = std::move(func),
                                   flt = std::move(filter)]
                                  (const event& evt) {
                // Only call the handler if the filter passes
                if (flt(evt)) {
                    f(evt);
                }
            };

            return subscribe(std::move(wrapped_handler));
        }

        void unsubscribe(uint64_t id) {
            std::unique_lock<std::shared_mutex> lock(mutex_);

            auto id_it = id_to_type_.find(id);
            if (id_it == id_to_type_.end()) {
                return;
            }
            const auto type_id = id_it->second;
            id_to_type_.erase(id_it);

            auto handler_it = handlers_.find(type_id);
            if (handler_it == handlers_.end() || !handler_it->second) {
                return;
            }

            const auto& old_list = *handler_it->second;
            if (old_list.size() <= 1) {
                if (old_list.size() == 1 && old_list.front().id == id) {
                    handlers_.erase(handler_it);
                }
                return;
            }

            auto next_list = std::make_shared<handler_list>();
            next_list->reserve(old_list.size() - 1);
            for (const auto& entry : old_list) {
                if (entry.id != id) {
                    next_list->push_back(entry);
                }
            }
            if (next_list->empty()) {
                handlers_.erase(handler_it);
            } else {
                handler_it->second = std::move(next_list);
            }
        }

        void start() { running_ = true; }
        void stop() { running_ = false; }
        bool is_running() const { return running_; }

        /**
         * @brief Set the error callback for handler exceptions and type mismatches
         *
         * This callback will be invoked whenever:
         * - An exception is thrown by an event handler
         * - A type ID mismatch is detected (should never happen in correct usage)
         *
         * The error callback is useful for logging and debugging handler issues
         * without stopping the processing of other handlers.
         *
         * @param callback The callback function to invoke on errors
         *
         * Example usage:
         * @code
         * auto& bus = simple_event_bus::instance();
         * bus.set_error_callback([](const std::string& msg, size_t type_id, uint64_t handler_id) {
         *     std::cerr << "Event bus error [type=" << type_id
         *               << ", handler=" << handler_id << "]: " << msg << std::endl;
         * });
         * @endcode
         */
        void set_error_callback(error_callback_t callback) {
            auto ptr = callback
                ? std::make_shared<const error_callback_t>(std::move(callback))
                : nullptr;
            std::unique_lock<std::shared_mutex> lock(mutex_);
            error_callback_ = std::move(ptr);
        }

        /**
         * @brief Clear the error callback
         */
        void clear_error_callback() {
            std::unique_lock<std::shared_mutex> lock(mutex_);
            error_callback_.reset();
        }

        /**
         * @brief Get the singleton instance (thread-safe via C++11 magic statics)
         * @return Reference to the singleton instance
         */
        static simple_event_bus& instance() {
            static simple_event_bus instance;
            return instance;
        }

    private:
        struct subscription_info {
            uint64_t id;
            size_t expected_type_id;  // Type safety: store expected type ID
            std::function<void(const void*)> handler;
        };

        using handler_list = std::vector<subscription_info>;
        using handler_list_ptr = std::shared_ptr<const handler_list>;
        using error_callback_ptr = std::shared_ptr<const error_callback_t>;

        mutable std::shared_mutex mutex_;
        std::unordered_map<size_t, handler_list_ptr> handlers_;
        std::unordered_map<uint64_t, size_t> id_to_type_;
        std::atomic<uint64_t> next_id_{1};
        std::atomic<bool> running_{true};
        error_callback_ptr error_callback_;  // Immutable CoW callback pointer
    };

    using event_bus = simple_event_bus;

    template<typename T>
    using event_handler = std::function<void(const T&)>;

    /**
     * @brief Access the global event bus instance.
     * @return Reference to the singleton event bus
     */
    inline simple_event_bus& get_event_bus() {
        return simple_event_bus::instance();
    }
}

// ABI compatibility check functions
namespace kcenon::common {
namespace detail {
    /**
     * @brief Get the ABI version of the event_bus implementation
     *
     * This function is used to detect ABI incompatibilities at link time.
     * The ABI version ensures that all linked modules use the same event_bus
     * implementation, preventing subtle runtime errors.
     *
     * @return The ABI version number (currently 1 for standalone implementation)
     */
    inline constexpr int get_event_bus_abi_version() {
        return event_bus_abi_version;
    }
} // namespace detail

    /**
     * @brief Verify ABI compatibility between modules
     *
     * Call this function during initialization to verify that all linked modules
     * were compiled with the same event_bus configuration. This helps catch
     * subtle bugs caused by mixing object files compiled with different settings.
     *
     * @param expected_version The ABI version your module expects
     * @return true if compatible, false otherwise
     *
     * Example usage:
     * @code
     * // In your module initialization:
     * if (!common::verify_event_bus_abi(common::detail::event_bus_abi_version)) {
     *     // Handle ABI mismatch error
     *     throw std::runtime_error("Event bus ABI mismatch detected!");
     * }
     * @endcode
     */
    inline bool verify_event_bus_abi(int expected_version) {
        return detail::get_event_bus_abi_version() == expected_version;
    }
} // namespace kcenon::common

// Common event types that can be used across modules
namespace kcenon::common {
namespace events {

/**
 * @struct module_started_event
 * @brief Event published when a module starts.
 */
struct module_started_event {
    std::string module_name;
    std::chrono::steady_clock::time_point timestamp;

    module_started_event(const std::string& name)
        : module_name(name),
          timestamp(std::chrono::steady_clock::now()) {}
};

/**
 * @struct module_stopped_event
 * @brief Event published when a module stops.
 */
struct module_stopped_event {
    std::string module_name;
    std::chrono::steady_clock::time_point timestamp;

    module_stopped_event(const std::string& name)
        : module_name(name),
          timestamp(std::chrono::steady_clock::now()) {}
};

/**
 * @struct error_event
 * @brief Event published when an error occurs.
 */
struct error_event {
    std::string module_name;
    std::string error_message;
    int error_code;
    std::chrono::steady_clock::time_point timestamp;

    error_event(const std::string& module, const std::string& message, int code)
        : module_name(module), error_message(message), error_code(code),
          timestamp(std::chrono::steady_clock::now()) {}
};

/**
 * @struct metric_event
 * @brief Event for publishing metrics.
 */
struct metric_event {
    std::string name;
    double value;
    std::string unit;
    std::chrono::steady_clock::time_point timestamp;

    metric_event(const std::string& n, double v, const std::string& u = "")
        : name(n), value(v), unit(u),
          timestamp(std::chrono::steady_clock::now()) {}
};

} // namespace events
} // namespace kcenon::common
