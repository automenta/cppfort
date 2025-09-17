#pragma once

#include &lt;coroutine&gt;
#include &lt;memory&gt;
#include &lt;vector&gt;
#include "taxonomical_aliases.h"
#include "IpfsStorage.h"
#include "PeerId.h"
#include "CID.h"

namespace trikeshed {
namespace ipfs {

class IpfsClient {
public:
    IpfsClient(PeerId localPeerId, void* quicEngine, IpfsStorage&amp; storage, IpfsConfig config = IpfsConfig());
    
    CID add(Indexed&lt;u8&gt; data);
    CID addFile(Indexed&lt;u8&gt; data, size_t chunkSize = 262144);
    std::optional&lt;Indexed&lt;u8&gt;&gt; get(CID cid);
    std::optional&lt;Indexed&lt;u8&gt;&gt; getFile(CID cid);
    bool pin(CID cid);
    bool unpin(CID cid);
    Indexed&lt;CID&gt; listPinned();
    Indexed&lt;CID&gt; gc();
    IpfsStoreResult store(Indexed&lt;u8&gt; data);
    std::optional&lt;IpfsRetrieveResult&gt; retrieve(const std::string&amp; hash);
    
private:
    PeerId localPeerId_;
    void* quicEngine_;
    IpfsStorage&amp; storage_;
    IpfsConfig config_;
    Indexed&lt;Join&lt;CID, IpfsBlock&gt;&gt; blockCache_;
    
    Indexed&lt;u8&gt; computeHash(Indexed&lt;u8&gt; data);
    void addToCache(CID cid, IpfsBlock block);
    CID parseCID(const std::string&amp; hash);
};

struct IpfsStoreResult { std::string hash; };
struct IpfsRetrieveResult { Indexed&lt;u8&gt; content; };

} // namespace ipfs
} // namespace trikeshed
