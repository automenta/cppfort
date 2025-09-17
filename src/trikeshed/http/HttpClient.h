#pragma once

#include &lt;coroutine&gt;
#include &lt;memory&gt;
#include "HttpTypes.h"

namespace trikeshed {
namespace net {
namespace http {

class HttpClient {
public:
    HttpClient(IOContext ioContext, Reactor* reactor = nullptr);
    
    HttpResponse execute(HttpRequest request);
    HttpResponse executeRange(const std::string&amp; url, i64 start, i64 end);
    Indexed&lt;HttpResponse&gt; executeMultiRange(const std::string&amp; url, Indexed&lt;Twin&lt;i64&gt;&gt; ranges);
    void stream(HttpRequest request, std::function&lt;void(ByteArray)&gt; onChunk);
    void close();
    
private:
    IOContext ioContext_;
    Reactor* reactor_;
    std::chrono::milliseconds connectTimeout_ = 30s;
    std::chrono::milliseconds readTimeout_ = 30s;
    i32 maxConnectionsPerHost_ = 6;
    i32 maxRetries_ = 3;
    std::chrono::milliseconds retryDelay_ = 1s;
};

} // namespace http
} // namespace net
} // namespace trikeshed
