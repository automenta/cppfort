#pragma once

#include <future>
#include <memory>
#include <functional>
#include <type_traits>

namespace cppfort {

class AsyncContext {
public:
    virtual ~AsyncContext() = default;
    virtual void execute(std::function<void()> task) = 0;
};

class AsyncCore {
private:
    std::shared_ptr<AsyncContext> context_;

public:
    AsyncCore(std::shared_ptr<AsyncContext> ctx) : context_(ctx) {}
    
    /**
     * Async function wrapper: executes the callable asynchronously.
     * Returns a std::future for the result.
     */
    template<typename F>
    auto async(F&& f) -> std::future<typename std::invoke_result<F>::type> {
        using return_type = typename std::invoke_result<F>::type;
        auto task = std::make_shared<std::packaged_task<return_type()>>(
            std::forward<F>(f)
        );
        auto future = task->get_future();
        context_->execute([task]() { (*task)(); });
        return future;
    }
};

} // namespace cppfort