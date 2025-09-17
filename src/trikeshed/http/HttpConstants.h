#pragma once

#include "HttpTypes.h"

namespace trikeshed {
namespace net {
namespace http {

struct HttpStatus {
    static HttpStatusCode CONTINUE;
    static HttpStatusCode OK;
    static HttpStatusCode NOT_FOUND;
    static HttpStatusCode INTERNAL_SERVER_ERROR;
    // Add more as needed
};

struct HttpHeaders {
    static HttpHeaderName CACHE_CONTROL;
    static HttpHeaderName CONTENT_TYPE;
    static HttpHeaderName HOST;
    // Add more
};

} // namespace http
} // namespace net
} // namespace trikeshed
