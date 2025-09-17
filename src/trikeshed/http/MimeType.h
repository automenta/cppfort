#pragma once

#include &lt;string&gt;

namespace trikeshed {
namespace net {
namespace http {

enum class MimeType {
    // List from Kotlin enum, but as enum class
    HTML("text/html"),
    CSS("text/css"),
    JS("application/javascript"),
    JSON("application/json"),
    PNG("image/png"),
    JPG("image/jpeg"),
    // Add all from the Kotlin MimeType enum
};

std::string getMimeType(const std::string&amp; path);

} // namespace http
} // namespace net
} // namespace trikeshed
