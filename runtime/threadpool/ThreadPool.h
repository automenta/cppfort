#ifndef CPPFORT_RUNTIME_THREADPOOL_THREADPOOL_H
#define CPPFORT_RUNTIME_THREADPOOL_THREADPOOL_H

#include <vector>
#include <thread>
#include <functional>
#include <queue>
#include <mutex>
#include <condition_variable>
#include <atomic>

namespace cppfort::threadpool {

class ThreadPool {
public:
    ThreadPool(size_t nthreads = std::thread::hardware_concurrency()) : stop(false) {
        for (size_t i = 0; i < nthreads; ++i) {
            workers.emplace_back([this]{ this->worker_loop(); });
        }
    }

    ~ThreadPool() {
        stop.store(true);
        cv.notify_all();
        for (auto &w : workers) if (w.joinable()) w.join();
    }

    void post(std::function<void()> fn) {
        {
            std::lock_guard<std::mutex> g(mu);
            tasks.push(std::move(fn));
        }
        cv.notify_one();
    }

private:
    void worker_loop() {
        while (!stop.load()) {
            std::function<void()> task;
            {
                std::unique_lock<std::mutex> lock(mu);
                cv.wait(lock, [this]{ return stop.load() || !tasks.empty(); });
                if (stop.load() && tasks.empty()) return;
                task = std::move(tasks.front()); tasks.pop();
            }
            try { task(); } catch(...) {}
        }
    }

    std::vector<std::thread> workers;
    std::queue<std::function<void()>> tasks;
    std::mutex mu;
    std::condition_variable cv;
    std::atomic<bool> stop;
};

} // namespace

#endif
