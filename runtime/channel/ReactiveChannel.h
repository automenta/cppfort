#ifndef CPPFORT_RUNTIME_CHANNEL_REACTIVECHANNEL_H
#define CPPFORT_RUNTIME_CHANNEL_REACTIVECHANNEL_H

#include <any>
#include <vector>
#include <string>
#include <functional>
#include <mutex>
#include <condition_variable>

namespace cppfort::channel {

struct ReactiveChannel {
    std::string name;
    std::string type;
    std::vector<std::any> buffer;
    std::mutex mutex;
    std::condition_variable cv;
    bool is_active = true;
    std::function<void(const std::any&)> handler;

    ReactiveChannel(const std::string& n, const std::string& t) : name(n), type(t) {}

    void send(const std::any& msg) {
        std::lock_guard<std::mutex> g(mutex);
        buffer.push_back(msg);
        cv.notify_one();
        if (handler) handler(msg);
    }
};

} // namespace

#endif
