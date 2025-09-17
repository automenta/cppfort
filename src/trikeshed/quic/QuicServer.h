#pragma once

#include &lt;coroutine&gt;
#include &lt;unordered_map&gt;
#include &lt;functional&gt;
#include &lt;chrono&gt;
#include "taxonomical_aliases.h"
#include "QuicConnection.h"
#include "QuicStream.h"

namespace trikeshed {
namespace net {
namespace quic {

struct QuicServerConfig {
    i32 port;
    std::string host = "0.0.0.0";
    i32 maxConnections = 1000;
    i64 idleTimeoutMs = 30000;
    i32 maxStreamsPerConnection = 100;
    i64 initialMaxData = 10000000;
    i64 initialMaxStreamData = 1000000;
};

struct QuicServerStats {
    i32 port;
    bool isRunning;
    i32 activeConnections;
    i32 totalStreams;
};

class ConnectionHandler {
public:
    virtual ~ConnectionHandler() = default;
    virtual void onConnect(QuicConnection* connection) = 0;
    virtual void onDisconnect(const std::string&amp; connectionId) = 0;
};

class StreamHandler {
public:
    virtual ~StreamHandler() = default;
    virtual void onStream(QuicConnection* connection, QuicStream* stream, ByteArray data) = 0;
};

class QuicServer {
public:
    QuicServer(QuicServerConfig config);
    ~QuicServer();
    
    void start();
    void stop();
    bool isRunning() const;
    void onConnection(ConnectionHandler* handler);
    void onStream(StreamId streamId, StreamHandler* handler);
    QuicStream* acceptStream();
    void simulateNetworkLoss(i64 durationMs);
    QuicServerStats getStats() const;
    
private:
    QuicServerConfig config_;
    bool isRunning_ = false;
    Job* serverJob_ = nullptr;
    std::unordered_map&lt;std::string, QuicConnection*&gt; connections_;
    std::unordered_map&lt;StreamId, StreamHandler*&gt; streamHandlers_;
    std::vector&lt;ConnectionHandler*&gt; connectionHandlers_;
    Channel&lt;QuicStream*&gt; pendingStreams_;
    
    // Network components (placeholder)
    void* datagramChannel_ = nullptr;
    void* selector_ = nullptr;
    
    void setupNetwork();
    void runServerLoop();
    void handleRead(void* key, ByteBuffer buffer);
    void processPacket(InetSocketAddress senderAddress, ByteArray data);
    std::string getConnectionId(const InetSocketAddress&amp; address);
    QuicConnection* createNewConnection(const InetSocketAddress&amp; address);
    void processConnections();
    void cleanup();
};

} // namespace quic
} // namespace net
} // namespace trikeshed
