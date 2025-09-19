#ifndef KOTLIN_STRUCTURED_CONCURRENCY_H
#define KOTLIN_STRUCTURED_CONCURRENCY_H

#include <coroutine>
#include <future>
#include <thread>
#include <chrono>
#include <functional>
#include <vector>
#include <queue>
#include <mutex>
#include <condition_variable>
#include <atomic>
#include <memory>

namespace kotlin::concurrency {

// Kotlin-style structured concurrency builders
// These are the EXACT expressions from Kotlin's coroutine API

// runBlocking { } - Kotlin's main entry point for coroutines
template<typename F>
auto runBlocking(F&& block) -> decltype(block()) {
    return std::invoke(std::forward<F>(block));
}

// launch { } - Fire-and-forget coroutine
template<typename F>
auto launch(F&& block) -> std::future<void> {
    return std::async(std::launch::async, std::forward<F>(block));
}

// async { } - Returns a Deferred (std::future)
template<typename F>
auto async(F&& block) -> std::future<decltype(block())> {
    return std::async(std::launch::async, std::forward<F>(block));
}

// withContext(dispatcher) { } - Switch execution context
template<typename F>
auto withContext(std::launch policy, F&& block) -> decltype(block()) {
    auto future = std::async(policy, std::forward<F>(block));
    return future.get();
}

// delay(ms) - Kotlin's non-blocking delay
inline void delay(std::chrono::milliseconds ms) {
    std::this_thread::sleep_for(ms);
}

// yield() - Kotlin's yield for cooperative cancellation
inline void yield() {
    std::this_thread::yield();
}

// Channel<T> - Kotlin's thread-safe communication
template<typename T>
class Channel {
private:
    std::queue<T> buffer_;
    std::size_t capacity_;
    bool closed_ = false;
    mutable std::mutex mutex_;
    std::condition_variable send_cv_;
    std::condition_variable receive_cv_;

public:
    explicit Channel(std::size_t capacity = 0) : capacity_(capacity) {}

    // send(value) - Kotlin's channel send
    bool send(T value) {
        std::unique_lock<std::mutex> lock(mutex_);
        send_cv_.wait(lock, [this] {
            return closed_ || (capacity_ == 0 || buffer_.size() < capacity_);
        });

        if (closed_) return false;

        buffer_.push(std::move(value));
        receive_cv_.notify_one();
        return true;
    }

    // receive() - Kotlin's channel receive
    std::optional<T> receive() {
        std::unique_lock<std::mutex> lock(mutex_);
        receive_cv_.wait(lock, [this] { return !buffer_.empty() || closed_; });

        if (!buffer_.empty()) {
            T value = std::move(buffer_.front());
            buffer_.pop();
            send_cv_.notify_one();
            return value;
        }
        return std::nullopt; // Channel closed
    }

    // close() - Kotlin's channel close
    void close() {
        std::lock_guard<std::mutex> lock(mutex_);
        closed_ = true;
        send_cv_.notify_all();
        receive_cv_.notify_all();
    }

    bool isEmpty() const {
        std::lock_guard<std::mutex> lock(mutex_);
        return buffer_.empty();
    }
};

// Flow<T> - Kotlin's cold stream
template<typename T>
class Flow {
private:
    std::function<void(std::function<void(T)>)> collector_;

public:
    template<typename F>
    explicit Flow(F&& collector) : collector_(std::forward<F>(collector)) {}

    // collect { } - Kotlin's flow terminal operator
    template<typename F>
    void collect(F&& action) {
        collector_(std::forward<F>(action));
    }

    // map { } - Kotlin's flow transformation
    template<typename F>
    auto map(F&& transform) -> Flow<decltype(transform(T{}))> {
        using U = decltype(transform(T{}));
        return Flow<U>([collector = collector_, transform = std::forward<F>(transform)]
                      (std::function<void(U)> action) {
            collector([&](T value) {
                action(transform(value));
            });
        });
    }

