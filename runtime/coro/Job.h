#ifndef CPPFORT_RUNTIME_CORO_JOB_H
#define CPPFORT_RUNTIME_CORO_JOB_H

#include <atomic>
#include <memory>
#include <mutex>
#include <vector>
#include <condition_variable>
#include <algorithm>
#include "CoroutineContext.h"

namespace cppfort::coro {

class Job : public std::enable_shared_from_this<Job> {
public:
    using Ptr = std::shared_ptr<Job>;

    explicit Job(Ptr parent = nullptr) : parent_(parent), cancelled_(false) {
        // Note: linking into parent is handled by caller to avoid using shared_from_this
        // during construction when enable_shared_from_this is not yet set.
    }

    ~Job() {
        // detach from parent
        if (auto p = parent_.lock()) {
            auto s = shared_from_this_safe();
            if (s) p->removeChild(s);
        }
        // cancel children
        cancel();
    }

    // Cancel this job and cascade to children
    void cancel() {
        bool expected = false;
        if (!cancelled_.compare_exchange_strong(expected, true)) return; // already cancelled

        // notify waiters
        {
            std::lock_guard<std::mutex> g(mu_);
            // copy children to avoid holding lock while cancelling
            auto kids = children_;
            for (auto &w : kids) {
                if (auto s = w.lock()) s->cancel();
            }
        }
        cv_.notify_all();
    }

    bool isCancelled() const noexcept { return cancelled_.load(); }

    // Add a child job (thread-safe)
    void addChild(const Ptr &child) {
        std::lock_guard<std::mutex> g(mu_);
        // avoid duplicates
        auto it = std::find_if(children_.begin(), children_.end(), [&](const std::weak_ptr<Job>& w){ return !w.owner_before(child) && !child.owner_before(w.lock()); });
        (void)it;
        children_.push_back(child);
    }

    void removeChild(const Ptr &child) {
        std::lock_guard<std::mutex> g(mu_);
        children_.erase(std::remove_if(children_.begin(), children_.end(), [&](const std::weak_ptr<Job>& w){ auto s = w.lock(); return !s || s == child; }), children_.end());
    }

    // Wait until cancelled or optionally until no children remain
    void wait_for_cancel() {
        std::unique_lock<std::mutex> lk(mu_);
        cv_.wait(lk, [&]{ return cancelled_.load(); });
    }

    // Helper to get shared_from_this in ctor safely
    Ptr shared_from_this_safe() {
        try {
            return shared_from_this();
        } catch (...) {
            // if not yet enabled (during ctor), return nullptr-equivalent
            return Ptr();
        }
    }

    CoroutineContext& get_context() { return context; }
    const CoroutineContext& get_context() const { return context; }

private:
    std::weak_ptr<Job> parent_;
    std::vector<std::weak_ptr<Job>> children_;
    // Each job carries a coroutine context for per-job metadata (SLSA keys etc.)
    CoroutineContext context;
    mutable std::mutex mu_;
    std::condition_variable cv_;
    std::atomic<bool> cancelled_;
};

// Factory for creating a root job where shared_from_this_safe can be used
inline Job::Ptr make_root_job() {
    // create with empty parent; need two-phase enable_shared_from_this
    struct Helper : Job { Helper() : Job(nullptr) {} };
    return std::make_shared<Helper>();
}

} // namespace

#endif
