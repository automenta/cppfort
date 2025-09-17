#ifndef GWTSERVICEPROXIES_H
#define GWTSERVICEPROXIES_H

#include &lt;string&gt;
#include &lt;map&gt;
#include &lt;vector&gt;
#include &lt;memory&gt;
#include &lt;functional&gt;
#include &lt;type_traits&gt;

// Forward declarations
class EvolvedRequestFactory;
class EntityRegistry;
class ServiceProxy;
class EntityProxy;
class RequestContext;

// Simplified - no reflection, use templates
template &lt;typename T&gt;
class ServiceProxy {
private:
    // ...
public:
    ServiceProxy() {}
    // Methods...
};

template &lt;typename T&gt;
class EntityProxy {
private:
    std::string entityId_;
    // ...
public:
    EntityProxy(const std::string&amp; id) : entityId_(id) {}
    // Methods...
};

class RequestContext {
private:
    std::string contextId_;
    // ...
public:
    RequestContext(const std::string&amp; id) : contextId_(id) {}
    // Methods...
};

class GWTServiceProxies {
private:
    std::unique_ptr&lt;EvolvedRequestFactory&gt; requestFactory_;
    std::unique_ptr&lt;EntityRegistry&gt; entityRegistry_;

public:
    GWTServiceProxies(std::unique_ptr&lt;EvolvedRequestFactory&gt; rf, std::unique_ptr&lt;EntityRegistry&gt; er);
    template &lt;typename T&gt;
    std::unique_ptr&lt;ServiceProxy&lt;T&gt;&gt; createServiceProxy();
    template &lt;typename T&gt;
    std::unique_ptr&lt;EntityProxy&lt;T&gt;&gt; createEntityProxy(const std::string&amp; entityId);
    std::unique_ptr&lt;RequestContext&gt; createRequestContext();
};

class EntityRegistry {
public:
    // Methods...
};

#endif // GWTSERVICEPROXIES_H
