#pragma once

#include "taxonomical_aliases.h"

namespace trikeshed {
namespace ipfs {

class IpfsPubSubService {
public:
    void publish(const std::string&amp; topic, const std::string&amp; message);
    Flow&lt;std::string&gt; subscribe(const std::string&amp; topic);
};

} // namespace ipfs
} // namespace trikeshed
