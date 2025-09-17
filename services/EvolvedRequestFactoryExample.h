#ifndef EVOLVEDREQUESTFACTORYEXAMPLE_H
#define EVOLVEDREQUESTFACTORYEXAMPLE_H

#include &lt;string&gt;
#include &lt;map&gt;
#include &lt;vector&gt;
#include &lt;memory&gt;
#include &lt;cstdint&gt;

// Forward declarations
class EvolvedRequestFactory;
class GWTServiceProxies;
class WaveProtocolIntegration;
struct HttpServerContext;
class User;
class Document;

// Simplified synchronous examples
class EvolvedRequestFactoryExample {
private:
    std::unique_ptr&lt;EvolvedRequestFactory&gt; evolvedRequestFactory_;
    std::unique_ptr&lt;GWTServiceProxies&gt; gwtProxies_;
    std::unique_ptr&lt;WaveProtocolIntegration&gt; waveIntegration_;
    std::unique_ptr&lt;HttpServerContext&gt; mockContext_;

public:
    EvolvedRequestFactoryExample();
    void initialize();
    void demonstrateGWTServiceProxies();
    void demonstrateEntityVersioning();
    void demonstrateWaveCollaboration();
    void demonstrateCRDTConflictResolution();
    void demonstratePerformanceAssessment();
    void demonstrateTrikeShedIntegration();
};

struct User {
    std::string id;
    std::string name;
    std::string email;
    int age;
    User(const std::string&amp; i, const std::string&amp; n, const std::string&amp; e, int a) : id(i), name(n), email(e), age(a) {}
};

struct Document {
    std::string id;
    std::string title;
    std::string content;
    Document(const std::string&amp; i, const std::string&amp; t, const std::string&amp; c) : id(i), title(t), content(c) {}
};

struct HttpServerContext {
    std::string requestId = &quot;mock-request-123&quot;;
    std::string remoteAddress = &quot;127.0.0.1&quot;;
    std::string userAgent = &quot;EvolvedRequestFactory/1.0&quot;;
};

#endif // EVOLVEDREQUESTFACTORYEXAMPLE_H
