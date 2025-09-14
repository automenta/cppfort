#ifndef CPPFORT_RUNTIME_CORO_JOBMANAGER_H
#define CPPFORT_RUNTIME_CORO_JOBMANAGER_H

#include "Job.h"
#include <vector>
#include <mutex>

namespace cppfort::coro {

class JobManager {
public:
    JobManager() = default;

    Job::Ptr create_job(Job::Ptr parent = nullptr) {
        auto j = std::make_shared<Job>(parent);
        { std::lock_guard<std::mutex> g(mu_); jobs_.push_back(j); }
        return j;
    }

    void cancel_all() {
        std::lock_guard<std::mutex> g(mu_);
        for (auto &j : jobs_) if (j) j->cancel();
    }

private:
    std::vector<Job::Ptr> jobs_;
    std::mutex mu_;
};

}

#endif
