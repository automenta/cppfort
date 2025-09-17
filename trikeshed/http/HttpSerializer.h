#pragma once

#include "HttpTypes.h"

namespace trikeshed {
namespace net {
namespace http {

class HttpSerializer {
public:
    static ByteArray serializeHttpMessage(HttpMessage* message);
    static ByteArray serializeHttpResponse(HttpResponse response);
    static ByteArray serializeHttpRequest(HttpRequest request);
    static HttpMessage* createHttpMessage(const std::string&amp; method, const std::string&amp; target,
                                          const std::string&amp; version, Indexed&lt;Join&lt;std::string, std::string&gt;&gt; headers,
                                          const std::string&amp; body);
};

} // namespace http
} // namespace net
} // namespace trikeshed
