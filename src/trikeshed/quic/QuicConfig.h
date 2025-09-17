#pragma once

#include "taxonomical_aliases.h"

namespace trikeshed {
namespace net {
namespace quic {

const i64 MAX_STREAMS = 1LL &lt;&lt; 62;
const size_t DEFAULT_STREAM_BUFFER_SIZE = 64 * 1024;
const size_t STREAM_ID_HEADER_SIZE = sizeof(i64);

struct QuicConfig {
    size_t streamBufferSize = DEFAULT_STREAM_BUFFER_SIZE;
    i64 maxConcurrentStreams = MAX_STREAMS;
    bool enable0RTT = true;
    std::shared_ptr&lt;QuicSessionCache&gt; sessionCache;
    
    // Protocol optimization
    std::string congestionControlAlgorithm = "cubic";
    i64 initialConnectionFlowControlWindow = 64 * 1024;
    i64 initialStreamFlowControlWindow = 32 * 1024;
    i64 maxAckDelayMs = 25;
    i32 defaultStreamPriority = 10;
    
    QuicConfig() = default;
    
    static QuicConfig defaultConfig();
};

} // namespace quic
} // namespace net
} // namespace trikeshed
