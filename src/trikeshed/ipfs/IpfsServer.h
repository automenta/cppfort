#pragma once

#include &lt;coroutine&gt;
#include &lt;memory&gt;
#include &lt;unordered_map&gt;
#include &lt;vector&gt;
#include &lt;string&gt;
#include "taxonomical_aliases.h"
#include "IpfsCore.h"
#include "IpfsStorage.h"
#include "DHTService.h"
#include "IpfsPubSubService.h"

namespace trikeshed {
namespace ipfs {

struct IpfsServerConfig {
    std::string host = "0.0.0.0";
    i32 port = 5001;
    i32 apiPort = 5001;
    IpfsConfig clientConfig;
    i64 peerDiscoveryInterval = 30000;
    i64 contentRoutingInterval = 10000;
    i32 maxPeers = 100;
    bool enableDHT = true;
    bool enablePubSub = true;
};

struct IpfsServerStats {
    i64 uptime = 0;
    i32 peersCount = 0;
    i64 blocksStored = 0;
    i64 blocksRetrieved = 0;
    i64 bytesStored = 0;
    i64 bytesRetrieved = 0;
};

struct IpfsApiRequest {
    std::string method;
    std::string path;
    std::map&lt;std::string, std::string&gt; params;
    std::optional&lt;Indexed&lt;u8&gt;&gt; body;
};

struct IpfsApiResponse {
    i32 status;
    Any data; // Variant or template
};

class IpfsServer {
public:
    IpfsServer(IpfsServerConfig config, std::unique_ptr&lt;IpfsStorage&gt; storage,
               std::unique_ptr&lt;DHTService&gt; dht, std::unique_ptr&lt;IpfsPubSubService&gt; pubsub);
    
    CoroutineContext createContext();
    CID add(Indexed&lt;u8&gt; data);
    std::optional&lt;Indexed&lt;u8&gt;&gt; get(CID cid);
    bool pin(CID cid);
    bool unpin(CID cid);
    Indexed&lt;CID&gt; listPinned();
    Indexed&lt;CID&gt; gc();
    IpfsServerStats getStats() const;
    void start();
    void stop();
    
private:
    IpfsServerConfig config_;
    std::unique_ptr&lt;IpfsStorage&gt; storage_;
    std::unique_ptr&lt;DHTService&gt; dht_;
    std::unique_ptr&lt;IpfsPubSubService&gt; pubsub_;
    PeerId localPeerId_;
    IpfsClient client_;
    CoroutineScope scope_;
    
    IpfsApiResponse handleApiRequest(IpfsApiRequest request);
    IpfsApiResponse handleGetRequest(IpfsApiRequest request);
    IpfsApiResponse handlePostRequest(IpfsApiRequest request);
    IpfsApiResponse handlePutRequest(IpfsApiRequest request);
    IpfsApiResponse handleDeleteRequest(IpfsApiRequest request);
    void startPeerDiscovery();
    void startContentRouting();
    void startMetricsCollection();
    std::optional&lt;Indexed&lt;u8&gt;&gt; tryFetchFromPeer(PeerInfo peer, CID cid);
    PeerId generatePeerId();
    CID parseCID(const std::string&amp; cidString);
};

} // namespace ipfs
} // namespace trikeshed
