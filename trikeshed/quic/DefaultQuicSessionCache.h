#pragma once

#include "QuicSessionCache.h"
#include &lt;unordered_map&gt;

namespace trikeshed {
namespace net {
namespace quic {

class DefaultQuicSessionCache : public QuicSessionCache {
private:
    std::unordered_map&lt;std::string, QuicSessionData&gt; sessions_;
    
public:
    std::optional&lt;QuicSessionData&gt; getSession(const std::string&amp; serverAddress, i32 port) override;
    void storeSession(const std::string&amp; serverAddress, i32 port, QuicSessionData sessionData) override;
    void clearSession(const std::string&amp; serverAddress, i32 port) override;
    
    // Additional methods for compatibility
    std::optional&lt;QuicSessionData&gt; get(const std::string&amp; host, i32 port) { return getSession(host, port); }
    void put(const std::string&amp; host, i32 port, QuicSessionData session) { storeSession(host, port, std::move(session)); }
};

} // namespace quic
} // namespace net
} // namespace trikeshed
