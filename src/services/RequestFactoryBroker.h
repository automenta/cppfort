#ifndef REQUESTFACTORYBROKER_H
#define REQUESTFACTORYBROKER_H

#include &quot;RequestFactoryTypes.h&quot;
#include &lt;string&gt;
#include &lt;map&gt;
#include &lt;vector&gt;
#include &lt;memory&gt;
#include &lt;variant&gt;
#include &lt;cstdint&gt;

// Forward declarations
struct EntityVersion;
struct EntityDelta;
class Transport;
class PlatformServiceInvoker;

// Enums and structs
enum class RequestType { Invoke, Create, Update, Delete };
enum class ResponseType { Success, Failure, EntityCreated, EntityUpdated, EntityDeleted };

struct EntityVersion {
    EntityProxyId id;
    int64_t version;
};

struct EntityDelta {
    EntityProxyId id;
    std::map&lt;std::string, std::variant&lt;int, double, std::string, bool&gt;&gt; changes; // Simplified variant
};

// Sealed interface simulation with variant
using RequestVariant = std::variant&lt;
    struct Invoke { ServiceToken serviceToken; MethodToken methodToken; std::vector&lt;std::variant&lt;int, double, std::string, bool&gt;&gt; args; },
    struct Create { ServiceToken serviceToken; MethodToken methodToken; std::string entityToken; std::map&lt;std::string, std::variant&lt;int, double, std::string, bool&gt;&gt; initialState; },
    struct Update { ServiceToken serviceToken; MethodToken methodToken; std::string entityToken; EntityDelta delta; EntityVersion version; },
    struct Delete { ServiceToken serviceToken; MethodToken methodToken; std::string entityToken; EntityVersion version; }
&gt;;

using ResponseVariant = std::variant&lt;
    struct Success { std::variant&lt;int, double, std::string, bool&gt; result; },
    struct Failure { std::string error; },
    struct EntityCreated { std::string entityToken; EntityProxyId id; int64_t version; },
    struct EntityUpdated { std::string entityToken; int64_t version; },
    struct EntityDeleted { std::string entityToken; }
&gt;;

// Client class
class Client {
private:
    std::unique_ptr&lt;Transport&gt; transport_;
    std::map&lt;EntityProxyId, int64_t&gt; entityVersions_;
    std::map&lt;MethodToken, std::function&lt;void(const ResponseVariant&amp;)&gt;&gt; pendingRequests_;

public:
    explicit Client(std::unique_ptr&lt;Transport&gt; transport);

    void invoke(const ServiceToken&amp; serviceToken, const MethodToken&amp; methodToken,
                const std::vector&lt;std::variant&lt;int, double, std::string, bool&gt;&gt;&amp; args,
                std::function&lt;void(const ResponseVariant&amp;)&gt; callback);

    void createEntity(const ServiceToken&amp; serviceToken, const std::string&amp; entityToken,
                      const std::map&lt;std::string, std::variant&lt;int, double, std::string, bool&gt;&gt;&amp; initialState,
                      std::function&lt;void(const ResponseVariant&amp;)&gt; callback);

    void updateEntity(const ServiceToken&amp; serviceToken, const std::string&amp; entityToken, const EntityProxyId&amp; id,
                      const std::map&lt;std::string, std::variant&lt;int, double, std::string, bool&gt;&gt;&amp; changes,
                      std::function&lt;void(const ResponseVariant&amp;)&gt; callback);

    void deleteEntity(const ServiceToken&amp; serviceToken, const std::string&amp; entityToken, const EntityProxyId&amp; id,
                      std::function&lt;void(const ResponseVariant&amp;)&gt; callback);

    void handleResponse(const std::vector&lt;uint8_t&gt;&amp; responseBytes); // Simplified to vector<uint8_t>
};

// Server class
class Server {
private:
    std::unique_ptr&lt;PlatformServiceInvoker&gt; serviceInvoker_;
    std::map&lt;ServiceToken, void*&gt; services_; // Generic service pointer
    std::map&lt;EntityProxyId, int64_t&gt; entityVersions_;
    std::map&lt;MethodToken, std::function&lt;bool(const std::vector&lt;std::variant&lt;int, double, std::string, bool&gt;&gt;&amp;)&gt;&gt; validators_;

public:
    explicit Server(std::unique_ptr&lt;PlatformServiceInvoker&gt; serviceInvoker);

    void registerService(const ServiceToken&amp; token, void* service);
    void registerValidator(const MethodToken&amp; methodToken, std::function&lt;bool(const std::vector&lt;std::variant&lt;int, double, std::string, bool&gt;&gt;&amp;)&gt; validator);

    std::vector&lt;uint8_t&gt; handleRequest(const std::vector&lt;uint8_t&gt;&amp; requestBytes);
};

// Transport interface
class Transport {
public:
    virtual ~Transport() = default;
    virtual void send(const std::vector&lt;uint8_t&gt;&amp; data) = 0;
    virtual std::vector&lt;uint8_t&gt; receive() = 0; // Synchronous for simplicity
};

// Simplified JSON helpers (implement parse/stringify as needed)
std::map&lt;std::string, std::variant&lt;int, double, std::string, bool&gt;&gt; parseJson(const std::string&amp; json);
std::string stringifyJson(const std::map&lt;std::string, std::variant&lt;int, double, std::string, bool&gt;&gt;&amp; obj);
std::string generateEntityId();

#endif // REQUESTFACTORYBROKER_H
