#pragma once

#include &lt;coroutine&gt;
#include &lt;channel&gt;
#include &lt;atomic&gt;
#include "taxonomical_aliases.h"
#include "QuicConnection.h"

namespace trikeshed {
namespace net {
namespace quic {

class PlatformByteBuffer; // Forward

class QuicStream {
public:
    QuicStream(StreamId id, size_t bufferSize, i64 initialWindowSize, i32 priority,
               Channel&lt;PlatformByteBuffer*&gt; internalReceiveChannel = Channel&lt;PlatformByteBuffer*&gt;(Channel::BUFFERED));
    
    void close();
    bool isClosed() const;
    void updateFlowControlWindow(i64 newMaxData);
    bool writeBytes(Indexed&lt;u8&gt; data);
    bool hasData() const;
    size_t getAvailableBytes() const;
    Indexed&lt;u8&gt; readBytes(size_t maxBytes);
    void addReceivedData(PlatformByteBuffer* buffer);
    void send(ByteArray data, bool fin = false);
    ByteArray receive();
    bool isFinished() const;
    
    StreamId id;
    size_t bufferSize;
    i64 initialWindowSize;
    i32 priority;
    std::unique_ptr&lt;PlatformInetSocketAddress&gt; remoteAddress;
    
    // Flow control
    std::atomic&lt;i64&gt; bytesSentOnStream{0};
    i64 currentStreamFlowControlWindow;
    
private:
    std::atomic&lt;bool&gt; closed_{false};
    Channel&lt;PlatformByteBuffer*&gt; internalReceiveChannel_;
    std::vector&lt;PlatformByteBuffer*&gt; receiveBuffer_;
    size_t totalAvailableBytes_ = 0;
};

} // namespace quic
} // namespace net
} // namespace trikeshed
