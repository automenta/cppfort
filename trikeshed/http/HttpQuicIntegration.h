#pragma once

#include "../quic/QuicServer.h"
#include "HttpTypes.h"

namespace trikeshed {
namespace net {
namespace http {

class HttpQuicIntegration {
public:
    HttpQuicIntegration(QuicServer* quicServer);
    
    void start();
    void route(const std::string&amp; path, HttpHandler handler);
    
private:
    QuicServer* quicServer_;
    std::map&lt;std::string, HttpHandler&gt; routes_;
};

} // namespace http
} // namespace net
} // namespace trikeshed
