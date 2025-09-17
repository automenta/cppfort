#pragma once

#include "HttpTypes.h"
#include "../io/PlatformByteBuffer.h"

namespace trikeshed {
namespace net {
namespace http {

class HttpParser {
public:
    static HttpMessage* parse(PlatformByteBuffer* buffer);
    static HttpMessage* parseHttpMessage(const std::string&amp; message);
};

struct HttpMessage {
    HttpRequestLine* startLine;
    Indexed&lt;Join&lt;std::string, std::string&gt;&gt; headerFields;
    std::string messageBody;
};

struct HttpRequestLine {
    std::string method;
    std::string requestTarget;
    std::string httpVersion;
};

} // namespace http
} // namespace net
} // namespace trikeshed
