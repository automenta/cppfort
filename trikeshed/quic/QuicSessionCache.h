#pragma once

#include &lt;memory&gt;
#include &lt;string&gt;
#include &lt;map&gt;
#include &lt;chrono&gt;
#include "taxonomical_aliases.h"

namespace trikeshed {
namespace net {
namespace quic {

struct QuicSessionData {
    std::string serverAddress;
    i32 port = 0;
    ByteArray sessionId;
    ByteArray ticket;
    i64 expirationTime = 0;
    std::map&lt;std::string, std::string&gt; transportParams;
    i64 createdAt = std::chrono::duration_cast&lt;std::chrono::milliseconds&gt;(
        std::chrono::system_clock::now().time_since_epoch()
    ).count();
    
    // Constructor for compatibility
    QuicSessionData(ByteArray ticket, std::map&lt;std::string, std::string&gt; transportParams, i64 createdAt)
        : ticket(std::move(ticket)), transportParams(std::move(transportParams)), createdAt(createdAt) {}
    
    bool operator==(const QuicSessionData&amp; other) const;
    size_t hash() const;
};

class QuicSessionCache {
public:
    virtual ~QuicSessionCache() = default;
    
    virtual std::optional&lt;QuicSessionData&gt; getSession(const std::string&amp; serverAddress, i32 port) = 0;
    virtual void storeSession(const std::string&amp; serverAddress, i32 port, QuicSessionData sessionData) = 0;
    virtual void clearSession(const std::string&amp; serverAddress, i32 port) = 0; // For 0-RTT fallback
};

} // namespace quic
} // namespace net
} // namespace trikeshed
