#pragma once

#include &lt;coroutine&gt;
#include &lt;memory&gt;
#include "HttpTypes.h"

namespace trikeshed {
namespace net {
namespace http {

struct HttpServerConfig {
    std::string host = "0.0.0.0";
    i32 port = 8080;
    size_t maxHeaderSize = 8192;
    i64 maxBodySize = 1024 * 1024;
    i64 keepAliveTimeout = 5000;
    i32 maxConnections = 1000;
    bool enableCompression = true;
};

class HttpServer {
public:
    HttpServer(HttpServerConfig config, HttpHandler handler);
    
    void start();
    void stop();
    
private:
    HttpServerConfig config_;
    HttpHandler handler_;
    // Network components
};

} // namespace http
} // namespace net
} // namespace trikeshed
