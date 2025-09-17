#pragma once

#include "HttpTypes.h"

namespace trikeshed {
namespace net {
namespace http {

class Http {
public:
    static HttpResponse send(HttpRequest request);
    // Other utilities
};

} // namespace http
} // namespace net
} // namespace trikeshed
