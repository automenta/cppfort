#pragma once

#include "taxonomical_aliases.h"
#include "QuicProtocol.h"

namespace trikeshed {
namespace net {
namespace quic {

class QuicPacketBuilder {
public:
    static QuicPacket buildHttp3Response200();
    
private:
    static Indexed&lt;u8&gt; buildHttp3Headers();
    static Indexed&lt;u8&gt; serializePacket(const QuicPacket&amp; packet);
};

} // namespace quic
} // namespace net
} // namespace trikeshed
