#pragma once

#include &lt;coroutine&gt;
#include &lt;memory&gt;
#include "taxonomical_aliases.h"
#include "IpfsServer.h"
#include "HttpTypes.h"

namespace trikeshed {
namespace ipfs {

struct IpfsHttpServerConfig {
    std::string host = "0.0.0.0";
    i32 port = 5001;
    i64 metricsInterval = 5000;
    size_t maxRequestSize = 1024 * 1024;
    bool enableCORS = true;
    bool enableMetrics = true;
};

class IpfsHttpServer {
public:
    IpfsHttpServer(IpfsServer* ipfsServer, IpfsHttpServerConfig config = IpfsHttpServerConfig());
    
    void start();
    void stop();
    HttpResponse handleRequest(HttpRequest request);
    
private:
    IpfsServer* ipfsServer_;
    IpfsHttpServerConfig config_;
    CoroutineScope scope_;
    
    HttpResponse handleGetRequest(HttpRequest request);
    HttpResponse handlePostRequest(HttpRequest request);
    HttpResponse handlePutRequest(HttpRequest request);
    HttpResponse handleDeleteRequest(HttpRequest request);
    CID parseCID(const std::string&amp; cidString);
    void startHttpServer();
    void startApiHandlers();
    void startMetricsEndpoint();
};

} // namespace ipfs
} // namespace trikeshed
