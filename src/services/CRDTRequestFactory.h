#ifndef CRDTREQUESTFACTORY_H
#define CRDTREQUESTFACTORY_H

#include &lt;string&gt;
#include &lt;map&gt;
#include &lt;memory&gt;
#include &lt;cstdint&gt;

// Forward declarations
class CRDTEntity;
class Session;
struct RequestData;
struct ResponseData;
struct Operation;

class CRDTRequestFactory {
private:
    std::map&lt;std::string, std::shared_ptr&lt;CRDTEntity&gt;&gt; entities_;
    std::map&lt;std::string, std::shared_ptr&lt;Session&gt;&gt; collaborationSessions_;

public:
    // Process request with CRDT merge semantics (synchronous translation)
    ResponseData processRequest(const RequestData&amp; request);

    // Register CRDT entity
    template &lt;typename T&gt;
    void registerEntity(std::shared_ptr&lt;CRDTEntity&gt; entity);

    // Start collaboration session
    std::shared_ptr&lt;Session&gt; startSession(const std::string&amp; sessionId);
};

class CRDTEntity {
public:
    virtual ~CRDTEntity() = default;
    virtual std::string id() const = 0;
    virtual int64_t version() const = 0;
    virtual void* data() const = 0; // Generic data pointer
    virtual std::shared_ptr&lt;CRDTEntity&gt; merge(const Operation&amp; operation) = 0;
};

template &lt;typename T&gt;
class BasicCRDTEntity : public CRDTEntity {
private:
    std::string id_;
    int64_t version_;
    T data_;

public:
    BasicCRDTEntity(const std::string&amp; id, int64_t version, const T&amp; data)
        : id_(id), version_(version), data_(data) {}

    std::string id() const override { return id_; }
    int64_t version() const override { return version_; }
    void* data() const override { return const_cast&lt;T*&gt;(&amp;data_); } // Unsafe cast for generic
    std::shared_ptr&lt;CRDTEntity&gt; merge(const Operation&amp; operation) override {
        return std::make_shared&lt;BasicCRDTEntity&lt;T&gt;&gt;(id_, version_ + 1, data_);
    }
};

struct RequestData {
    std::string entityId;
    Operation operation;
};

struct ResponseData {
    std::string entityId;
    int64_t version;
    std::string status;
};

struct Operation {
    std::string type;
    int64_t timestamp; // Use current time if not set
    std::map&lt;std::string, void*&gt; data; // Generic map, use variants in real impl

    Operation(const std::string&amp; t = &quot;&quot;, int64_t ts = 0, std::map&lt;std::string, void*&gt; d = {})
        : type(t), timestamp(ts), data(d) {}
};

struct Session {
    std::string id;
    int64_t startTime;

    Session(const std::string&amp; i, int64_t st) : id(i), startTime(st) {}
};

#endif // CRDTREQUESTFACTORY_H
