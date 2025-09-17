#pragma once

#include &lt;string&gt;
#include &lt;vector&gt;
#include &lt;map&gt;
#include "taxonomical_aliases.h"
#include "../lib/Join.h"
#include "../lib/Indexed.h"

namespace trikeshed {
namespace net {
namespace http {

enum class HttpMethod {
    GET, POST, PUT, DELETE, HEAD, OPTIONS, PATCH, COPY, TRACE, CONNECT
};

struct HttpVersion {
    std::string value;
    HttpVersion(const std::string&amp; v) : value(v) {}
};

struct HttpStatusCode {
    i32 value;
    HttpStatusCode(i32 v) : value(v) {}
    std::string defaultReasonPhrase() const;
};

struct HttpReasonPhrase {
    std::string value;
    HttpReasonPhrase(const std::string&amp; v) : value(v) {}
};

struct HttpHeaderName {
    std::string value;
    HttpHeaderName(const std::string&amp; v) : value(v) {}
};

struct HttpHeaderValue {
    std::string value;
    HttpHeaderValue(const std::string&amp; v) : value(v) {}
};

struct HttpRequestPath {
    std::string value;
    HttpRequestPath(const std::string&amp; v) : value(v) {}
};

struct HttpRequest {
    HttpMethod method;
    HttpRequestPath path;
    Indexed&lt;Join&lt;HttpHeaderName, HttpHeaderValue&gt;&gt; headers;
    ByteArray body;
    HttpVersion version;
    
    ByteArray toByteArray();
    static HttpRequest parse(const ByteArray&amp; bytes);
};

struct HttpResponse {
    HttpStatusCode status;
    HttpReasonPhrase reasonPhrase;
    Indexed&lt;Join&lt;HttpHeaderName, HttpHeaderValue&gt;&gt; headers;
    ByteArray body;
    HttpVersion version;
    
    bool isSuccess() const { return status.value &gt;= 200 && status.value &lt;= 299; }
    ByteArray toByteArray();
    static HttpResponse parse(const ByteArray&amp; bytes);
};

} // namespace http
} // namespace net
} // namespace trikeshed
