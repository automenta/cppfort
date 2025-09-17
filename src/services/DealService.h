#ifndef DEALSERVICE_H
#define DEALSERVICE_H

#include &lt;string&gt;
#include &lt;map&gt;
#include &lt;vector&gt;
#include &lt;memory&gt;

// Forward declarations
class DealProxy;
class VendorProxy;
class CouchTxProxy;

class DealServiceInterface {
public:
    virtual ~DealServiceInterface() = default;
    virtual std::shared_ptr&lt;DealProxy&gt; findDeal(const std::string&amp; id) = 0;
    virtual std::vector&lt;std::shared_ptr&lt;DealProxy&gt;&gt; findDealsByProduct(const std::string&amp; query) = 0;
    virtual std::shared_ptr&lt;CouchTxProxy&gt; persistDeal(std::shared_ptr&lt;DealProxy&gt; deal) = 0;
    virtual std::vector&lt;std::shared_ptr&lt;VendorProxy&gt;&gt; getVendors() = 0;
};

class DealProxy {
private:
    std::string id_;
    std::map&lt;std::string, void*&gt; data_; // Simplified

public:
    DealProxy(const std::string&amp; id, const std::map&lt;std::string, void*&gt;&amp; data) : id_(id), data_(data) {}
    std::string id() const { return id_; }
    std::string product() const { return std::get&lt;std::string&gt;(data_.at(&quot;product&quot;)); }
    std::string vendor() const { return std::get&lt;std::string&gt;(data_.at(&quot;vendor&quot;)); }
    double price() const { return std::get&lt;double&gt;(data_.at(&quot;price&quot;)); }
    int quantity() const { return std::get&lt;int&gt;(data_.at(&quot;quantity&quot;)); }
};

class VendorProxy {
private:
    std::string id_;
    std::map&lt;std::string, std::string&gt; data_;

public:
    VendorProxy(const std::string&amp; id, const std::map&lt;std::string, std::string&gt;&amp; data) : id_(id), data_(data) {}
    std::string id() const { return id_; }
    std::string name() const { return data_.at(&quot;name&quot;); }
};

class CouchTxProxy {
private:
    std::string id_;
    std::map&lt;std::string, std::string&gt; data_;

public:
    CouchTxProxy(const std::string&amp; id, const std::map&lt;std::string, std::string&gt;&amp; data) : id_(id), data_(data) {}
    std::string id() const { return id_; }
    bool ok() const { return data_.at(&quot;ok&quot;) == &quot;true&quot;; }
    std::string rev() const { return data_[&quot;rev&quot;]; }
    std::string error() const { return data_[&quot;error&quot;]; }
    std::string reason() const { return data_[&quot;reason&quot;]; }
};

#endif // DEALSERVICE_H
