#pragma once

#include &lt;coroutine&gt;
#include &lt;memory&gt;
#include &lt;map&gt;
#include &lt;vector&gt;
#include &lt;chrono&gt;
#include "taxonomical_aliases.h"
#include "QuicConnection.h"
#include "QuicStream.h"
#include "QuicConfig.h"
#include "QuicSessionCache.h"

namespace trikeshed {
namespace net {
namespace quic {

struct QuicStats {
    std::chrono::milliseconds rtt;
    i64 congestionWindow;
    i64 bytesInFlight;
    i64 packetsLost;
    i32 streamsActive;
};

class QuicClient {
public:
    QuicClient(QuicConfig config, std::shared_ptr&lt;IOContext&gt; ioContext);
    
    QuicConnection* connect(const std::string&amp; host, i32 port, std::vector&lt;std::string&gt; alpn = {"h3", "h3-29"});
    QuicStream* openStream(QuicConnection* connection);
    QuicStream* openUniStream(QuicConnection* connection);
    void send(QuicStream* stream, ByteArray data, bool fin = false);
    Indexed&lt;QuicStream*&gt; sendRanges(QuicConnection* connection, Indexed&lt;Join&lt;Twin&lt;i64&gt;, ByteArray&gt;&gt; ranges);
    ByteArray receive(QuicStream* stream);
    void stream(QuicConnection* connection, std::function&lt;void(QuicStream*, ByteArray)&gt; onData);
    bool migrate(QuicConnection* connection, const std::string* newLocalAddress = nullptr);
    QuicStats getStats(QuicConnection* connection);
    void closeAll(i64 errorCode = 0, const std::string&amp; reason = "Client closing");
    QuicStream* sendH3Request(QuicConnection* connection, const std::string&amp; method, const std::string&amp; path,
                              std::map&lt;std::string, std::string&gt; headers, ByteArray body = {});
    
private:
    QuicConfig config_;
    std::shared_ptr&lt;IOContext&gt; ioContext_;
    std::shared_ptr&lt;QuicSessionCache&gt; sessionCache_;
    std::map&lt;std::string, QuicConnection*&gt; connections_;
    
    std::chrono::milliseconds connectTimeout_ = 30s;
    std::chrono::milliseconds idleTimeout_ = 900s;
    i32 maxStreamsPerConnection_ = 100;
    
    ByteArray encodeH3Request(const std::string&amp; method, const std::string&amp; path,
                              std::map&lt;std::string, std::string&gt; headers, ByteArray body);
};

class QuicClientBuilder {
public:
    QuicClientBuilder&amp; config(QuicConfig c);
    QuicClientBuilder&amp; ioContext(std::shared_ptr&lt;IOContext&gt; ctx);
    QuicClientBuilder&amp; connectTimeout(std::chrono::milliseconds t);
    QuicClientBuilder&amp; idleTimeout(std::chrono::milliseconds t);
    QuicClientBuilder&amp; sessionCache(std::shared_ptr&lt;QuicSessionCache&gt; cache);
    
    std::unique_ptr&lt;QuicClient&gt; build();
    
private:
    QuicConfig config_ = QuicConfig::defaultConfig();
    std::shared_ptr&lt;IOContext&gt; ioContext_;
    std::chrono::milliseconds connectTimeout_ = 30s;
    std::chrono::milliseconds idleTimeout_ = 900s;
    std::shared_ptr&lt;QuicSessionCache&gt; sessionCache_;
};

} // namespace quic
} // namespace net
} // namespace trikeshed
