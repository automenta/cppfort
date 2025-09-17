#pragma once

#include &lt;coroutine&gt;
#include &lt;memory&gt;
#include &lt;map&gt;
#include "taxonomical_aliases.h"
#include "IpfsStorage.h"

namespace trikeshed {
namespace ipfs {

class IpfsCore : public CoroutineContext.Element {
public:
    IpfsCore(IpfsConfig config, std::unique_ptr&lt;IpfsStorage&gt; storage = nullptr,
             RoutingTable routingTable = RoutingTable(PeerId()));
    
    CID add(Indexed&lt;u8&gt; data);
    std::optional&lt;Indexed&lt;u8&gt;&gt; get(CID cid);
    std::optional&lt;CID&gt; resolve(const std::string&amp; path);
    bool pin(CID cid);
    bool publishToDHT(CID cid);
    Indexed&lt;PeerInfo&gt; findProviders(CID cid);
    
private:
    IpfsConfig config_;
    std::unique_ptr&lt;IpfsStorage&gt; storage_;
    RoutingTable routingTable_;
};

} // namespace ipfs
} // namespace trikeshed
