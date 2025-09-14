#ifndef CPPFORT_RUNTIME_CORO_TASK_H
#define CPPFORT_RUNTIME_CORO_TASK_H

#include <coroutine>
#include <exception>
#include <future>
#include <memory>

namespace cppfort::coro {

template<typename T>
struct task {
    struct promise_type;
    using handle_type = std::coroutine_handle<promise_type>;

    struct promise_type {
        std::promise<T> prom;
        std::exception_ptr eptr = nullptr;
        std::coroutine_handle<> continuation = nullptr;

        task get_return_object() {
            return task{handle_type::from_promise(*this), prom.get_future()};
        }

        std::suspend_always initial_suspend() noexcept { return {}; }

        struct final_awaitable {
            bool await_ready() noexcept { return false; }
            std::coroutine_handle<> await_suspend(std::coroutine_handle<promise_type> h) noexcept {
                if (h.promise().continuation) return h.promise().continuation;
                return std::noop_coroutine();
            }
            void await_resume() noexcept {}
        };

        final_awaitable final_suspend() noexcept { return {}; }

        void unhandled_exception() { eptr = std::current_exception(); prom.set_exception(eptr); }
        template<typename U>
        void return_value(U&& v) { prom.set_value(std::forward<U>(v)); }

        void set_continuation(std::coroutine_handle<> h) { continuation = h; }
    };

    handle_type h;
    std::future<T> fut;

    task(handle_type h_, std::future<T>&& f_) : h(h_), fut(std::move(f_)) {}
    task(task&& o) noexcept : h(o.h), fut(std::move(o.fut)) { o.h = nullptr; }
    ~task() { if (h) h.destroy(); }

    bool valid() const { return h && h.done() == false; }

    std::future<T>& get_future() { return fut; }

    // awaitable support
    struct awaiter {
        handle_type h;
        bool await_ready() const noexcept { return !h || h.done(); }
        void await_suspend(std::coroutine_handle<> awaiting) {
            h.promise().set_continuation(awaiting);
            h.resume();
        }
        T await_resume() {
            if (h.promise().eptr) std::rethrow_exception(h.promise().eptr);
            return fut_get();
        }

        // helper to get value from the promise's future
        static T fut_get() {
            throw std::logic_error("Cannot get future via static fut_get without access");
        }
    };

    // Expose raw continuation handle
    std::coroutine_handle<> get_handle() const { return h; }
};

// Specialization for void
template<>
struct task<void> {
    struct promise_type;
    using handle_type = std::coroutine_handle<promise_type>;

    struct promise_type {
        std::promise<void> prom;
        std::exception_ptr eptr = nullptr;
        std::coroutine_handle<> continuation = nullptr;

        task get_return_object() {
            return task{handle_type::from_promise(*this), prom.get_future()};
        }
        std::suspend_always initial_suspend() noexcept { return {}; }
        struct final_awaitable {
            bool await_ready() noexcept { return false; }
            std::coroutine_handle<> await_suspend(std::coroutine_handle<promise_type> h) noexcept {
                if (h.promise().continuation) return h.promise().continuation;
                return std::noop_coroutine();
            }
            void await_resume() noexcept {}
        };
        final_awaitable final_suspend() noexcept { return {}; }
        void unhandled_exception() { eptr = std::current_exception(); prom.set_exception(eptr); }
        void return_void() { prom.set_value(); }
        void set_continuation(std::coroutine_handle<> h) { continuation = h; }
    };

    handle_type h;
    std::future<void> fut;

    task(handle_type h_, std::future<void>&& f_) : h(h_), fut(std::move(f_)) {}
    task(task&& o) noexcept : h(o.h), fut(std::move(o.fut)) { o.h = nullptr; }
    ~task() { if (h) h.destroy(); }

    std::future<void>& get_future() { return fut; }
    std::coroutine_handle<> get_handle() const { return h; }
};

} // namespace

#endif
