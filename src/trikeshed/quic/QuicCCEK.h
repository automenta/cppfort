#pragma once

#include &lt;coroutine&gt;
#include &lt;variant&gt;
#include &lt;memory&gt;
#include &lt;string&gt;
#include &lt;vector&gt;
#include "taxonomical_aliases.h"
#include "QuicError.h"
#include "QuicTypes.h" // Forward declare or include shared types

namespace trikeshed {
namespace net {
namespace quic {

// Forward declarations
class QuicFlowManager;
class QuicExecutionContext;
class QuicPhase;
class QuicContext;
class QuicSessionCache;
class QuicConnectionPool;
class QuicStreamRegistry;
class QuicEnvironment;
class QuicTransport;
class QuicCrypto;
class QuicCongestionControl;
class QuicPacketScheduler;
class QuicKnowledge;
class QuicProtocolRules;
class QuicConstraints;
class QuicValidator;
class QuicAttentionModel;
class QuicCCEKOrchestrator;

// Control layer
struct QuicControl {
    QuicPhase phase;
    std::unique_ptr&lt;QuicFlowManager&gt; flowManager;
    std::unique_ptr&lt;QuicExecutionContext&gt; executionContext;
    
    enum class QuicPhase {
        INITIAL, HANDSHAKE, ESTABLISHED, DRAINING, CLOSED
    };
};

// Context layer
struct QuicContext {
    CoroutineScope scope;
    std::unique_ptr&lt;QuicSessionCache&gt; sessionCache;
    std::unique_ptr&lt;QuicConnectionPool&gt; connectionPool;
    std::unique_ptr&lt;QuicStreamRegistry&gt; streamRegistry;
    
    QuicStreamContext createStreamContext(StreamId streamId);
};

// Environment layer
struct QuicEnvironment {
    std::unique_ptr&lt;QuicTransport&gt; transport;
    std::unique_ptr&lt;QuicCrypto&gt; crypto;
    std::unique_ptr&lt;QuicCongestionControl&gt; congestionControl;
    std::unique_ptr&lt;QuicPacketScheduler&gt; packetScheduler;
    
    QuicDeliveryResult deliverPayload(
        ConnectionId connectionId,
        StreamId streamId,
        Indexed&lt;Byte&gt; payload,
        QuicAction action
    );
};

// Knowledge layer
struct QuicKnowledge {
    std::unique_ptr&lt;QuicProtocolRules&gt; protocolRules;
    std::unique_ptr&lt;QuicConstraints&gt; constraints;
    std::unique_ptr&lt;QuicValidator&gt; validator;
    std::unique_ptr&lt;QuicAttentionModel&gt; attentionModel;
    
    QuicValidationResult validateOperation(
        QuicOperation operation,
        QuicConnectionState state
    );
    
    Indexed&lt;QuicAttentionRange&gt; applyAttention(
        Indexed&lt;Twin&lt;Long&gt;&gt; ranges,
        i32 priority
    );
};

// CCEK Orchestrator
class QuicCCEKOrchestrator {
public:
    QuicCCEKOrchestrator(
        QuicControl control,
        QuicContext context,
        QuicEnvironment environment,
        QuicKnowledge knowledge
    );
    
    QuicResult execute(QuicOperation operation);
    
private:
    QuicControl control_;
    QuicContext context_;
    QuicEnvironment environment_;
    QuicKnowledge knowledge_;
    
    QuicRangeResult executeRangeRequest(QuicAttentionRange range);
    QuicConnectionState getCurrentState();
};

// Result types
struct QuicResult {
    struct Success { Any value; };
    struct Error { std::string message; };
    std::variant&lt;Success, Error&gt; result;
};

struct QuicValidationResult {
    bool isValid;
    std::optional&lt;std::string&gt; error;
};

struct QuicDeliveryResult {
    bool success;
    i64 bytesTransferred = 0;
    std::optional&lt;std::string&gt; error;
};

struct QuicRangeResult {
    StreamId streamId;
    i64 start, end;
    Indexed&lt;Byte&gt; data;
};

} // namespace quic
} // namespace net
} // namespace trikeshed

// Helper for coroutine scope (C++20)
class CoroutineScope {
public:
    // Simplified for now - integrate with jthread
    template&lt;typename F&gt;
    auto launch(F&amp;&amp; f) {
        // Use std::jthread or co_await
        return std::jthread(std::forward&lt;F&gt;(f));
    }
};
