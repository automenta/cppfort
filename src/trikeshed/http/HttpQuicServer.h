#pragma once

#include "../quic/QuicServer.h"
#include "HttpTypes.h"

namespace trikeshed {
namespace net {
namespace http {

class HttpQuicServer {
public:
    HttpQuicServer(QuicServer* quicServer, HttpServerConfig config = HttpServerConfig());
    
    void start();
    void route(const std::string&amp; path, HttpHandler handler);
    
private:
    QuicServer* quicServer_;
    HttpServerConfig config_;
    std::map&lt;std::string, HttpHandler&gt; routes_;
    std::vector&lt;HttpMiddleware&gt; middlewares_;
    
    void handleConnection(QuicConnection* connection);
    void handleStream(QuicStream* stream);
    HttpRequest parseFramesToRequest(std::vector&lt;Http3Frame&gt; frames);
    void sendHttp3Response(QuicStream* stream, HttpResponse response);
};

} // namespace http
} // namespace net
} // namespace trikeshed
