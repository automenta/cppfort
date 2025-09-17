#pragma once

#include &lt;array&gt;
#include &lt;vector&gt;
#include &lt;random&gt;
#include &lt;string&gt;
#include &lt;optional&gt;
#include "taxonomical_aliases.h"
#include "QuicError.h"

namespace trikeshed {
namespace net {
namespace quic {

enum class QuicPacketType : u8 {
    INITIAL = 0x00,
    ZERO_RTT = 0x01,
    HANDSHAKE = 0x02,
    RETRY = 0x03,
    VERSION_NEGOTIATION = 0x04,
    SHORT_HEADER = 0x40
};

enum class QuicFrameType : u8 {
    PADDING = 0x00,
    PING = 0x01,
    ACK = 0x02,
    RESET_STREAM = 0x04,
    STOP_SENDING = 0x05,
    CRYPTO = 0x06,
    NEW_TOKEN = 0x07,
    STREAM = 0x08,
    MAX_DATA = 0x10,
    MAX_STREAM_DATA = 0x11,
    MAX_STREAMS = 0x12,
    DATA_BLOCKED = 0x14,
    STREAM_DATA_BLOCKED = 0x15,
    STREAMS_BLOCKED = 0x16,
    NEW_CONNECTION_ID = 0x18,
    RETIRE_CONNECTION_ID = 0x19,
    PATH_CHALLENGE = 0x1A,
    PATH_RESPONSE = 0x1B,
    CONNECTION_CLOSE = 0x1C,
    HANDSHAKE_DONE = 0x1E
};

struct ConnectionId {
    Indexed&lt;u8&gt; bytes;
    
    size_t length() const { return bytes.size(); }
    
    std::string toHexString() const;
    
    static ConnectionId random(size_t length = 8);
};

struct QuicHeader {
    QuicPacketType type;
    i64 version;
    ConnectionId destinationConnectionId;
    ConnectionId sourceConnectionId;
    i64 packetNumber;
    std::optional&lt;Indexed&lt;u8&gt;&gt; token;
};

struct QuicFrame {
    QuicFrameType type;
    virtual ~QuicFrame() = default;
};

struct StreamFrame : QuicFrame {
    QuicFrameType type = QuicFrameType::STREAM;
    i64 streamId;
    i64 offset;
    Indexed&lt;u8&gt; data;
    bool fin = false;
};

struct AckFrame : QuicFrame {
    QuicFrameType type = QuicFrameType::ACK;
    i64 largestAcknowledged;
    i64 ackDelay;
    Indexed&lt;Join&lt;i64, i64&gt;&gt; ackRanges; // start-end pairs
};

struct CryptoFrame : QuicFrame {
    QuicFrameType type = QuicFrameType::CRYPTO;
    i64 offset;
    Indexed&lt;u8&gt; data;
};

struct QuicPacket {
    QuicHeader header;
    Indexed&lt;QuicFrame*&gt; frames;
    Indexed&lt;u8&gt; payload;
};

struct TransportParameters {
    i64 maxStreamData = 1048576;
    i64 maxData = 10485760;
    i64 maxBidiStreams = 100;
    i64 maxUniStreams = 100;
    i64 idleTimeout = 30000;
    i64 maxPacketSize = 1350;
    i32 ackDelayExponent = 3;
    i64 maxAckDelay = 25;
    i64 activeConnectionIdLimit = 4;
    // ... other parameters
};

struct QuicConnectionState {
    ConnectionId localConnectionId;
    ConnectionId remoteConnectionId;
    i64 version = 0x00000001;
    TransportParameters transportParams;
    Indexed&lt;QuicStreamState&gt; streams = emptyIndex();
    Indexed&lt;QuicPacket&gt; sentPackets = emptyIndex();
    Indexed&lt;QuicPacket&gt; receivedPackets = emptyIndex();
    i64 nextPacketNumber = 0;
    i64 nextStreamId = 0;
    i64 congestionWindow = 14720;
    i64 bytesInFlight = 0;
    i64 rtt = 100;
};

struct QuicStreamState {
    i64 streamId;
    Indexed&lt;u8&gt; sendBuffer = emptyIndex();
    Indexed&lt;u8&gt; receiveBuffer = emptyIndex();
    i64 sendOffset = 0;
    i64 receiveOffset = 0;
    i64 maxData = 1048576;
    
    enum class StreamState {
        IDLE, OPEN, HALF_CLOSED_LOCAL, HALF_CLOSED_REMOTE, CLOSED
    };
    StreamState state = StreamState::IDLE;
};

// Helper
template&lt;typename T&gt;
Indexed&lt;T&gt; emptyIndex() {
    return 0 j { throw std::out_of_range("Empty index"); }
}

} // namespace quic
} // namespace net
} // namespace trikeshed
