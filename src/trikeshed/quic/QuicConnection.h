#pragma once

#include &lt;coroutine&gt;
#include &lt;memory&gt;
#include &lt;map&gt;
#include &lt;chrono&gt;
#include "taxonomical_aliases.h"
#include "QuicConfig.h"
#include "QuicStream.h"
#include "QuicSessionCache.h"

namespace trikeshed {
namespace net {
namespace quic {

class PlatformByteBuffer {
public:
    ByteArray data;
    size_t position = 0;
    size_t limit;
    
    PlatformByteBuffer(ByteArray d) : data(std::move(d)), limit(data.size()) {}
    
    size_t remaining() const { return limit - position; }
    const ByteArray&amp; array() const { return data; }
    size_t position() const { return position; }
    void flip();
    void put(i64 value);
    void put(const ByteArray&amp; bytes, size_t offset, size_t length);
    void get(ByteArray&amp; bytes);
    i64 getLong();
    
    static std::unique_ptr&lt;PlatformByteBuffer&gt; allocate(size_t size);
    static std::unique_ptr&lt;PlatformByteBuffer&gt; wrap(const ByteArray&amp; bytes);
};

class PlatformInetSocketAddress {
public:
    std::string host;
    i32 port;
    
    PlatformInetSocketAddress(const std::string&amp; h, i32 p) : host(h), port(p) {}
};

class PlatformDatagramPacket {
public:
    ByteArray data;
    size_t length;
    PlatformInetSocketAddress address;
    
    PlatformDatagramPacket(ByteArray d, size_t l, PlatformInetSocketAddress a)
        : data(std::move(d)), length(l), address(std::move(a)) {}
};

class PlatformDatagramSocket {
public:
    bool isConnected = false;
    bool isClosed = false;
    
    void connect(const PlatformInetSocketAddress&amp; address);
    void send(const PlatformDatagramPacket&amp; packet);
    void receive(PlatformDatagramPacket&amp; packet);
    void close();
    
    static std::unique_ptr&lt;PlatformDatagramSocket&gt; create();
};

class QuicConnection {
public:
    QuicConnection(bool isClient = true, QuicConfig config = QuicConfig(),
                   std::shared_ptr&lt;IOContext&gt; ioContext = nullptr,
                   std::shared_ptr&lt;QuicSessionCache&gt; sessionCache = nullptr,
                   CoroutineScope coroutineScope = CoroutineScope());
    
    bool connectWith0RTT(const std::string&amp; serverAddress, i32 port);
    bool connect(const std::string&amp; serverAddress, i32 port);
    std::unique_ptr&lt;QuicStream&gt; createStream(i32 priority = -1);
    bool sendData(StreamId streamId, PlatformByteBuffer data);
    std::unique_ptr&lt;QuicStream&gt; getStream(StreamId streamId);
    i32 getStreamCount();
    void close();
    bool isAlive();
    void connect0RTT(const std::string&amp; host, i32 port, QuicSessionData session, std::vector&lt;std::string&gt; alpn);
    std::optional&lt;QuicSessionData&gt; getSession();
    std::unique_ptr&lt;QuicStream&gt; openBidirectionalStream();
    std::unique_ptr&lt;QuicStream&gt; openUnidirectionalStream();
    std::unique_ptr&lt;QuicStream&gt; acceptStream();
    bool migrateConnection(const std::string* newLocalAddress);
    std::chrono::milliseconds getRTT();
    i64 getCongestionWindow();
    i64 getBytesInFlight();
    i64 getPacketsLost();
    i32 getActiveStreamCount();
    void close(i64 errorCode = 0, const std::string&amp; reason = "Connection closing");
    
private:
    bool isClient_;
    QuicConfig config_;
    std::shared_ptr&lt;IOContext&gt; ioContext_;
    std::shared_ptr&lt;QuicSessionCache&gt; sessionCache_;
    CoroutineScope coroutineScope_;
    std::unique_ptr&lt;PlatformDatagramSocket&gt; socket_;
    std::unique_ptr&lt;PlatformInetSocketAddress&gt; remoteServerAddress_;
    std::map&lt;StreamId, std::unique_ptr&lt;QuicStream&gt;&gt; activeStreams_;
    size_t streamBufferSize_;
    i64 bytesSentSinceLastWindowUpdate_ = 0;
    i64 currentConnectionFlowControlWindow_ = 0;
    i64 nextClientStreamId_ = 0;
    Job* packetReceiverJob_ = nullptr;
    
    void init();
    std::unique_ptr&lt;PlatformDatagramSocket&gt; establishRegularConnection(PlatformInetSocketAddress serverAddr);
    std::unique_ptr&lt;PlatformDatagramSocket&gt; establish0RTTConnection(PlatformInetSocketAddress serverAddr, QuicSessionData session);
    void startPacketReceiver();
    StreamId allocateStreamId();
};

} // namespace quic
} // namespace net
} // namespace trikeshed
