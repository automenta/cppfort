#ifndef IPFS_HANDLER_H
#define IPFS_HANDLER_H

#include <string>

class IPFSHandler {
public:
    IPFSHandler() {}
    std::string pinContent(const std::string& content) {
        return "QmMockCID";
    }
};

#endif
