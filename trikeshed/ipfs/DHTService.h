#pragma once

#include &lt;coroutine&gt;
#include &lt;unordered_map&gt;
#include "taxonomical_aliases.h"
#include "PeerId.h"
#include "CID.h"
#include "PeerInfo.h"

namespace trikeshed {
namespace ipfs {

struct DHTConfig {
    i32 bucketSize = 20;
    i64 peerDiscoveryInterval = 30000;
    i64 providerCleanupInterval = 60000;
    i64 routingTableMaintenanceInterval = 45000;
    i64 providerStaleThreshold = 300000;
    i32 maxProvidersPerKey = 20;
    bool enableProviderAnnouncement = true;
    bool enablePeerDiscovery = true;
};

struct DHTStats {
    i32 totalPeers;
    i32 nonEmptyBuckets;
    i32 totalProviders;
    i32 providerKeys;
};

class DHTService {
public:
    virtual ~DHTService() = default;
    virtual void start(PeerId localPeerId) = 0;
    virtual void stop() = 0;
    virtual void provide(CID cid) = 0;
    virtual Indexed&lt;PeerInfo&gt; findProviders(CID cid) = 0;
    virtual Indexed&lt;PeerInfo&gt; discoverPeers() = 0;
};

} // namespace ipfs
} // namespace trikeshed
