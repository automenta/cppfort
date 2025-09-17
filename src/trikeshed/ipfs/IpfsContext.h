#pragma once

#include &lt;coroutine&gt;
#include "taxonomical_aliases.h"
#include "IpfsServer.h"
#include "IpfsClient.h"
#include "DHTService.h"
#include "IpfsStorage.h"
#include "IpfsPubSubService.h"

namespace trikeshed {
namespace ipfs {

// CCEK context elements
struct IpfsClientContext : CoroutineContext.Element {
    IpfsClient* client;
    static inline CoroutineContext.Key key;
};

struct IpfsServerContext : CoroutineContext.Element {
    IpfsServer* server;
    static inline CoroutineContext.Key key;
};

struct DHTServiceContext : CoroutineContext.Element {
    DHTService* dht;
    static inline CoroutineContext.Key key;
};

struct IpfsStorageContext : CoroutineContext.Element {
    IpfsStorage* storage;
    static inline CoroutineContext.Key key;
};

struct IpfsPubSubContext : CoroutineContext.Element {
    IpfsPubSubService* pubsub;
    static inline CoroutineContext.Key key;
};

struct IpfsConfigContext : CoroutineContext.Element {
    IpfsServerConfig* config;
    static inline CoroutineContext.Key key;
};

struct IpfsPeerContext : CoroutineContext.Element {
    PeerId peerId;
    Indexed&lt;std::string&gt; addresses;
    Indexed&lt;std::string&gt; protocols;
    static inline CoroutineContext.Key key;
};

struct IpfsContentContext : CoroutineContext.Element {
    CID cid;
    Indexed&lt;PeerInfo&gt; providers;
    bool isPinned = false;
    static inline CoroutineContext.Key key;
};

struct IpfsNetworkContext : CoroutineContext.Element {
    IpfsServerStats stats;
    Indexed&lt;PeerInfo&gt; peers;
    static inline CoroutineContext.Key key;
};

// Service locator
class IpfsServiceLocator {
public:
    static IpfsClient* getClient();
    static IpfsServer* getServer();
    static DHTService* getDHT();
    static IpfsStorage* getStorage();
    static IpfsPubSubService* getPubSub();
    static IpfsServerConfig* getConfig();
    static IpfsPeerContext* getPeer();
    static IpfsContentContext* getContent();
    static IpfsNetworkContext* getNetwork();
};

// Context DSL (simplified)
struct IpfsContextBuilder {
    IpfsClient* client = nullptr;
    IpfsServer* server = nullptr;
    DHTService* dht = nullptr;
    IpfsStorage* storage = nullptr;
    IpfsPubSubService* pubsub = nullptr;
    IpfsServerConfig* config = nullptr;
    IpfsPeerContext* peer = nullptr;
    IpfsContentContext* content = nullptr;
    IpfsNetworkContext* network = nullptr;
    
    CoroutineContext build();
};

CoroutineContext ipfsContext(std::function&lt;void(IpfsContextBuilder&amp;)&gt; block);

} // namespace ipfs
} // namespace trikeshed