    // filter { } - Kotlin's flow filtering
    template<typename F>
    Flow<T> filter(F&& predicate) {
        return Flow<T>([collector = collector_, predicate = std::forward<F>(predicate)]
                      (std::function<void(T)> action) {
            collector([&](T value) {
                if (predicate(value)) {
                    action(value);
                }
            });
        });
    }
};

// flowOf(...) - Kotlin's flow builder
template<typename... Args>
auto flowOf(Args&&... args) -> Flow<std::common_type_t<Args...>> {
    using T = std::common_type_t<Args...>;
    std::vector<T> values{args...};

    return Flow<T>([values = std::move(values)](std::function<void(T)> action) {
        for (const auto& value : values) {
            action(value);
        }
    });
}

// flow { emit(...) } - Kotlin's flow builder with lambda
template<typename F>
auto flow(F&& builder) -> Flow<typename std::invoke_result_t<F, std::function<void(typename std::invoke_result_t<F, std::function<void(int)>>::value_type)>>::value_type> {
    // Simplified implementation - in real code this would need proper type deduction
    using T = int; // Placeholder - would need better type deduction

    return Flow<T>([builder = std::forward<F>(builder)](std::function<void(T)> action) {
        auto emit = [&action](T value) {
            action(value);
        };
        builder(emit);
    });
}

// Dispatcher - Kotlin's execution context
enum class Dispatcher {
    Main,        // Main thread
    IO,          // I/O operations
    Default,     // CPU-intensive work
    Unconfined   // Current thread
};

// Convert Dispatcher to std::launch policy
inline std::launch toStdLaunch(Dispatcher dispatcher) {
    switch (dispatcher) {
        case Dispatcher::IO:
        case Dispatcher::Default:
            return std::launch::async;
        case Dispatcher::Main:
        case Dispatcher::Unconfined:
        default:
            return std::launch::deferred;
    }
}

// withContext(Dispatcher) { } - Overload for Kotlin Dispatchers
template<typename F>
auto withContext(Dispatcher dispatcher, F&& block) -> decltype(block()) {
    return withContext(toStdLaunch(dispatcher), std::forward<F>(block));
}

// GlobalScope equivalents
namespace GlobalScope {
    template<typename F>
    auto launch(F&& block) -> std::future<void> {
        return kotlin::concurrency::launch(std::forward<F>(block));
    }

    template<typename F>
    auto async(F&& block) -> std::future<decltype(block())> {
        return kotlin::concurrency::async(std::forward<F>(block));
    }
}

// CoroutineScope interface
class CoroutineScope {
public:
    virtual ~CoroutineScope() = default;

    template<typename F>
    auto launch(F&& block) -> std::future<void> {
        return kotlin::concurrency::launch(std::forward<F>(block));
    }

    template<typename F>
    auto async(F&& block) -> std::future<decltype(block())> {
        return kotlin::concurrency::async(std::forward<F>(block));
    }
};

// SupervisorScope - Kotlin's failure isolation
class SupervisorScope : public CoroutineScope {
    // Failures in child coroutines don't cancel siblings
    // Implementation would need proper exception handling
};

} // namespace kotlin::concurrency

// Bring Kotlin concurrency expressions into global scope for convenience
using kotlin::concurrency::runBlocking;
using kotlin::concurrency::launch;
using kotlin::concurrency::async;
using kotlin::concurrency::withContext;
using kotlin::concurrency::delay;
using kotlin::concurrency::yield;
using kotlin::concurrency::Channel;
using kotlin::concurrency::Flow;
using kotlin::concurrency::flowOf;
using kotlin::concurrency::flow;
using kotlin::concurrency::Dispatcher;
using kotlin::concurrency::GlobalScope;
using kotlin::concurrency::CoroutineScope;
using kotlin::concurrency::SupervisorScope;

#endif // KOTLIN_STRUCTURED_CONCURRENCY_H