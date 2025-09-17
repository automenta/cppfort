#pragma once

#include "HttpTypes.h"
#include "../quic/QuicConnection.h"

namespace trikeshed {
namespace net {
namespace http {

class Http3Protocol {
public:
    enum class StreamType : u64 { CONTROL = 0x00, PUSH = 0x01, QPACK_ENCODER = 0x02, QPACK_DECODER = 0x03 };
    enum class FrameType : u64 {
        DATA = 0x00,
        HEADERS = 0x01,
        CANCEL_PUSH = 0x03,
        SETTINGS = 0x04,
        PUSH_PROMISE = 0x05,
        GOAWAY = 0x07,
        MAX_PUSH_ID = 0x0d
    };
    
    enum class SettingId : u64 {
        QPACK_MAX_TABLE_CAPACITY = 0x01,
        MAX_FIELD_SECTION_SIZE = 0x06,
        QPACK_BLOCKED_STREAMS = 0x07
    };
    
    class Http3Frame {
        u64 type;
        Indexed&lt;u8&gt; payload;
        // encode, decode methods
    };
    
    class Http3Connection {
        QuicConnection* quicConnection_;
        // Implementation
    };
    
    class QpackEncoder {
        // HPACK implementation
    };
    
    class QpackDecoder {
        // Implementation
    };
    
    // Static table, etc.
};

} // namespace http
} // namespace net
} // namespace trikeshed
