#ifndef CPPFORT_RUNTIME_CHANNEL_CHANNELMANAGER_H
#define CPPFORT_RUNTIME_CHANNEL_CHANNELMANAGER_H

#include "ReactiveChannel.h"
#include <unordered_map>
#include <memory>
#include <mutex>

namespace cppfort::channel {

class ChannelManager {
public:
    ChannelManager() = default;

    std::shared_ptr<ReactiveChannel> create_channel(const std::string& name, const std::string& type) {
        std::lock_guard<std::mutex> g(mu_);
        auto ch = std::make_shared<ReactiveChannel>(name, type);
        channels_[name] = ch;
        return ch;
    }

    std::shared_ptr<ReactiveChannel> get_channel(const std::string& name) {
        std::lock_guard<std::mutex> g(mu_);
        auto it = channels_.find(name);
        if (it == channels_.end()) return nullptr;
        return it->second;
    }

private:
    std::unordered_map<std::string, std::shared_ptr<ReactiveChannel>> channels_;
    std::mutex mu_;
};

} // namespace

#endif
