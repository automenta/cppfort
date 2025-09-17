#pragma once

#include &lt;memory&gt;
#include &lt;map&gt;
#include &lt;variant&gt;
#include "taxonomical_aliases.h"
#include "QuicProtocol.h"
#include "CryptoEngine.h" // Assume crypto engine

namespace trikeshed {
namespace net {
namespace quic {

enum class Role { CLIENT, SERVER };
enum class HandshakeState {
    INITIAL,
    CLIENT_HELLO_SENT,
    SERVER_HELLO_RECEIVED,
    SERVER_HELLO_SENT,
    CLIENT_HELLO_RECEIVED,
    KEY_EXCHANGE,
    FINISHED,
    ESTABLISHED
};

class SecureQuicEngine {
public:
    SecureQuicEngine(Role role, std::shared_ptr&lt;CryptoEngine&gt; cryptoEngine = nullptr);
    
    Indexed&lt;QuicPacket&gt; startHandshake();
    Indexed&lt;QuicPacket&gt; processHandshake(QuicPacket packet);
    QuicPacket sendSecureStreamData(StreamId streamId, Indexed&lt;u8&gt; data);
    Indexed&lt;Indexed&lt;u8&gt;&gt; receiveSecureStreamData(QuicPacket packet);
    bool start();
    void stop();
    
private:
    Role role_;
    std::shared_ptr&lt;CryptoEngine&gt; cryptoEngine_;
    QuicConnectionState connectionState_;
    std::map&lt;StreamId, QuicStreamState&gt; streamStates_;
    HandshakeState handshakeState_ = HandshakeState::INITIAL;
    std::optional&lt;SymmetricKey&gt; clientWriteKey_;
    std::optional&lt;SymmetricKey&gt; serverWriteKey_;
    
    Indexed&lt;QuicPacket&gt; startClientHandshake();
    Indexed&lt;QuicPacket&gt; startServerHandshake();
    std::vector&lt;QuicPacket&gt; processCryptoFrame(CryptoFrame frame);
    void processStreamFrame(StreamFrame frame);
    void processAckFrame(AckFrame frame);
    CryptoFrame createClientHello();
    CryptoFrame createServerHello();
    QuicHeader createInitialHeader();
    template&lt;typename T&gt;
    Indexed&lt;T&gt; appendToIndexed(Indexed&lt;T&gt; indexed, T item);
    i64 maxOf(i64 a, i64 b);
};

} // namespace quic
} // namespace net
} // namespace trikeshed
