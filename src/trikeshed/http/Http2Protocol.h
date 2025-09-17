#pragma once

#include "HttpTypes.h"

namespace trikeshed {
namespace net {
namespace http {

class Http2Protocol {
    enum class FrameType : u8 {
        DATA = 0x0,
        HEADERS = 0x1,
        SETTINGS = 0x4,
        // etc.
    };
    
    // Implementations for frames, streams, etc.
};

} // namespace http
} // namespace net
} // namespace trikeshed
