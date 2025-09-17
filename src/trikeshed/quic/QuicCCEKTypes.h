#pragma once

#include &lt;memory&gt;
#include &lt;coroutine&gt;
#include "taxonomical_aliases.h"
#include "QuicConfig.h"
#include "QuicProtocol.h"

namespace trikeshed {
namespace net {
namespace quic {

// Forward declarations
class QuicFlowManager;
class QuicExecutionContext;
class QuicValidator;
class QuicAttentionModel;

// Control layer
struct QuicFlowManager {
    i32 maxConcurrentStreams = 100;
    i64 windowSize = 65536;
    i64 nextStreamId = 0;
    std::set&lt;StreamId&gt; activeStreams;
    
    QuicFlowDecision planExecution(QuicOperation operation, QuicControl::QuicPhase phase);
    StreamId allocateStream();
    void releaseStream(StreamId streamId);
};

struct QuicExecutionContext {
    ConnectionId connectionId;
    std::string localAddress;
    std::string remoteAddress;
};

enum class QuicFlowDecision {
    PROCEED,
    DEFER,
    BACKPRESSURE
};

struct QuicFlowDecisionDetail {
    QuicFlowDecision decision;
    std::string reason;
};

// Context layer
struct QuicConnectionPool {
    std::map&lt;ConnectionId, std::shared_ptr&lt;QuicConnection&gt;&gt; connections;
    
    void addConnection(ConnectionId id, std::shared_ptr&lt;QuicConnection&gt; conn);
    std::shared_ptr&lt;QuicConnection&gt; getConnection(ConnectionId id);
    QuicConnectionState getCurrentState();
};

struct QuicStreamRegistry {
    std::map&lt;StreamId, QuicStreamContext&gt; streams;
    
    void registerStream(StreamId id, void* stream); // Any*
    QuicStreamContext* getContext(StreamId id);
};

struct QuicStreamContext {
    StreamId streamId;
    CoroutineScope parentScope;
    QuicFlowControl flowControl;
    i32 priority;
};

struct QuicFlowControl {
    i64 window = 32768;
    i64 sent = 0;
    i64 received = 0;
    
    bool canSend(i64 bytes);
    void updateWindow(i64 newWindow);
};

// Environment layer
class QuicTransport {
public:
    virtual ~QuicTransport() = default;
    virtual QuicDeliveryResult send(ConnectionId id, StreamId streamId, Indexed&lt;u8&gt; data) = 0;
    virtual QuicDeliveryResult receive(ConnectionId id, StreamId streamId) = 0;
    virtual void* createStream(ConnectionId id, StreamId streamId) = 0; // Any*
    virtual QuicDeliveryResult closeStream(ConnectionId id, StreamId streamId) = 0;
    virtual QuicDeliveryResult resetStream(ConnectionId id, StreamId streamId, i64 errorCode) = 0;
    virtual Indexed&lt;u8&gt; requestRange(ConnectionId id, i64 start, i64 end) = 0;
};

struct QuicCrypto {
    std::string tlsVersion = "1.3";
    std::string cipherSuite = "TLS_AES_256_GCM_SHA384";
};

struct QuicCongestionControl {
    std::string algorithm = "CUBIC";
    i64 window = 14720;
    i64 ssthresh = LLONG_MAX;
};

struct QuicPacketScheduler {
    size_t maxPacketSize = 1350;
    i32 batchSize = 16;
};

struct QuicDeliveryResult {
    bool success;
    i64 bytesTransferred = 0;
    std::optional&lt;std::string&gt; error;
};

// Knowledge layer
struct QuicProtocolRules {
    i64 maxStreamId = 1LL &lt;&lt; 60;
    i64 maxDataPerStream = 1LL &lt;&lt; 32;
    i64 idleTimeout = 30000;
    i64 maxAckDelay = 25;
};

struct QuicConstraints {
    i32 maxConnections = 1000;
    i32 maxStreamsPerConnection = 100;
    size_t maxFrameSize = 16384;
};

class QuicValidator {
public:
    virtual ~QuicValidator() = default;
    virtual QuicValidationResult validate(
        QuicOperation operation,
        QuicConnectionState state,
        QuicProtocolRules rules,
        QuicConstraints constraints
    ) = 0;
};

class QuicAttentionModel {
public:
    virtual ~QuicAttentionModel() = default;
    virtual Indexed&lt;QuicAttentionRange&gt; prioritizeRanges(
        Indexed&lt;Twin&lt;i64&gt;&gt; ranges,
        i32 priority
    ) = 0;
};

struct QuicAttentionRange {
    ConnectionId connectionId;
    i64 start, end;
    i32 priority;
    StreamId streamId;
};

struct QuicValidationResult {
    bool isValid;
    std::optional&lt;std::string&gt; error;
};

// Default implementations
class DefaultQuicValidator : public QuicValidator {
public:
    QuicValidationResult validate(
        QuicOperation operation,
        QuicConnectionState state,
        QuicProtocolRules rules,
        QuicConstraints constraints
    ) override;
};

class DefaultQuicAttentionModel : public QuicAttentionModel {
public:
    Indexed&lt;QuicAttentionRange&gt; prioritizeRanges(
        Indexed&lt;Twin&lt;i64&gt;&gt; ranges,
        i32 priority
    ) override;
};

} // namespace quic
} // namespace net
} // namespace trikeshed
