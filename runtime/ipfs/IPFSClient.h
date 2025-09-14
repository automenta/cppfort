// Minimal IPFS client interface for tests
#ifndef CPPFORT_RUNTIME_IPFS_IPFSCLIENT_H
#define CPPFORT_RUNTIME_IPFS_IPFSCLIENT_H

#include <string>
#include <vector>
#include <optional>

namespace cppfort::ipfs {

struct IPFSResult {
    bool ok;
    std::string data; // for pull or stat
    std::string cid;  // for push
    std::string err;
};

class IPFSClient {
public:
    virtual ~IPFSClient() = default;
    virtual IPFSResult push(const std::string &data) = 0; // returns CID
    virtual IPFSResult pull(const std::string &cid) = 0;  // returns data
    virtual IPFSResult pin(const std::string &cid) = 0;
    virtual IPFSResult unpin(const std::string &cid) = 0;
    virtual IPFSResult stat(const std::string &cid) = 0;
};

} // namespace

#endif
