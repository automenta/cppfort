#pragma once

#include &lt;memory&gt;
#include &lt;vector&gt;
#include &lt;map&gt;
#include "taxonomical_aliases.h"
#include "QuicProtocol.h"

namespace trikeshed {
namespace net {
namespace quic {

enum class Role { CLIENT, SERVER };

struct QuicEngine {
    Role role;
    QuicConnectionState state;
    std::map&lt;StreamId, QuicStreamState&gt; streamStates;
    std::vector&lt;QuicPacket&gt; packetBuffer;
    std::vector&lt;PacketNumber&gt; ackPending;
    
    Indexed&lt;QuicPacket&gt; processBatch(Indexed&lt;QuicPacket&gt; packets);
    Indexed&lt;QuicPacket&gt; processPacket(QuicPacket packet);
    QuicPacket sendStreamData(StreamId streamId, Indexed&lt;u8&gt; data);
    StreamId createStream(bool bidirectional = true);
    
private:
    void processStreamFrame(StreamFrame frame, std::vector&lt;QuicPacket&gt;&amp; responses);
    void processAckFrame(AckFrame frame);
    void processCryptoFrame(CryptoFrame frame, std::vector&lt;QuicPacket&gt;&amp; responses);
    QuicPacket createAckPacket();
    template&lt;typename T&gt;
    Indexed&lt;T&gt; appendToIndexed(Indexed&lt;T&gt; indexed, T item);
    i64 maxOf(i64 a, i64 b);
};

} // namespace quic
} // namespace net
} // namespace trikeshed
