#pragma once

#include &lt;array&gt;
#include &lt;optional&gt;
#include &lt;vector&gt;
#include "taxonomical_aliases.h"
#include "QuicTypes.h"

namespace trikeshed {
namespace net {
namespace quic {

enum class PacketType {
    INITIAL, ZERO_RTT, HANDSHAKE, RETRY
};

struct QuicPerformanceProfile {
    bool hasNativeAcceleration;
    i32 expectedPacketsPerSecond;
    f64 expectedGbps;
    std::string algorithmType;
};

struct QuicHeader {
    i64 version;
    ByteArray destConnectionId;
    ByteArray srcConnectionId;
};

struct QuicLongHeader : QuicHeader {
    PacketType packetType;
    i64 packetNumber;
    ByteArray payload;
};

struct QuicShortHeader : QuicHeader {
    bool keyPhase;
    i64 packetNumber;
};

class HardwareAcceleratedQuicParser {
public:
    virtual ~HardwareAcceleratedQuicParser() = default;
    
    virtual std::optional&lt;QuicLongHeader&gt; parseLongHeader(const ByteArray&amp; packet) = 0;
    virtual std::optional&lt;QuicShortHeader&gt; parseShortHeader(const ByteArray&amp; packet) = 0;
    virtual std::vector&lt;QuicHeader*&gt; parseBatch(const std::vector&lt;ByteArray&gt;&amp; packets) = 0;
    virtual std::vector&lt;ByteArray&gt; extractConnectionIds(const std::vector&lt;ByteArray&gt;&amp; packets) = 0;
    virtual QuicPerformanceProfile getPerformanceProfile() const = 0;
    
    static std::unique_ptr&lt;HardwareAcceleratedQuicParser&gt; create();
};

} // namespace quic
} // namespace net
} // namespace trikeshed
