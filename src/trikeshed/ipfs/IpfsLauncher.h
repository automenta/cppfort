#pragma once

#include &lt;coroutine&gt;
#include &lt;memory&gt;
#include "taxonomical_aliases.h"
#include "IpfsServer.h"
#include "IpfsHttpServer.h"
#include "IpfsStorage.h"
#include "DHTService.h"
#include "IpfsPubSubService.h"

namespace trikeshed {
namespace ipfs {

enum class StorageType { IN_MEMORY, FILE_SYSTEM, DATABASE };

struct IpfsLauncherConfig {
    std::string host = "0.0.0.0";
    i32 port = 4001;
    std::string httpHost = "0.0.0.0";
    i32 httpPort = 5001;
    IpfsConfig clientConfig;
    i64 peerDiscoveryInterval = 30000;
    i64 contentRoutingInterval = 10000;
    i32 maxPeers = 100;
    bool enableDHT = true;
    bool enablePubSub = true;
    StorageType storageType = StorageType::IN_MEMORY;
    std::string storagePath = "./ipfs-data";
    // DatabaseConfig databaseConfig;
    i32 dhtBucketSize = 20;
    i64 providerCleanupInterval = 60000;
    i64 routingTableMaintenanceInterval = 45000;
    i64 providerStaleThreshold = 300000;
    i32 maxProvidersPerKey = 20;
    bool enableProviderAnnouncement = true;
    bool enablePeerDiscovery = true;
    i64 metricsInterval = 5000;
    size_t maxRequestSize = 1024 * 1024;
    bool enableCORS = true;
    bool enableMetrics = true;
    i64 monitoringInterval = 10000;
    bool runExamples = true;
};

class IpfsLauncher {
public:
    IpfsLauncher(IpfsLauncherConfig config = IpfsLauncherConfig());
    
    void launch();
    void stop();
    IpfsServer* getServer();
    IpfsHttpServer* getHttpServer();
    template&lt;typename T&gt;
    T withIpfsOperation(std::function&lt;T()&gt; operation);
    
private:
    IpfsLauncherConfig config_;
    CoroutineScope scope_;
    std::unique_ptr&lt;IpfsServer&gt; ipfsServer_;
    std::unique_ptr&lt;IpfsHttpServer&gt; httpServer_;
    bool isRunning_ = false;
    
    std::unique_ptr&lt;IpfsStorage&gt; createStorage();
    std::unique_ptr&lt;DHTService&gt; createDHT();
    std::unique_ptr&lt;IpfsPubSubService&gt; createPubSub();
    void startMonitoring();
    void startExampleOperations();
};

} // namespace ipfs
} // namespace trikeshed
